"""
proxy_engine.py — Motor de Proxy Web HTTP/HTTPS via túnel SSH (Paramiko)

Arquitetura:
  1. SSHConnectionPool  — mantém conexões SSH persistentes por proxy_server.id
  2. LocalTunnelServer  — cria um socket TCP local que encaminha tráfego para o
                          equipamento via Paramiko direct-tcpip.
  3. ProxyEngine        — abre socket TCP real para o túnel local, aplica SSL com
                          server_hostname correto (SNI real do equipamento) e executa
                          a requisição via http.client com socket customizado.

Por que http.client em vez de requests para o túnel:
  - requests/urllib3 define SNI a partir do hostname da URL (127.0.0.1).
  - ssl.wrap_socket(socket_real, server_hostname=ip_equipamento) define SNI correto.
  - Equipamentos embedded (OLTs, roteadores, switches) precisam do SNI correto.
"""

import re
import ssl
import zlib
import socket
import select
import hashlib
import os as _os
import threading
import ipaddress
import logging
import http.client
import http.cookiejar
from urllib.parse import urlparse

import paramiko
import requests
import urllib3
from requests.structures import CaseInsensitiveDict
from requests.auth import HTTPDigestAuth

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
logger = logging.getLogger(__name__)


# ── Teto do corpo de resposta guardado em memória ─────────────────────────────
# O proxy web lê a resposta inteira do equipamento antes de devolver ao browser
# (precisa reescrever HTML/JS). Sem teto, um endpoint que não termina (stream,
# log ao vivo, download enorme) ou um gzip-bomba crescia sem limite dentro do
# Daphne, que é processo único: em 13/11/2026 a VM travou por falta de memória.
# 256 MB cobre com folga backup/firmware baixados pela interface do equipamento.
MAX_RESPOSTA_PROXY = 256 * 1024 * 1024


class RespostaGrandeDemais(Exception):
    """Corpo da resposta (já descomprimido) passou de MAX_RESPOSTA_PROXY."""


def _descomprimir_limitado(content: bytes, enc: str) -> bytes:
    """gzip/deflate com teto de saída. Se não for um stream válido e completo,
    devolve o conteúdo como veio (mesmo comportamento de antes)."""
    enc = (enc or '').lower()
    if enc == 'gzip':
        tentativas = (31,)
    elif enc == 'deflate':
        tentativas = (15, -15)
    else:
        return content
    for wbits in tentativas:
        try:
            d = zlib.decompressobj(wbits)
            out = d.decompress(content, MAX_RESPOSTA_PROXY + 1)
        except zlib.error:
            continue
        if len(out) > MAX_RESPOSTA_PROXY:
            raise RespostaGrandeDemais(f'descomprimido > {MAX_RESPOSTA_PROXY} bytes')
        if d.eof:
            return out
    return content


def _ler_http_client_limitado(r) -> bytes:
    """r.read() de http.client.HTTPResponse sem passar de MAX_RESPOSTA_PROXY."""
    if r.length is not None and r.length > MAX_RESPOSTA_PROXY:
        raise RespostaGrandeDemais(f'Content-Length {r.length}')
    c = r.read(MAX_RESPOSTA_PROXY + 1)
    if len(c) > MAX_RESPOSTA_PROXY:
        raise RespostaGrandeDemais(f'corpo > {MAX_RESPOSTA_PROXY} bytes')
    return c


def _ler_requests_limitado(r) -> bytes:
    """Corpo de requests.Response (stream=True, já descomprimido) com teto."""
    cl = r.headers.get('Content-Length', '')
    if cl.isdigit() and int(cl) > MAX_RESPOSTA_PROXY:
        raise RespostaGrandeDemais(f'Content-Length {cl}')
    partes, total = [], 0
    for bloco in r.iter_content(65536):
        total += len(bloco)
        if total > MAX_RESPOSTA_PROXY:
            raise RespostaGrandeDemais(f'corpo > {MAX_RESPOSTA_PROXY} bytes')
        partes.append(bloco)
    return b''.join(partes)


# ──────────────────────────────────────────────────────────────────────────────
# 1. Pool de Conexões SSH
# ──────────────────────────────────────────────────────────────────────────────

class SSHConnectionPool:
    """
    Singleton — uma conexão SSH por servidor proxy.
    Reconecta automaticamente caso o transport esteja morto.
    """
    _instance = None
    _lock     = threading.Lock()
    _pool     = {}  # proxy_id -> paramiko.Transport

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
        return cls._instance

    def get_transport(self, proxy) -> paramiko.Transport:
        """Retorna um paramiko.Transport ativo, criando/reconectando se necessário."""
        pid = proxy.id

        with self._lock:
            transport = self._pool.get(pid)

            # Verificar se ainda está vivo
            if transport is not None:
                if transport.is_active():
                    try:
                        transport.send_ignore()
                        return transport
                    except Exception:
                        pass
                try:
                    transport.close()
                except Exception:
                    pass
                del self._pool[pid]

            logger.info("[SSH_POOL] Conectando ao proxy SSH %s:%s", proxy.host, proxy.porta)
            t = paramiko.Transport((proxy.host, int(proxy.porta)))
            t.set_keepalive(30)

            try:
                t.start_client(timeout=15)
            except Exception as e:
                raise RuntimeError(f"Handshake SSH falhou com {proxy.host}: {e}")

            auth_methods = ['password', 'keyboard-interactive']
            try:
                t.auth_none(proxy.usuario)
            except paramiko.BadAuthenticationType as exc:
                auth_methods = exc.allowed_types
            except Exception:
                pass

            authed = False
            if 'password' in auth_methods:
                try:
                    t.auth_password(proxy.usuario, proxy.senha)
                    authed = True
                except paramiko.AuthenticationException:
                    pass

            if not authed and 'keyboard-interactive' in auth_methods:
                try:
                    t.auth_interactive(
                        proxy.usuario,
                        lambda title, instr, prompts: [proxy.senha] * len(prompts)
                    )
                    authed = True
                except paramiko.AuthenticationException:
                    pass

            if not authed:
                t.close()
                raise RuntimeError(f"Autenticação SSH falhou para {proxy.usuario}@{proxy.host}")

            self._pool[pid] = t
            logger.info("[SSH_POOL] Conectado ao proxy %s (%s)", proxy.nome, proxy.host)
            return t

    def invalidate(self, proxy_id: int):
        TunnelPortCache.invalidate(proxy_id)
        _TunnelConnPool.invalidate_proxy(proxy_id)
        with self._lock:
            t = self._pool.pop(proxy_id, None)
            if t:
                try:
                    t.close()
                except Exception:
                    pass

    def close_all(self):
        TunnelPortCache.close_all()
        _TunnelConnPool.close_all()
        with self._lock:
            for t in self._pool.values():
                try:
                    t.close()
                except Exception:
                    pass
            self._pool.clear()


# ──────────────────────────────────────────────────────────────────────────────
# Disjuntor do canal SSH: equipamento que não abre canal (direct-tcpip) pelo
# proxy faz cada requisição esperar 10 s. Um painel SPA que dispara dezenas de
# chamadas em paralelo (e repete) empilhava ~90 threads no Daphne contra um
# equipamento mudo (01/12/2026). Depois de DISJUNTOR_FALHAS falhas de canal em
# DISJUNTOR_JANELA s, o destino fica DISJUNTOR_ABERTO s respondendo na hora
# "sem resposta", sem tocar no proxy. Um canal aberto com sucesso rearma.
# ──────────────────────────────────────────────────────────────────────────────

class DisjuntorCanal:
    FALHAS = 3
    JANELA = 30.0
    ABERTO = 20.0

    _lock = threading.Lock()
    _estado = {}   # chave -> {'falhas': [ts...], 'ate': ts}

    @classmethod
    def aberto(cls, chave, agora=None) -> bool:
        import time
        agora = time.monotonic() if agora is None else agora
        with cls._lock:
            st = cls._estado.get(chave)
            return bool(st and st.get('ate', 0) > agora)

    @classmethod
    def falhou(cls, chave, agora=None):
        import time
        agora = time.monotonic() if agora is None else agora
        with cls._lock:
            st = cls._estado.setdefault(chave, {'falhas': [], 'ate': 0})
            st['falhas'] = [t for t in st['falhas'] if agora - t < cls.JANELA] + [agora]
            if len(st['falhas']) >= cls.FALHAS and st['ate'] <= agora:
                st['ate'] = agora + cls.ABERTO
                st['falhas'] = []
                logger.warning("[TUNNEL] Disjuntor aberto por %.0fs para %s "
                               "(canal SSH não abre)", cls.ABERTO, chave)

    @classmethod
    def ok(cls, chave):
        with cls._lock:
            cls._estado.pop(chave, None)

    @classmethod
    def limpar(cls):
        with cls._lock:
            cls._estado.clear()


# ──────────────────────────────────────────────────────────────────────────────
# 2. Servidor local de port-forward via Paramiko
# ──────────────────────────────────────────────────────────────────────────────

class LocalTunnelServer:
    """
    Inicia um socket TCP local (porta efêmera) e encaminha cada conexão
    recebida via Paramiko direct-tcpip para (target_host, target_port).

    Aceita transport_getter: callable que retorna o paramiko.Transport atual.
    Isso permite reutilizar o servidor mesmo após reconexão SSH.
    """

    def __init__(self, transport_getter, target_host: str, target_port: int,
                 chave_disjuntor=None):
        self.transport_getter = transport_getter
        self.chave_disjuntor  = chave_disjuntor
        self.target_host      = target_host
        self.target_port      = target_port
        self._stop            = threading.Event()
        self._server          = None
        self.local_port       = None

    def __enter__(self):
        self._server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server.bind(('127.0.0.1', 0))
        self._server.listen(64)
        self._server.settimeout(1.0)
        self.local_port = self._server.getsockname()[1]
        threading.Thread(target=self._accept_loop, daemon=True).start()
        return self.local_port

    def __exit__(self, *_):
        self._stop.set()
        try:
            self._server.close()
        except Exception:
            pass

    def is_alive(self) -> bool:
        return not self._stop.is_set() and self._server is not None

    def _accept_loop(self):
        while not self._stop.is_set():
            try:
                conn, _ = self._server.accept()
            except socket.timeout:
                continue
            except Exception:
                break
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    def _handle(self, client_sock: socket.socket):
        try:
            transport = self.transport_getter()
            channel = transport.open_channel(
                'direct-tcpip',
                (self.target_host, self.target_port),
                ('127.0.0.1', 0),
                timeout=10,
            )
        except Exception as e:
            logger.error("[TUNNEL] Falha direct-tcpip → %s:%s: %s",
                         self.target_host, self.target_port, e)
            if self.chave_disjuntor is not None:
                DisjuntorCanal.falhou(self.chave_disjuntor)
            client_sock.close()
            return
        if self.chave_disjuntor is not None:
            DisjuntorCanal.ok(self.chave_disjuntor)
        self._bridge(client_sock, channel)

    @staticmethod
    def _bridge(sock: socket.socket, channel: paramiko.Channel):
        """
        Encaminha bytes entre o socket TCP local e o canal SSH.

        ATENÇÃO: channel.fileno() retorna o FD do transporte SSH inteiro,
        não do canal específico. Por isso, select pode acordar este bridge
        quando os dados são de OUTRO canal simultâneo. Nesse caso,
        channel.recv() levanta socket.timeout (canal sem dados agora).
        Isso deve ser ignorado (continue), nunca tratado como EOF (return).
        """
        sock.settimeout(0)
        channel.settimeout(0)
        try:
            while True:
                r, _, _ = select.select([sock, channel], [], [], 5.0)
                if not r:
                    continue
                for src in r:
                    try:
                        data = src.recv(65536)
                    except socket.timeout:
                        # select acordou por dados de outro canal SSH — ignorar
                        continue
                    except Exception:
                        return  # erro real de I/O — encerrar
                    if not data:
                        return  # EOF — encerrar
                    dst = channel if src is sock else sock
                    try:
                        dst.sendall(data)
                    except Exception:
                        return
        finally:
            for s in (sock, channel):
                try:
                    s.close()
                except Exception:
                    pass


# ──────────────────────────────────────────────────────────────────────────────
# 2b. Cache de LocalTunnelServer persistente
# ──────────────────────────────────────────────────────────────────────────────

class TunnelPortCache:
    """
    Mantém um LocalTunnelServer vivo por (proxy_id, host, port).

    Benefício: para uma página com 30+ assets (CSS/JS/imagens), todos
    os requests reutilizam o mesmo servidor local em vez de cada um
    fazer bind/listen/thread do zero — reduz overhead por request de ~50ms.
    """
    _lock  = threading.Lock()
    _cache = {}  # (proxy_id, host, port) -> LocalTunnelServer

    @classmethod
    def get_port(cls, proxy, target_host: str, target_port: int,
                 pool: 'SSHConnectionPool') -> int:
        key = (proxy.id, target_host, target_port)
        with cls._lock:
            srv = cls._cache.get(key)
            if srv is not None and srv.is_alive():
                return srv.local_port
            # Criar novo servidor de tunnel
            srv = LocalTunnelServer(
                lambda: pool.get_transport(proxy),
                target_host, target_port,
                chave_disjuntor=key,
            )
            srv.__enter__()
            cls._cache[key] = srv
            logger.info("[TUNNEL_CACHE] Novo tunnel %s:%s → porta local %d",
                        target_host, target_port, srv.local_port)
            return srv.local_port

    @classmethod
    def invalidate(cls, proxy_id: int):
        with cls._lock:
            dead = [k for k in cls._cache if k[0] == proxy_id]
            for k in dead:
                srv = cls._cache.pop(k)
                try:
                    srv.__exit__(None, None, None)
                except Exception:
                    pass

    @classmethod
    def close_all(cls):
        with cls._lock:
            for srv in cls._cache.values():
                try:
                    srv.__exit__(None, None, None)
                except Exception:
                    pass
            cls._cache.clear()


# ──────────────────────────────────────────────────────────────────────────────
# 2c. Pool de conexões HTTP(S) já estabelecidas com o equipamento
# ──────────────────────────────────────────────────────────────────────────────

class _TunnelConnPool:
    """
    Mantém sockets já conectados (e, no caso HTTPS, já com TLS completo) por
    (proxy_id, host, porta, scheme), prontos para reuso.

    Uma página de admin de OLT/roteador carrega dezenas de assets (CSS/JS/
    imagens). Sem isto, CADA um deles abria um socket TCP novo e refazia o
    handshake TLS completo do zero através do túnel SSH — essa é a causa
    principal da demora ao logar via proxy em equipamentos HTTPS.

    Reuso é seguro: só devolvemos ao pool um socket cuja resposta anterior
    tinha Content-Length explícito (fronteira do corpo confiável, então
    sabemos exatamente onde a próxima resposta começa) e que não pediu
    Connection: close. Qualquer falha ao reaproveitar (broken pipe, timeout,
    reset) é tratada em _via_tunnel como uma tentativa perdida, com fallback
    automático para um socket novo — nunca pior que o comportamento anterior.
    """
    _lock     = threading.Lock()
    _pool     = {}   # key -> [socket, ...]
    MAX_IDLE  = 4

    @classmethod
    def acquire(cls, key):
        with cls._lock:
            bucket = cls._pool.get(key)
            if bucket:
                return bucket.pop()
        return None

    @classmethod
    def release(cls, key, sock):
        with cls._lock:
            bucket = cls._pool.setdefault(key, [])
            if len(bucket) < cls.MAX_IDLE:
                bucket.append(sock)
                return
        try:
            sock.close()
        except Exception:
            pass

    @classmethod
    def invalidate(cls, key):
        with cls._lock:
            bucket = cls._pool.pop(key, [])
        for s in bucket:
            try:
                s.close()
            except Exception:
                pass

    @classmethod
    def invalidate_proxy(cls, proxy_id):
        """Descarta todos os sockets pooled deste proxy — usado quando o
        transport SSH subjacente morre (os canais sobre ele morrem junto)."""
        with cls._lock:
            dead = [k for k in cls._pool if k[0] == proxy_id]
            buckets = [cls._pool.pop(k) for k in dead]
        for bucket in buckets:
            for s in bucket:
                try:
                    s.close()
                except Exception:
                    pass

    @classmethod
    def close_all(cls):
        with cls._lock:
            buckets = list(cls._pool.values())
            cls._pool.clear()
        for bucket in buckets:
            for s in bucket:
                try:
                    s.close()
                except Exception:
                    pass


# ──────────────────────────────────────────────────────────────────────────────
# 3. Motor principal
# ──────────────────────────────────────────────────────────────────────────────

class _AdaptadorOrigem(requests.adapters.HTTPAdapter):
    """HTTPAdapter cujas conexões saem com um IP de origem fixo (o do túnel
    OpenVPN do cliente — ver clientes.vpn_rota)."""

    def __init__(self, origem, **kwargs):
        self._origem = origem
        super().__init__(**kwargs)

    def init_poolmanager(self, *args, **kwargs):
        kwargs['source_address'] = (self._origem, 0)
        super().init_poolmanager(*args, **kwargs)


class _DiretoNaoConecta(Exception):
    """O alvo nem aceitou a conexão TCP a partir do servidor do CRM."""


def _nao_conectou(e) -> bool:
    """True só quando a conexão TCP não abriu (timeout de conexão, recusada,
    sem rota). Resposta ruim de quem conectou (fechou sem responder, timeout
    de leitura) não conta: o túnel não resolveria e só atrasaria o erro."""
    if isinstance(e, requests.exceptions.ConnectTimeout):
        return True
    if isinstance(e, requests.exceptions.ConnectionError):
        motivo = getattr(e.args[0], 'reason', None) if e.args else None
        return isinstance(motivo, (urllib3.exceptions.NewConnectionError,
                                   urllib3.exceptions.ConnectTimeoutError))
    return False


class ProxyEngine:
    """
    Decide a rota (direto vs. túnel SSH) e executa a requisição HTTP/HTTPS.

    Para IPs privados via túnel SSH:
      - Cria LocalTunnelServer (TCP local → SSH → equipamento)
      - Conecta com socket.create_connection() → socket TCP real
      - Para HTTPS: ssl.wrap_socket(socket_real, server_hostname=ip_equipamento)
        → SNI correto enviado ao equipamento
      - Executa requisição com http.client usando o socket pré-conectado
    """

    STRIP_HEADERS = {
        'x-frame-options',
        'content-security-policy',
        'x-content-security-policy',
        'x-webkit-csp',
        'content-security-policy-report-only',
        'content-encoding',
        'content-length',   # Django recalcula após rewrite; original truncaria a resposta
        'transfer-encoding',
        'connection',
        'keep-alive',
        'public-key-pins',
        'strict-transport-security',
    }

    _ssh_pool = SSHConnectionPool()

    def __init__(self, proxy_server=None, device_username: str = None, device_password: str = None,
                 origem: str = None, forcar_tunel: bool = False,
                 tunel_se_direto_falhar: bool = False):
        self.proxy_server    = proxy_server
        # IP público: tenta direto do servidor do CRM e, se não conectar
        # (timeout/recusado/sem rota), repete pelo proxy SSH do cliente.
        self.tunel_se_direto_falhar = tunel_se_direto_falhar
        # Caminho usado na última requisição: 'direto' | 'tunel' | 'direto+tunel'
        self.caminho         = None
        # Roteador avulso da aba Ferramentas: IP público também sai pelo proxy
        # SSH do cliente — o CRM nunca abre conexão direta para um alvo digitado.
        self.forcar_tunel    = forcar_tunel
        self.device_username = device_username or ''
        self.device_password = device_password or ''
        # IP do túnel OpenVPN do cliente: o caminho direto sai com essa origem
        # para usar a tabela de rotas isolada do túnel (clientes.vpn_rota).
        self.origem          = origem

    # ── Helpers estáticos ─────────────────────────────────────────────────────

    @staticmethod
    def is_private_ip(hostname: str) -> bool:
        try:
            return ipaddress.ip_address(hostname).is_private
        except (ValueError, TypeError):
            return False

    @staticmethod
    def get_error_page(msg: str) -> str:
        return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<title>Erro de Conexão</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#0d1117;color:#cdd9e5;font-family:'Segoe UI',system-ui,sans-serif;
     display:flex;align-items:center;justify-content:center;min-height:100vh}}
.card{{background:#161b22;border:1px solid #30363d;border-radius:12px;
       padding:48px 40px;max-width:540px;text-align:center;box-shadow:0 8px 32px #0006}}
.icon{{font-size:56px;margin-bottom:20px}}
h2{{color:#f85149;font-size:1.6rem;margin-bottom:16px}}
p{{color:#8b949e;line-height:1.7;font-size:.95rem}}
code{{background:#21262d;padding:2px 6px;border-radius:4px;font-size:.85rem;color:#79c0ff}}
</style></head><body>
<div class="card">
<div class="icon">&#9888;&#65039;</div>
<h2>Erro de Conexão</h2>
<p>{msg}</p>
</div></body></html>"""

    # ── Contexto SSL permissivo para equipamentos embedded ────────────────────

    _ssl_ctx_cache: ssl.SSLContext = None
    _ssl_ctx_lock = threading.Lock()

    @classmethod
    def _make_ssl_context(cls, server_hostname: str = None) -> ssl.SSLContext:
        """
        Cria SSLContext sem verificação de certificado e com suporte a TLS antigo.
        Cacheado globalmente — mesmas configurações para todos os hosts.
        O server_hostname é usado apenas em wrap_socket (SNI), não no contexto.
        """
        if cls._ssl_ctx_cache is not None:
            return cls._ssl_ctx_cache
        with cls._ssl_ctx_lock:
            if cls._ssl_ctx_cache is not None:
                return cls._ssl_ctx_cache
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            ctx.check_hostname = False
            ctx.verify_mode    = ssl.CERT_NONE

            # TLS 1.0/1.1 são comuns em equipamentos antigos
            for ver in ('TLSv1', 'TLSv1_1', 'TLSv1_2'):
                try:
                    ctx.minimum_version = getattr(ssl.TLSVersion, ver)
                    break
                except (AttributeError, ssl.SSLError, OSError):
                    continue

            # SECLEVEL=0 aceita RSA 512+ (equipamentos antigos)
            for ciphers in ('DEFAULT@SECLEVEL=0', 'DEFAULT'):
                try:
                    ctx.set_ciphers(ciphers)
                    break
                except ssl.SSLError:
                    continue

            cls._ssl_ctx_cache = ctx
            return ctx

    # ── Reuso de sessão TLS (handshake abreviado) ──────────────────────────────
    # Mesmo quando não há socket pooled para reaproveitar (miss do
    # _TunnelConnPool, ou primeira requisição), guardamos a sessão TLS por
    # (host, porta) e a repassamos ao próximo wrap_socket(). O servidor pode
    # então pular a troca de chaves assimétrica (a parte cara do handshake em
    # CPUs fracas de equipamento embarcado) e fazer só o "abbreviated
    # handshake". Se o equipamento não suportar retomada de sessão, o ssl
    # simplesmente faz o handshake completo normalmente — sem risco.
    _tls_session_cache: dict = {}
    _tls_session_lock = threading.Lock()

    @classmethod
    def _get_cached_tls_session(cls, host: str, port: int):
        with cls._tls_session_lock:
            return cls._tls_session_cache.get((host, port))

    @classmethod
    def _save_tls_session(cls, host: str, port: int, session):
        if session is None:
            return
        with cls._tls_session_lock:
            cls._tls_session_cache[(host, port)] = session

    # ── Sessão HTTP compartilhada do caminho direto ─────────────────────────────
    # requests.request() cria uma Session por chamada: cada asset de uma página
    # (o Proxmox carrega dezenas) abria TCP e refazia o handshake TLS do zero.
    # Medido no PBS da Conecta ISP (via OpenVPN): 546 ms por requisição pequena
    # sem reuso contra 177 ms com a conexão reaproveitada. A sessão é única no
    # processo (o Daphne atende o proxy web num processo só), com pool por
    # host:porta. O cookie jar recusa tudo: cookie de equipamento nunca pode
    # ficar guardado aqui, porque a sessão é compartilhada entre usuários e
    # acessos — o Cookie de cada requisição vem só do browser (a<id>_NOME).
    # Com origem (túnel OpenVPN), uma sessão à parte por origem: o pool de
    # conexões não pode misturar a saída pela internet com a do túnel.
    _http_session = None
    _http_sessoes_origem: dict = {}
    _http_session_lock = threading.Lock()

    @staticmethod
    def _nova_sessao(origem=None) -> requests.Session:
        sessao = requests.Session()
        sessao.cookies.set_policy(http.cookiejar.DefaultCookiePolicy(allowed_domains=[]))
        if origem:
            adaptador = _AdaptadorOrigem(origem, pool_connections=64, pool_maxsize=16)
        else:
            adaptador = requests.adapters.HTTPAdapter(pool_connections=64, pool_maxsize=16)
        sessao.mount('http://', adaptador)
        sessao.mount('https://', adaptador)
        return sessao

    @classmethod
    def _sessao_direta(cls, origem=None) -> requests.Session:
        if origem:
            with cls._http_session_lock:
                sessao = cls._http_sessoes_origem.get(origem)
                if sessao is None:
                    sessao = cls._http_sessoes_origem[origem] = cls._nova_sessao(origem)
                return sessao
        if cls._http_session is not None:
            return cls._http_session
        with cls._http_session_lock:
            if cls._http_session is None:
                cls._http_session = cls._nova_sessao()
            return cls._http_session

    # ── Método principal ──────────────────────────────────────────────────────

    def do_request(self, method: str, url: str,
                   headers: dict = None, body: bytes = None,
                   timeout: tuple = (8, 25)):
        """
        Executa requisição HTTP/HTTPS.
        Retorna objeto _Resp ou None em caso de falha.
        """
        parsed      = urlparse(url)
        target_host = parsed.hostname
        target_port = parsed.port or (443 if parsed.scheme == 'https' else 80)
        scheme      = parsed.scheme

        use_tunnel = bool(self.proxy_server and (self.forcar_tunel or self.is_private_ip(target_host)))

        if not use_tunnel and self.proxy_server and self.tunel_se_direto_falhar:
            if self.direto_inacessivel(target_host, target_port):
                use_tunnel = True
            else:
                # Conexão curta no direto: se o alvo não abre do servidor, o
                # usuário não espera os 8 s inteiros antes do túnel.
                try:
                    self.caminho = 'direto'
                    return self._direct(method, url, headers or {}, body,
                                        (min(timeout[0], 5), timeout[1]),
                                        levantar_se_nao_conecta=True)
                except _DiretoNaoConecta as e:
                    logger.info("[PROXY_DIRECT] %s:%s não abre direto (%s) — indo pelo proxy %s",
                                target_host, target_port, e, self.proxy_server.nome)
                    self._marcar_direto_inacessivel(target_host, target_port)
                    self.caminho = 'direto+tunel'
                    return self._via_tunnel(method, url, target_host, target_port, scheme,
                                            headers or {}, body, timeout)

        if use_tunnel:
            self.caminho = 'tunel'
            return self._via_tunnel(method, url, target_host, target_port, scheme,
                                    headers or {}, body, timeout)
        self.caminho = 'direto'
        return self._direct(method, url, headers or {}, body, timeout)

    # ── Alvo público que não abre direto do servidor ──────────────────────────
    #
    # (host, porta) → instante até o qual vai direto pelo túnel. Evita pagar o
    # timeout do direto em cada CSS/JS da página. Expira sozinho: depois do
    # prazo o direto é tentado de novo (pode ter sido liberado no firewall).

    _direto_inacessivel_ate = {}
    _DIRETO_INACESSIVEL_TTL = 600

    @classmethod
    def direto_inacessivel(cls, host, porta) -> bool:
        import time as _time
        ate = cls._direto_inacessivel_ate.get((host, int(porta)))
        return bool(ate and ate > _time.time())

    @classmethod
    def _marcar_direto_inacessivel(cls, host, porta):
        import time as _time
        cls._direto_inacessivel_ate[(host, int(porta))] = _time.time() + cls._DIRETO_INACESSIVEL_TTL

    # ── Digest Auth ───────────────────────────────────────────────────────────

    @staticmethod
    def _compute_digest_auth(method: str, uri: str, username: str,
                              password: str, www_auth: str) -> str:
        """
        Computa o valor do header Authorization: Digest para resposta a
        WWW-Authenticate: Digest.  Suporta qop=auth e sem qop.
        """
        def _find(pattern, s):
            m = re.search(pattern, s, re.IGNORECASE)
            return m.group(1) if m else ''

        realm  = _find(r'realm="([^"]*)"',   www_auth)
        nonce  = _find(r'nonce="([^"]*)"',   www_auth)
        opaque = _find(r'opaque="([^"]*)"',  www_auth)
        qop_s  = _find(r'qop="?([^",\s]+)', www_auth)

        if not realm or not nonce:
            return ''

        def md5h(s: str) -> str:
            return hashlib.md5(s.encode('utf-8')).hexdigest()

        ha1 = md5h(f'{username}:{realm}:{password}')
        ha2 = md5h(f'{method.upper()}:{uri}')

        if 'auth' in qop_s:
            nc     = '00000001'
            cnonce = _os.urandom(8).hex()
            response = md5h(f'{ha1}:{nonce}:{nc}:{cnonce}:auth:{ha2}')
            hdr = (f'Digest username="{username}", realm="{realm}", '
                   f'nonce="{nonce}", uri="{uri}", '
                   f'qop=auth, nc={nc}, cnonce="{cnonce}", '
                   f'response="{response}"')
        else:
            response = md5h(f'{ha1}:{nonce}:{ha2}')
            hdr = (f'Digest username="{username}", realm="{realm}", '
                   f'nonce="{nonce}", uri="{uri}", '
                   f'response="{response}"')

        if opaque:
            hdr += f', opaque="{opaque}"'
        return hdr

    # ── Requisição direta (IPs públicos) ──────────────────────────────────────

    def _direct(self, method, url, headers, body, timeout, levantar_se_nao_conecta=False):
        try:
            parsed_url = urlparse(url)
            port = parsed_url.port
            host_hdr = (parsed_url.hostname if port in (None, 80, 443)
                        else f'{parsed_url.hostname}:{port}')
            device_origin = f'{parsed_url.scheme}://{host_hdr}'

            merged = {**self._base_headers(),
                      'Origin':  device_origin,
                      'Referer': f'{device_origin}{parsed_url.path or "/"}'}
            for k, v in headers.items():
                kl = k.lower()
                if kl in ('origin', 'referer'):
                    continue
                # Não repassar Authorization: Digest do browser (URI incorreta);
                # o requests+HTTPDigestAuth cuida disso automaticamente
                if kl == 'authorization' and isinstance(v, str) and v.strip().lower().startswith('digest '):
                    continue
                clean_v = self._sanitize_header(k, v)
                if clean_v is not None:
                    merged[k] = clean_v

            # Se temos credenciais, requests faz o handshake Digest automaticamente
            digest_auth = (HTTPDigestAuth(self.device_username, self.device_password)
                           if self.device_username else None)

            r = self._sessao_direta(self.origem).request(
                method=method, url=url, headers=merged,
                data=body or None, verify=False,
                allow_redirects=False, timeout=timeout,
                auth=digest_auth, stream=True,
            )
            try:
                r._content = _ler_requests_limitado(r)
            except RespostaGrandeDemais:
                r.close()
                raise
            return self._wrap(r)
        except Exception as e:
            if levantar_se_nao_conecta and _nao_conectou(e):
                raise _DiretoNaoConecta(type(e).__name__) from e
            logger.error("[PROXY_DIRECT] %s %s → %s", method, url, e)
            return None

    # ── Buraco negro de PMTU no proxy SSH ─────────────────────────────────────
    #
    # ProxyIsp da DS TECH (acesso 1455): ens18 com MTU 4096 num caminho de
    # 1500. O SYN do sshd anuncia MSS 4056, o equipamento responde com
    # segmentos grandes e eles somem — resposta de 1 pacote (HTML pequeno)
    # passa, CSS/JS/png travam sem 1 byte e viram 502. O CRM não controla o
    # socket que o sshd abre, mas um `ping -M do` de 1473 bytes a partir do
    # proxy faz o roteador devolver o ICMP "fragmentation needed" e o kernel
    # guardar `mtu 1500` na rota (~10 min): conexão nova já sai com MSS 1460.
    #
    # Só entra em ação depois de um timeout sem resposta; daí em diante o par
    # (proxy, host) fica marcado e o priming é renovado antes do cache do
    # kernel expirar. Proxy sem exec (Mikrotik, shell restrito) segue como antes.
    PMTU_RENOVAR_S = 8 * 60
    _pmtu_lock = threading.Lock()
    _pmtu_primado: dict = {}   # (proxy_id, host) -> time.time() do último priming

    def _pmtu_sondar(self, target_host: str) -> bool:
        """Roda o ping com DF no proxy e diz se a rota até o host passou a ter
        MTU aprendido (`ip route get` só mostra `mtu N` nesse caso)."""
        if not self.proxy_server or ':' in target_host:
            return False
        import shlex as _shlex
        h = _shlex.quote(target_host)
        cmd = f'ping -c1 -W1 -M do -s 1473 {h} >/dev/null 2>&1; ip route get {h}'
        try:
            channel = self._ssh_pool.get_transport(self.proxy_server).open_session(timeout=5)
            channel.settimeout(8)
            channel.exec_command(cmd)
            saida = b''
            while True:
                dados = channel.recv(4096)
                if not dados:
                    break
                saida += dados
            channel.close()
        except Exception as e:
            logger.debug("[PMTU] sondagem falhou no proxy %s → %s: %s",
                         self.proxy_server.id, target_host, e)
            return False
        m = re.search(rb'\bmtu (\d+)', saida)
        if m:
            logger.info("[PMTU] proxy %s → %s: rota com mtu %s",
                        self.proxy_server.id, target_host, m.group(1).decode())
        return m is not None

    def _pmtu_aprender(self, target_host: str) -> bool:
        if not self._pmtu_sondar(target_host):
            return False
        import time as _time
        with self._pmtu_lock:
            self._pmtu_primado[(self.proxy_server.id, target_host)] = _time.time()
        return True

    def _pmtu_manter(self, target_host: str):
        if not self.proxy_server:
            return
        import time as _time
        chave = (self.proxy_server.id, target_host)
        with self._pmtu_lock:
            ultimo = self._pmtu_primado.get(chave)
            if ultimo is None or _time.time() - ultimo < self.PMTU_RENOVAR_S:
                return
            # marca antes de sondar: requisições paralelas não disparam N pings
            self._pmtu_primado[chave] = _time.time()
        self._pmtu_sondar(target_host)

    # ── Requisição via túnel SSH ──────────────────────────────────────────────

    def _via_tunnel(self, method, url, target_host, target_port, scheme,
                    headers, body, timeout):
        """
        Fluxo:
          1. Obtém transport SSH do pool
          2. LocalTunnelServer cria porta TCP local → SSH → equipamento
          3. socket.create_connection('127.0.0.1', local_port) → socket TCP real
          4. HTTPS: ssl.wrap_socket(socket_real, server_hostname=target_host)
             → handshake TLS com SNI correto (ip do equipamento, não 127.0.0.1)
          5. http.client.HTTPConnection com conn.sock = socket_pronto
          6. Retorna resposta sem seguir redirects
             (proxy_web_acesso na view já reescreve Location e devolve ao browser)
        """
        parsed   = urlparse(url)
        path     = parsed.path or '/'
        if parsed.query:
            path += '?' + parsed.query

        host_hdr = (target_host
                    if target_port in (80, 443)
                    else f'{target_host}:{target_port}')

        device_origin = f'{scheme}://{host_hdr}'
        req_headers = {
            'Host':            host_hdr,
            'Origin':          device_origin,
            'Referer':         f'{device_origin}{parsed.path or "/"}',
            'User-Agent':      ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                                'AppleWebKit/537.36 (KHTML, like Gecko) '
                                'Chrome/124.0 Safari/537.36'),
            'Accept':          'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8',
            # O Accept-Encoding do navegador é descartado (pode pedir br/zstd,
            # que _build_resp não abre), mas sem nenhum o iDRAC9 dá 404 em todo
            # JS/CSS: o Apache dele só guarda os assets em .gz. Pede o que
            # _build_resp descomprime — igual ao caminho direto (_base_headers).
            'Accept-Encoding': 'gzip, deflate',
            'Connection':      'keep-alive',
        }
        for k, v in headers.items():
            kl = k.lower()
            if kl in ('accept-encoding', 'origin', 'referer'):
                continue
            if (kl == 'authorization' and isinstance(v, str)
                    and v.strip().lower().startswith('digest ')):
                continue
            clean_v = self._sanitize_header(k, v)
            if clean_v is not None:
                req_headers[k] = clean_v

        chave_disj = (self.proxy_server.id, target_host, target_port)
        if DisjuntorCanal.aberto(chave_disj):
            logger.info("[TUNNEL] %s %s recusado na hora: disjuntor aberto "
                        "(equipamento não abre canal pelo proxy)", method, url)
            return None

        try:
            # Reutiliza o LocalTunnelServer em cache para este (proxy, host, porta)
            local_port = TunnelPortCache.get_port(
                self.proxy_server, target_host, target_port, self._ssh_pool
            )
            logger.debug("[TUNNEL] %s %s → local_port=%d", method, url, local_port)

            pool_key = (self.proxy_server.id if self.proxy_server else None,
                        target_host, target_port, scheme)

            def _open_socket():
                """Abre (e opcionalmente envolve com SSL) um socket novo para o túnel.
                Reaproveita a sessão TLS do último handshake bem-sucedido com este
                host:porta quando possível — o equipamento pode pular a troca de
                chaves assimétrica (handshake abreviado), bem mais rápido em CPUs
                fracas de equipamento embarcado. Se não suportar, cai para
                handshake completo automaticamente."""
                try:
                    # Porta local: timeout curto — é loopback, deve responder em ms
                    s = socket.create_connection(('127.0.0.1', local_port), timeout=3)
                    s.settimeout(timeout[1])
                except Exception as e:
                    logger.error("[TUNNEL] Falha ao conectar na porta local %d: %s",
                                 local_port, e)
                    return None
                if scheme == 'https':
                    try:
                        ctx = self._make_ssl_context(target_host)
                        cached_session = self._get_cached_tls_session(target_host, target_port)
                        try:
                            cs = ctx.wrap_socket(s, server_hostname=target_host,
                                                  session=cached_session)
                        except ssl.SSLError:
                            # Sessão de retomada pode ter expirado no equipamento —
                            # tenta de novo com handshake completo antes de desistir.
                            s2 = socket.create_connection(('127.0.0.1', local_port), timeout=3)
                            s2.settimeout(timeout[1])
                            try:
                                s.close()
                            except Exception:
                                pass
                            s = s2
                            cs = ctx.wrap_socket(s, server_hostname=target_host)
                        cs.settimeout(timeout[1])
                        try:
                            self._save_tls_session(target_host, target_port, cs.session)
                        except Exception:
                            pass
                        return cs
                    except Exception as e:
                        logger.error("[TUNNEL] SSL falhou (SNI=%s): %s", target_host, e)
                        try:
                            s.close()
                        except Exception:
                            pass
                        return None
                return s

            def _do_request(sock, hdrs):
                conn = http.client.HTTPConnection('_')
                conn.sock = sock
                conn.request(method, path,
                             body=body if method in ('POST', 'PUT', 'PATCH') else None,
                             headers=hdrs)
                r = conn.getresponse()
                try:
                    c = _ler_http_client_limitado(r)
                except RespostaGrandeDemais:
                    r.close()
                    sock.close()
                    raise
                ck = [v for n, v in r.headers.items() if n.lower() == 'set-cookie']
                return r, c, ck

            def _reusable(resp) -> bool:
                """Só reaproveita a conexão se a fronteira do corpo da resposta
                anterior é inequívoca (Content-Length presente) e o equipamento
                não pediu para fechar — caso contrário fecha, sem risco."""
                conn_hdr = (resp.getheader('Connection', '') or '').lower()
                return (resp.getheader('Content-Length') is not None
                        and 'close' not in conn_hdr)

            def _refazer_apos_pmtu(err, sock):
                """Timeout sem resposta pode ser buraco negro de PMTU no proxy
                (ver _pmtu_sondar): se o proxy aprender o MTU do caminho, refaz
                1x numa conexão nova — as antigas nasceram com o MSS grande."""
                try:
                    sock.close()
                except Exception:
                    pass
                if not isinstance(err, TimeoutError) or not self._pmtu_aprender(target_host):
                    return None
                _TunnelConnPool.invalidate(pool_key)
                novo = _open_socket()
                if novo is None:
                    return None
                try:
                    resultado = _do_request(novo, req_headers)
                except Exception as e3:
                    logger.error("[TUNNEL] Erro na requisição HTTP após PMTU: %s", e3)
                    try:
                        novo.close()
                    except Exception:
                        pass
                    return None
                logger.info("[PMTU] %s refeita após aprender o MTU do caminho", url)
                return novo, resultado

            self._pmtu_manter(target_host)

            # ── 1ª tentativa: reaproveita socket do pool, se houver ─────────
            conn_sock = _TunnelConnPool.acquire(pool_key)
            reused    = conn_sock is not None
            if conn_sock is None:
                conn_sock = _open_socket()
                if conn_sock is None:
                    return None

            try:
                resp, content, cookies_raw = _do_request(conn_sock, req_headers)
                logger.debug("[TUNNEL] status=%d size=%d reused=%s",
                             resp.status, len(content), reused)
            except RespostaGrandeDemais:
                raise
            except Exception as e:
                if reused:
                    # Socket pooled pode ter morrido (idle timeout no equipamento) —
                    # tenta 1x com conexão nova antes de desistir.
                    logger.debug("[TUNNEL] Socket pooled morto (%s), reconectando...", e)
                    try:
                        conn_sock.close()
                    except Exception:
                        pass
                    conn_sock = _open_socket()
                    if conn_sock is None:
                        return None
                    reused = False
                    try:
                        resp, content, cookies_raw = _do_request(conn_sock, req_headers)
                        logger.debug("[TUNNEL] status=%d size=%d (retry)",
                                     resp.status, len(content))
                    except RespostaGrandeDemais:
                        raise
                    except Exception as e2:
                        logger.error("[TUNNEL] Erro na requisição HTTP: %s", e2)
                        refeito = _refazer_apos_pmtu(e2, conn_sock)
                        if refeito is None:
                            return None
                        conn_sock, (resp, content, cookies_raw) = refeito
                else:
                    logger.error("[TUNNEL] Erro na requisição HTTP: %s", e)
                    refeito = _refazer_apos_pmtu(e, conn_sock)
                    if refeito is None:
                        return None
                    conn_sock, (resp, content, cookies_raw) = refeito

            if _reusable(resp):
                _TunnelConnPool.release(pool_key, conn_sock)
            else:
                try:
                    conn_sock.close()
                except Exception:
                    pass

            # ── Retry com Digest se necessário ────────────────────────────
            if resp.status == 401 and self.device_username:
                www_auth = resp.getheader('WWW-Authenticate', '')
                if 'Digest' in www_auth:
                    auth_hdr = self._compute_digest_auth(
                        method, path,
                        self.device_username, self.device_password,
                        www_auth,
                    )
                    if auth_hdr:
                        logger.info("[TUNNEL] 401 Digest → retry com credenciais")
                        retry_headers = {**req_headers, 'Authorization': auth_hdr}
                        conn_sock2 = _open_socket()
                        if conn_sock2 is not None:
                            try:
                                resp, content, cookies_raw = _do_request(
                                    conn_sock2, retry_headers
                                )
                                logger.debug("[TUNNEL] retry status=%d size=%d",
                                             resp.status, len(content))
                            except Exception as e:
                                logger.error("[TUNNEL] Erro no retry Digest: %s", e)
                            finally:
                                try:
                                    conn_sock2.close()
                                except Exception:
                                    pass

            return self._build_resp(resp, content, cookies_raw)

        except RespostaGrandeDemais as e:
            # Não é falha do túnel: não derruba o pool SSH.
            logger.warning("[TUNNEL] Resposta recusada por tamanho (%s): %s %s",
                           e, method, url)
            return None
        except Exception as e:
            logger.exception("[TUNNEL] Erro inesperado: %s", e)
            if self.proxy_server:
                self._ssh_pool.invalidate(self.proxy_server.id)
            return None

    # ── Construir objeto de resposta a partir de http.client.HTTPResponse ─────

    @staticmethod
    def _build_resp(http_resp: http.client.HTTPResponse,
                    content: bytes, cookies_raw: list):
        """
        Converte http.client.HTTPResponse em _Resp compatível com
        o restante do código (proxy_web_acesso em views.py).
        """
        # Descomprimir se o servidor ignorou nosso pedido e comprimiu mesmo assim
        enc = http_resp.headers.get('Content-Encoding', '').lower()
        content = _descomprimir_limitado(content, enc)

        class _Resp:
            pass

        r              = _Resp()
        r.status_code  = http_resp.status
        r.content      = content
        r.cookies_raw  = cookies_raw
        r.content_type = http_resp.headers.get('Content-Type', 'text/html')

        # CaseInsensitiveDict garante que views.py possa fazer
        # resp.headers.get('Content-Type') ou resp.headers.get('Location')
        # independente do capitalização enviada pelo servidor.
        r.headers = CaseInsensitiveDict()
        for name, value in http_resp.headers.items():
            if name.lower() != 'set-cookie':
                r.headers[name] = value

        return r

    # ── Helpers internos ──────────────────────────────────────────────────────

    @staticmethod
    def _base_headers() -> dict:
        return {
            'User-Agent':      ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                                'AppleWebKit/537.36 (KHTML, like Gecko) '
                                'Chrome/124.0 Safari/537.36'),
            'Accept':          'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
        }

    @staticmethod
    def _sanitize_header(name: str, value: str):
        if not isinstance(value, str):
            return None
        if name.lower() == 'cookie':
            pairs = []
            for part in value.split(';'):
                part = part.strip()
                if not part or '=' not in part:
                    continue
                k, v = part.split('=', 1)
                k = k.strip()
                v = v.strip()
                if not k:
                    continue
                pairs.append(f'{k}={v}')
            return '; '.join(pairs) if pairs else None
        clean = value.replace('\r', '').replace('\n', '').strip()
        return clean if clean else None

    @staticmethod
    def _wrap(r: requests.Response, extra_cookies: list = None):
        """Converte requests.Response em _Resp (usado pelo método _direct)."""
        content = r.content
        enc     = r.headers.get('Content-Encoding', '').lower()
        content = _descomprimir_limitado(content, enc)

        cookies_raw = list(extra_cookies or [])
        if hasattr(r.raw, 'headers'):
            for cv in r.raw.headers.getlist('Set-Cookie'):
                if cv not in cookies_raw:
                    cookies_raw.append(cv)

        class _Resp:
            pass

        resp              = _Resp()
        resp.status_code  = r.status_code
        resp.headers      = CaseInsensitiveDict(
            {k: v for k, v in r.headers.items() if k.lower() != 'set-cookie'}
        )
        resp.content      = content
        resp.cookies_raw  = cookies_raw
        resp.content_type = r.headers.get('Content-Type', 'text/html')
        return resp

    # ── Reescrita de conteúdo ─────────────────────────────────────────────────

    def rewrite_content(self, content: bytes, content_type: str,
                        proxy_base: str, target_host: str,
                        cookie_prefix: str = '', target_port: int = None) -> bytes:
        if not content:
            return content
        ct = content_type.lower()
        if 'text/html' in ct:
            return self._rewrite_html(content, proxy_base, target_host, cookie_prefix,
                                      target_port=target_port)
        if 'text/css' in ct:
            return self._rewrite_css(content, proxy_base)
        if 'javascript' in ct:
            return self._rewrite_js(content)
        return content

    # ── React Router: basename da SPA ─────────────────────────────────────────
    #
    # SPA React com <BrowserRouter> sem basename (o padrão de quem serve na
    # raiz) lê as rotas de window.location.pathname — dentro do proxy isso é
    # "/clientes/acessos/1116/web/80/http/", que não casa com rota nenhuma. O
    # override de Location.prototype.pathname no script injetado não ajuda: no
    # Chrome pathname é propriedade própria do objeto location (unforgeable),
    # não do protótipo, então o router continua vendo o caminho do proxy. Com
    # rota coringa `<Navigate to="/">` (TOMICH OBSERVER) a tela fica em branco:
    # o Navigate pede "/", o replaceState injetado recoloca o prefixo e o router
    # cai no coringa de novo. Tudo responde 200 no log, inclusive a API.
    #
    # Mesma ideia do appSubUrl do Grafana, só que no JS: o default `"/"` do
    # basename do componente Router passa a ser window.__crmRouterBase(location)
    # (definida no script injetado no HTML), que devolve o proxy_base quando a
    # localização do router está dentro dele e "/" caso contrário — HashRouter
    # (localização vem do hash) e basename explícito continuam como estavam, e
    # fora do proxy (helper ausente) o default segue "/".
    #
    # Formato de build de produção do react-router 6:
    #   function EG(e){let{basename:t="/",children:a=null,location:n,...}=e
    _RX_ROUTER_BASENAME = re.compile(
        rb'(function\s*[\w$]+\(([\w$]+)\)\s*\{\s*let\s*\{\s*basename:\s*[\w$]+\s*=\s*)"/"(\s*,\s*children:)'
    )

    # ── location.href = '/caminho' ─────────────────────────────────────────────
    #
    # No Chrome `href` é propriedade própria (unforgeable) do objeto location,
    # então o setter de Location.prototype.href do script injetado nunca roda:
    # `location.href ='/legacy/'` (EVE-NG, logo depois do login quando há lab
    # aberto) levava o navegador para a raiz do CRM, 404 "/legacy/ não existe".
    # Atribuição de string literal com caminho absoluto passa pelo helper
    # window.__crmUrl (definido no script injetado), que põe o prefixo do proxy;
    # fora do proxy (helper ausente) o literal segue como estava. Comparação
    # (`==`) e URL com host não casam.
    _RX_LOCATION_HREF = re.compile(
        rb'''(\blocation\.href\s*=)(?!=)(\s*)((['"])/(?!/)[^'"\\\r\n]*\4)'''
    )

    @classmethod
    def _rewrite_js(cls, content: bytes) -> bytes:
        # Bundle de SPA tem MB; só entra no regex quem tem o marcador.
        if b'basename:' in content:
            content = cls._RX_ROUTER_BASENAME.sub(
                lambda m: (m.group(1)
                           + b'(window.__crmRouterBase?window.__crmRouterBase('
                           + m.group(2) + b'.location):"/")'
                           + m.group(3)),
                content,
            )
        if b'location.href' in content:
            content = cls._RX_LOCATION_HREF.sub(
                lambda m: (m.group(1) + m.group(2)
                           + b'(window.__crmUrl?window.__crmUrl(' + m.group(3) + b'):'
                           + m.group(3) + b')'),
                content,
            )
        return content

    # ── URLs absolutas que apontam para o próprio device ──────────────────────
    #
    # A troca ingênua (`http://host` → proxy_base) deixava a porta órfã grudada
    # no caminho: "http://10.0.0.5:3000/d/abc" virava
    # ".../web/3000/http:3000/d/abc" — URL inválida, 404 no Django. Só as portas
    # 80/443 eram tratadas, então qualquer device em porta alta (Grafana 3000,
    # Proxmox 8006, Zabbix 8080) caía nisso.
    #
    # Agora a porta é lida junto: se for a porta que está sendo proxyada (ou a
    # padrão do scheme), vira o próprio proxy_base; se for OUTRA porta do mesmo
    # device, vira o proxy_base daquela porta — o link continua dentro do proxy
    # em vez de escapar para o IP privado, que o navegador do operador não
    # alcança.
    _RX_PROXY_BASE = re.compile(r'^(/clientes/acessos/(?:\d+|r\d+-[0-9.]+)/web)/(\d+)/(https?)$')

    @classmethod
    def _rewrite_urls_absolutas(cls, html: str, proxy_base: str, target_host: str,
                                target_port: int = None) -> str:
        m_base = cls._RX_PROXY_BASE.match(proxy_base)
        prefixo = m_base.group(1) if m_base else None
        if target_port is None and m_base:
            target_port = int(m_base.group(2))

        rx = re.compile(
            rf'(?P<proto>https?)://{re.escape(target_host)}(?::(?P<porta>\d+))?',
            re.IGNORECASE,
        )

        def _sub(m):
            proto = m.group('proto').lower()
            porta = m.group('porta')
            # Sem porta explícita (o firmware imprimindo a própria URL canônica,
            # "http://10.0.0.5/") a aposta segura continua sendo a porta que já
            # está funcionando — muito device serve numa porta alta e mesmo
            # assim se anuncia sem porta nenhuma.
            if not porta:
                return proxy_base
            porta = int(porta)
            if porta == target_port or not prefixo:
                return proxy_base
            return f'{prefixo}/{porta}/{proto}'

        return rx.sub(_sub, html)

    # ── Grafana: sub-path do frontend ─────────────────────────────────────────
    #
    # O Grafana é uma SPA que decide as rotas pelo `appSubUrl` do bootdata
    # (`window.grafanaBootData.settings`) embutido no próprio HTML. Instalado na
    # raiz (o padrão), ele vem `""` — então o router recebe o caminho completo do
    # proxy (`/clientes/acessos/1301/web/3000/http/login`), não reconhece rota
    # nenhuma e renderiza a **própria** tela "Page not found" do Grafana. Tudo
    # carrega com 200 no log do nginx, o que faz o sintoma parecer erro do CRM.
    #
    # Reescrever `appSubUrl` para o proxy_base resolve os três usos de uma vez:
    # o basename do router passa a ser o caminho do proxy (a rota vira `/login`),
    # as chamadas de API viram `proxy_base + /api/...` e o `__webpack_public_path__`
    # dos chunks lazy vira `proxy_base + /public/build/`.
    _RX_APP_SUB_URL = re.compile(r'("appSubUrl"\s*:\s*)"[^"]*"')

    @classmethod
    def _rewrite_grafana_bootdata(cls, html: str, proxy_base: str) -> str:
        if 'grafanaBootData' not in html:
            return html
        # proxy_base nunca termina em "/" (é ".../web/<porta>/<scheme>"), que é
        # exatamente o formato que o Grafana espera em appSubUrl.
        return cls._RX_APP_SUB_URL.sub(lambda m: f'{m.group(1)}"{proxy_base}"', html)

    # ── Versão dos assets de script no HTML ───────────────────────────────────
    #
    # Device serve bundle com hash no nome e max-age longo (o TOMICH OBSERVER
    # manda 30 dias). Quem abriu o acesso antes de uma mudança em _rewrite_js
    # segue com o bundle antigo do cache: o F5 comum nem pede o JS, e o fix não
    # chega. Clear-Site-Data não serviu (não deu pra comprovar a limpeza), então
    # a URL do script muda: `?crmv=<versão>` em <script src> e modulepreload.
    #
    # Query só no <script src> de módulo carregaria o módulo duas vezes quando
    # um chunk importa o entry por "./index-X.js" (duas URLs = duas instâncias,
    # dois Reacts). O import map resolve: toda importação que cair na URL
    # original é mapeada para a versionada — uma instância só. Página que já
    # tem import map próprio não é tocada.
    # Subir a cada mudança em _rewrite_js (ou nos regex dele): sem isso o JS
    # reescrito novo não chega a quem já abriu o acesso — foi o que aconteceu
    # com o location.href do EVE-NG em 20/11/2026. O teste
    # VersaoAssetsAcompanhaRewriteJsTest trava a versão junto do código.
    VERSAO_ASSETS = '2'

    _RX_TAG_SCRIPT_OU_LINK = re.compile(r'<script\b[^>]*>|<link\b[^>]*>', re.IGNORECASE)
    _RX_TEM_IMPORTMAP = re.compile(r'<script\b[^>]*\btype\s*=\s*["\']importmap["\']', re.IGNORECASE)

    @classmethod
    def _versionar_assets(cls, html: str) -> str:
        if cls._RX_TEM_IMPORTMAP.search(html):
            return html
        mapa = {}

        def _tag(m):
            tag = m.group(0)
            if tag[:7].lower() == '<script':
                attr = 'src'
                modulo = re.search(r'\btype\s*=\s*["\']module["\']', tag, re.IGNORECASE) is not None
            elif re.search(r'\brel\s*=\s*["\']modulepreload["\']', tag, re.IGNORECASE):
                attr, modulo = 'href', True
            else:
                return tag
            ma = re.search(rf'\b{attr}\s*=\s*(["\'])([^"\']+)\1', tag, re.IGNORECASE)
            if not ma:
                return tag
            url = ma.group(2)
            if ('://' in url or url.startswith(('//', 'data:', 'blob:'))
                    or 'crmv=' in url):
                return tag
            nova = f"{url}{'&' if '?' in url else '?'}crmv={cls.VERSAO_ASSETS}"
            if modulo:
                mapa[url] = nova
            return tag[:ma.start(2)] + nova + tag[ma.end(2):]

        html = cls._RX_TAG_SCRIPT_OU_LINK.sub(_tag, html)
        if mapa:
            import json as _json
            primeira = min(html.find(n) for n in mapa.values())
            inicio = html.rfind('<', 0, primeira)
            importmap = f'<script type="importmap">{_json.dumps({"imports": mapa})}</script>\n'
            html = html[:inicio] + importmap + html[inicio:]
        return html

    # ── Import absoluto dentro de <script type="module"> inline ───────────────
    #
    # O noVNC do Proxmox (novnc-pve 1.7) não tem <script src> para o app: a
    # página carrega com `import UI from "/novnc/app.js?ver=..."` num módulo
    # inline. A troca de src/href não alcança o especificador, o navegador pedia
    # /novnc/app.js na raiz do CRM (404) e o console ficava em branco — sem
    # nem chegar a abrir a WebSocket. Reescreve `from "/x"`, `import "/x"` e
    # `import("/x")` só no corpo de <script> inline.
    _RX_SCRIPT_INLINE = re.compile(
        r'(<script\b(?![^>]*\bsrc\s*=)[^>]*>)(.*?)(</script>)',
        re.IGNORECASE | re.DOTALL,
    )
    _RX_IMPORT_ABSOLUTO = re.compile(
        r'((?:\bfrom|\bimport)\s*\(?\s*)(["\'])/(?!/|clientes/acessos)'
    )

    @classmethod
    def _rewrite_imports_inline(cls, html: str, proxy_base: str) -> str:
        if 'import' not in html:
            return html

        def _script(m):
            corpo = cls._RX_IMPORT_ABSOLUTO.sub(
                lambda mi: f'{mi.group(1)}{mi.group(2)}{proxy_base}/', m.group(2)
            )
            return m.group(1) + corpo + m.group(3)

        return cls._RX_SCRIPT_INLINE.sub(_script, html)

    _RX_META_REFRESH_URL = re.compile(
        r'''(url\s*=\s*['"]?)(/[^'";>\s]*)''', re.IGNORECASE)

    @classmethod
    def _rewrite_meta_refresh(cls, tag: str, proxy_base: str) -> str:
        """Meta refresh com URL (ex.: ESXi devolve "0;URL='/ui'" na raiz) é o
        único jeito de a página chegar à aplicação — removê-lo deixava a tela
        em branco. Reescreve o destino absoluto para dentro do proxy; o
        refresh sem URL (recarregar a própria página) continua removido."""
        if not re.search(r'url\s*=', tag, re.IGNORECASE):
            return '<!-- meta-refresh removido pelo proxy -->'

        def _url(m):
            destino = m.group(2)
            if destino.startswith(proxy_base + '/') or destino == proxy_base:
                return m.group(0)
            return m.group(1) + proxy_base + destino

        return cls._RX_META_REFRESH_URL.sub(_url, tag, count=1)

    def _rewrite_html(self, content: bytes, proxy_base: str, target_host: str,
                      cookie_prefix: str = '', target_port: int = None) -> bytes:
        try:
            html = content.decode('utf-8', errors='replace')
        except Exception:
            return content

        html = self._rewrite_urls_absolutas(html, proxy_base, target_host, target_port)

        html = self._rewrite_grafana_bootdata(html, proxy_base)

        for attr in ('href', 'src', 'action', 'data-src', 'data-url'):
            html = re.sub(
                rf'({attr}\s*=\s*["\'])/(?!clientes/acessos)',
                rf'\1{proxy_base}/',
                html
            )

        html = re.sub(
            r'(url\s*\(\s*["\']?)/(?!clientes/acessos)',
            rf'\1{proxy_base}/',
            html
        )

        html = re.sub(
            r'<meta[^>]+http-equiv=["\']refresh["\'][^>]*>',
            lambda m: self._rewrite_meta_refresh(m.group(0), proxy_base),
            html, flags=re.IGNORECASE
        )

        html = self._rewrite_imports_inline(html, proxy_base)

        html = self._versionar_assets(html)

        # NOTA: <base href> foi removido intencionalmente.
        # Com <base href>, URLs relativas no JS (ex: location.href="login.html")
        # resolvem contra a base do proxy, quebrando navegação de devices que usam
        # paths relativos. Sem <base href>, resolvem contra o URL atual do browser,
        # que já inclui o path correto do proxy (/acessos/ID/web/PORTA/SCHEME/DIR/).
        inject = f"""<script>
(function(){{
  var B='{proxy_base}';
  var P='{cookie_prefix}';
  // basename do React Router: o JS proxyado chama isto no lugar do default
  // "/" (ver ProxyEngine._rewrite_js). Só devolve o prefixo do proxy quando a
  // localização do router está dentro dele — a do HashRouter vem do hash.
  // location.href = '/caminho' no JS proxyado (ver ProxyEngine._RX_LOCATION_HREF).
  window.__crmUrl=function(u){{
    return (typeof u==='string'&&u.charAt(0)==='/'&&u.charAt(1)!=='/'&&u!==B&&u.indexOf(B+'/')!==0)?B+u:u;
  }};
  window.__crmRouterBase=function(l){{
    try{{
      var p=typeof l==='string'?l:(l&&l.pathname)||'';
      p=p.split('?')[0].split('#')[0];
      return (p===B||p.indexOf(B+'/')===0)?B:'/';
    }}catch(e){{return '/';}}
  }};
  // Intercepta document.cookie para isolar cookies por acesso:
  // getter: devolve apenas cookies com prefixo P (sem o prefixo);
  // setter: adiciona prefixo P antes de armazenar.
  // Isso impede que AIROS_SESSIONID (ou qualquer cookie de sessão) de um
  // equipamento vaze para requisições de outro equipamento.
  if(P){{
    (function(){{
      var _d=Object.getOwnPropertyDescriptor(Document.prototype,'cookie')||
             Object.getOwnPropertyDescriptor(HTMLDocument.prototype,'cookie');
      if(!_d||!_d.set)return;
      var _cg=_d.get,_cs=_d.set;
      Object.defineProperty(document,'cookie',{{
        configurable:true,
        get:function(){{
          var raw=_cg.call(this)||'';
          var out=[];
          raw.split(';').forEach(function(c){{
            c=c.trim();var eq=c.indexOf('=');
            var nm=eq>=0?c.substring(0,eq).trim():c.trim();
            var vl=eq>=0?c.substring(eq+1):'';
            if(nm.indexOf(P)===0)out.push(nm.substring(P.length)+'='+vl);
          }});
          return out.join('; ');
        }},
        set:function(v){{
          var parts=v.split(';');
          var first=parts[0];
          var eq=first.indexOf('=');
          if(eq>=0){{
            var nm=first.substring(0,eq).trim();
            if(nm&&nm.indexOf(P)!==0){{
              parts[0]=P+first.trim();
              v=parts.join(';');
            }}
          }}
          return _cs.call(this,v);
        }}
      }});
    }})();
  }}
  // Reescreve qualquer URL que aponte para o mesmo origin mas fora do proxy_base.
  // Aceita: string relativa (/path), string absoluta (https://host/path),
  //         objeto URL, objeto Request.
  function _rw(u){{
    try{{
      if(typeof u==='string'){{
        if(u.startsWith('/')&&!u.startsWith(B))return B+u;
        var p=new URL(u);
        if(p.origin===location.origin){{
          var path=p.pathname+(p.search||'');
          if(path.startsWith('/')&&!path.startsWith(B))return B+path;
        }}
      }}else if(u&&typeof u==='object'){{
        var href=(typeof u.url==='string')?u.url:(u.href||'');
        var p2=new URL(href,location.href);
        if(p2.origin===location.origin){{
          var path2=p2.pathname+(p2.search||'');
          if(path2.startsWith('/')&&!path2.startsWith(B)){{
            if(typeof u.clone==='function')return new Request(location.origin+B+path2,u);
            return new URL(B+path2,location.origin);
          }}
        }}
      }}
    }}catch(e){{}}
    return u;
  }}
  var _f=window.fetch;
  window.fetch=function(u,o){{return _f.call(this,_rw(u),o);}};
  var _x=XMLHttpRequest.prototype.open;
  XMLHttpRequest.prototype.open=function(m,u){{
    var args=Array.prototype.slice.call(arguments);
    args[1]=_rw(u);
    return _x.apply(this,args);
  }};
  // O CRM fala HTTP/2 com o navegador, e HTTP/2 não tem reason phrase: o
  // statusText chega vazio. SPAs antigas comparam com o texto (EVE-NG:
  // `statusText == 'OK'` no login) e ignoravam o 200 — repor a frase padrão.
  (function(){{
    var R={{200:'OK',201:'Created',202:'Accepted',204:'No Content',
      301:'Moved Permanently',302:'Found',304:'Not Modified',400:'Bad Request',
      401:'Unauthorized',403:'Forbidden',404:'Not Found',405:'Method Not Allowed',
      409:'Conflict',412:'Precondition Failed',500:'Internal Server Error',
      502:'Bad Gateway',503:'Service Unavailable',504:'Gateway Timeout'}};
    function _st(proto){{
      try{{
        var d=Object.getOwnPropertyDescriptor(proto,'statusText');
        if(!d||!d.get)return;
        Object.defineProperty(proto,'statusText',{{configurable:true,enumerable:d.enumerable,
          get:function(){{var t=d.get.call(this);return t||R[this.status]||t;}}}});
      }}catch(e){{}}
    }}
    _st(XMLHttpRequest.prototype);
    if(window.Response)_st(Response.prototype);
  }})();
  // Utilitário: despachar popstate+hashchange para acionar o router da SPA
  // sem recarregar a página (preservando o estado JS com role=2 pós-login).
  function _triggerRouter(){{
    try{{history.pushState(null,'',window.location.href);}}catch(e){{}}
    try{{window.dispatchEvent(new PopStateEvent('popstate',{{state:null}}));}}catch(e){{}}
    try{{window.dispatchEvent(new Event('hashchange'));}}catch(e){{}}
  }}
  // Alguns devices (ex: firmware Mimosa/Airspan) trocam o próprio scheme via
  // location.href com base numa flag de config (ex: "https" retornado pelo
  // login/status da API) comparada com location.protocol — dentro do proxy
  // o scheme "real" do browser é sempre o do CRM (https) e é independente do
  // scheme com que estamos falando com o device (embutido no path, ex:
  // ".../web/80/http/"). Sem esse guard, um device com https:false na sua
  // própria config (comum quando ele só expõe a porta 80 mesmo) força um
  // location.href="http://..." assim que o app carrega — o CRM não serve
  // HTTP puro, então o navegador é bounced de volta pro HTTPS, recarregando
  // a página do zero e derrubando o estado de login da SPA (parece um loop
  // infinito de "faço login e volta pra tela de login").
  function _isSchemeSwapNoop(u){{
    try{{
      if(typeof u!=='string')return false;
      var swapped=u.replace(/^https?/i,function(m){{
        return m.toLowerCase()==='https'?'http':'https';
      }});
      return swapped===location.href;
    }}catch(e){{return false;}}
  }}
  try{{
    var d=Object.getOwnPropertyDescriptor(Location.prototype,'href');
    if(d&&d.set){{
      var os=d.set;
      Object.defineProperty(Location.prototype,'href',{{
        get:d.get,
        set:function(u){{
          if(_isSchemeSwapNoop(u))return;
          if(u&&u.startsWith('/')&&!u.startsWith(B))u=B+u;
          // Se a SPA navega para a raiz do proxy (equivalente a '/' no device),
          // não recarregar — usar pushState para preservar estado pós-login.
          if(u===B+'/'){{_triggerRouter();return;}}
          return os.call(this,u);
        }},
        configurable:true
      }});
    }}
  }}catch(e){{}}
  // Intercepta location.reload() que a SPA chama pós-login.
  // Em vez de recarregar (que destrói role=2 e mostra login novamente),
  // dispara eventos de roteamento para o SPA resolver a rota internamente.
  try{{
    var _origReload=Location.prototype.reload;
    Location.prototype.reload=function(){{_triggerRouter();}};
  }}catch(e){{}}
  // Sobrepõe location.protocol para que o device JS veja o protocolo correto
  // (evita que firmware com "https:false" tente navegar para http://).
  try{{
    var _ppd=Object.getOwnPropertyDescriptor(Location.prototype,'protocol');
    if(_ppd&&_ppd.get){{
      var _oppg=_ppd.get;
      Object.defineProperty(Location.prototype,'protocol',{{
        get:function(){{
          var p=_oppg.call(this);
          // Se estamos no proxy (URL contém proxy_base), retornar 'https:'
          // para que o SPA não tente fazer downgrade para HTTP.
          if(window.location.href.indexOf(B)>=0)return 'https:';
          return p;
        }},
        set:function(v){{
          // Bloquear tentativa de mudar para http:// via JS
          if(typeof v==='string'&&v.replace(':','').toLowerCase()==='http')return;
          if(_ppd.set)_ppd.set.call(this,v);
        }},
        configurable:true
      }});
    }}
  }}catch(e){{}}
  // Sobrepõe location.pathname para que o SPA router veja o path real do device
  // (ex: "/" em vez de "/clientes/acessos/891/web/80/http/").
  // Sem isso, o SPA não reconhece a rota e redireciona para login.
  try{{
    var _pd=Object.getOwnPropertyDescriptor(Location.prototype,'pathname');
    if(_pd&&_pd.get){{
      var _opg=_pd.get;
      Object.defineProperty(Location.prototype,'pathname',{{
        get:function(){{
          var p=_opg.call(this);
          if(p.indexOf(B)===0)return p.slice(B.length)||'/';
          return p;
        }},
        configurable:true
      }});
    }}
  }}catch(e){{}}
  // Sobrepõe src/href de elementos HTML para que URLs absolutas sem base do proxy
  // sejam corrigidas (ex: img.src='/client/img/foo.svg' → proxy_base+'/client/img/foo.svg').
  (function(){{
    function _fixProp(Proto,prop){{
      try{{
        var _d=Object.getOwnPropertyDescriptor(Proto,prop);
        if(!_d||!_d.set)return;
        var _gs=_d.get,_ss=_d.set;
        Object.defineProperty(Proto,prop,{{
          get:_gs,
          set:function(v){{
            if(typeof v==='string'&&v.indexOf('/')===0&&v.indexOf(B)!==0)v=B+v;
            return _ss.call(this,v);
          }},
          configurable:true
        }});
      }}catch(e){{}}
    }}
    _fixProp(HTMLImageElement.prototype,'src');
    _fixProp(HTMLScriptElement.prototype,'src');
    _fixProp(HTMLMediaElement.prototype,'src');
    _fixProp(HTMLIFrameElement.prototype,'src');
    _fixProp(HTMLLinkElement.prototype,'href');
    _fixProp(HTMLAnchorElement.prototype,'href');
  }})();
  // Mesmo caso do pushState: o fallback do vue-router quando pushState falha é
  // location.replace(<URL absoluta>), que sem _rw() sairia do contexto do proxy.
  ['assign','replace'].forEach(function(fn){{
    var o=window.location[fn].bind(window.location);
    window.location[fn]=function(u){{
      if(_isSchemeSwapNoop(u))return;
      var f=_rw(u);
      if(f&&typeof f==='object'&&f.href)f=f.href;
      return o(f);
    }};
  }});
  // Intercepta new WebSocket para roteá-lo pelo proxy SSH do CRM.
  // Proxmox constrói URLs como wss://crm.tomich.com.br/api2/... — sem o prefixo do proxy.
  // Reescrevemos para wss://crm.tomich.com.br/ws/proxy/<id>/<porta>/<scheme>/api2/...
  // que é tratado pelo WebSocketProxyConsumer do Django Channels.
  // B = '/clientes/acessos/<id>/web/<porta>/<scheme>'
  // split('/') => ['','clientes','acessos',id,'web',porta,scheme]
  (function(){{
    var _parts=B.split('/');
    if(_parts.length>=7&&_parts[1]==='clientes'&&_parts[2]==='acessos'){{
      var _aid=_parts[3],_aprt=_parts[5],_asch=_parts[6];
      var _WS=window.WebSocket;
      function _ProxyWS(u,p){{
        if(typeof u==='string'){{
          try{{
            var pu=new URL(u,location.href);
            if(pu.hostname===location.hostname){{
              var np=pu.pathname+(pu.search||'');
              if(np.indexOf('/ws/proxy/')!==0){{
                var wsp=pu.protocol==='wss:'?'wss:':'ws:';
                u=wsp+'//'+location.host+'/ws/proxy/'+_aid+'/'+_aprt+'/'+_asch+np;
              }}
            }}
          }}catch(e){{}}
        }}
        return p?new _WS(u,p):new _WS(u);
      }}
      _ProxyWS.prototype=_WS.prototype;
      _ProxyWS.CONNECTING=_WS.CONNECTING;
      _ProxyWS.OPEN=_WS.OPEN;
      _ProxyWS.CLOSING=_WS.CLOSING;
      _ProxyWS.CLOSED=_WS.CLOSED;
      window.WebSocket=_ProxyWS;
    }}
  }})();
  // Intercepta window.open para que popups (ex: terminal Proxmox, console VMs)
  // abram dentro do contexto do proxy em vez de ir para a raiz do CRM.
  (function(){{
    var _wo=window.open;
    window.open=function(u,name,feat){{
      if(typeof u==='string'){{
        if(u.startsWith('/')&&!u.startsWith(B))u=B+u;
        else{{try{{var p=new URL(u);if(p.origin===location.origin){{var pp=p.pathname+(p.search||'');if(pp.startsWith('/')&&!pp.startsWith(B))u=B+pp;}}}}catch(e){{}}}}
      }}
      return _wo.call(this,u,name,feat);
    }};
  }})();
  // Links injetados por script via setAttribute('href','/rota/') não passam
  // pelo setter de HTMLAnchorElement.href acima — ex: o nav-inject.js do
  // TOMICH OBSERVER clona um item do menu React e troca o href para
  // "/whatsapp/". O clique virava navegação nativa para a raiz do CRM.
  // Corrige o atributo do <a> no momento da interação (antes da navegação).
  (function(){{
    function _fixA(e){{
      try{{
        var a=e.target&&e.target.closest&&e.target.closest('a[href]');
        if(!a)return;
        var h=a.getAttribute('href');
        if(!h||h.charAt(0)==='#'||h.indexOf('//')===0||/^(javascript|mailto|tel|data|blob):/i.test(h))return;
        var f=_rw(h);
        if(typeof f==='string'&&f!==h)a.setAttribute('href',f);
      }}catch(err){{}}
    }}
    ['mousedown','click','auxclick','contextmenu','keydown'].forEach(function(ev){{
      document.addEventListener(ev,_fixA,true);
    }});
  }})();
  // React Router / Vue Router usam history.pushState e history.replaceState.
  // Sem interceptar, a navegação SPA muda a URL para a raiz do CRM (ex: https://crm/),
  // saindo do contexto do proxy.
  // O vue-router monta a URL como absoluta
  // (location.protocol+'//'+location.host+base+path), então checar só
  // startsWith('/') não pega nada — a barra de endereços virava
  // https://crm/<base do device>/<rota> e um F5 caía no 404 do Django.
  // _rw() normaliza string relativa, string absoluta do mesmo origin e URL.
  ['pushState','replaceState'].forEach(function(fn){{
    var o=history[fn].bind(history);
    history[fn]=function(st,ti,u){{
      var f=_rw(u);
      if(f&&typeof f==='object'&&f.href)f=f.href;
      return o(st,ti,f);
    }};
  }});
  function _fixAction(f){{
    var fixed=_rw(f.action||'');
    if(typeof fixed==='string'&&fixed!==f.action)f.setAttribute('action',fixed);
  }}
  // 1) Intercepta submit via evento (clique no botão, Enter, etc.)
  document.addEventListener('submit',function(e){{
    if(e.target&&e.target.tagName==='FORM')_fixAction(e.target);
  }},true);
  // 2) Intercepta form.submit() programático (não dispara evento)
  (function(){{
    var _fs=HTMLFormElement.prototype.submit;
    HTMLFormElement.prototype.submit=function(){{_fixAction(this);return _fs.call(this);}};
  }})();
  document.addEventListener('DOMContentLoaded',function(){{
    document.querySelectorAll('form').forEach(function(f){{
      var a=f.getAttribute('action')||'';
      if(a.startsWith('/')&&!a.startsWith(B))f.setAttribute('action',B+a);
      f.setAttribute('autocomplete','off');
    }});
    document.querySelectorAll('input[type=text],input[type=password],input:not([type])').forEach(function(i){{
      i.setAttribute('autocomplete','off');
    }});
  }});
}})();
</script>"""

        # Tenta injetar após <head>; caso não exista, tenta <body>, <html> ou prepend
        if re.search(r'<head[^>]*>', html, re.IGNORECASE):
            html = re.sub(
                r'(<head[^>]*>)',
                r'\1\n' + inject,
                html, count=1, flags=re.IGNORECASE
            )
        elif re.search(r'<body[^>]*>', html, re.IGNORECASE):
            html = re.sub(
                r'(<body[^>]*>)',
                r'\1\n' + inject,
                html, count=1, flags=re.IGNORECASE
            )
        elif re.search(r'<html[^>]*>', html, re.IGNORECASE):
            html = re.sub(
                r'(<html[^>]*>)',
                r'\1\n' + inject,
                html, count=1, flags=re.IGNORECASE
            )
        else:
            # Resposta sem estrutura HTML (ex: bare <script>) — injetar no início
            html = inject + '\n' + html

        return html.encode('utf-8')

    def _rewrite_css(self, content: bytes, proxy_base: str) -> bytes:
        try:
            css = content.decode('utf-8', errors='replace')
            css = re.sub(
                r'url\s*\(\s*["\']?/(?!clientes/acessos)',
                f'url({proxy_base}/',
                css
            )
            return css.encode('utf-8')
        except Exception:
            return content
