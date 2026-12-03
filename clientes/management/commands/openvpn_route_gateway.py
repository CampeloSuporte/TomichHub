"""
Confere nas RBs (só leitura) se o .ovpn de cada VPN OpenVPN já gerada precisa
de correção: local-address do profile PPP fora da faixa do cliente.

Por que: quando o local-address do profile PPP fica fora da faixa do cliente
(VTX, 03/12/2026: local 10.255.255.255, pool 10.35.2.x/24), o cliente recusa
as rotas e não alcança nada da rede interna. Com --aplicar, cria na RB o
profile "<profile>-OVPN" (local-address na faixa) e passa para ele só os
usuários OpenVPN da plataforma — sem reexecutar a VPN nem trocar o .ovpn.

    python manage.py openvpn_route_gateway                     # só confere (leitura)
    python manage.py openvpn_route_gateway --id 92 --aplicar   # corrige uma
"""
from django.core.management.base import BaseCommand

from clientes.models import OpenVPNConfig
from clientes.openvpn_manager import atualizar_route_gateway


class Command(BaseCommand):
    help = 'Confere (e com --aplicar corrige) o local-address do profile das VPNs OpenVPN geradas.'

    def add_arguments(self, parser):
        parser.add_argument('--id', type=int, action='append', help='ID da OpenVPNConfig (repetível)')
        parser.add_argument('--aplicar', action='store_true', help='corrige na RB (cria profile -OVPN)')

    def handle(self, *args, **opts):
        qs = OpenVPNConfig.objects.filter(status='concluido').select_related('cliente').order_by('id')
        if opts.get('id'):
            qs = qs.filter(id__in=opts['id'])
        for c in qs:
            try:
                gw, mudou = atualizar_route_gateway(c.id, aplicar=opts['aplicar'])
                if mudou:
                    msg = 'CORRIGIDO' if not gw else f'ainda fora da faixa ({gw})'
                else:
                    msg = f'PRECISA corrigir (local na faixa: {gw})' if gw else 'ok (não precisa)'
            except Exception as exc:
                msg = f'ERRO: {str(exc)[:150]}'
            self.stdout.write(f'{c.id:>4}  {str(c.cliente)[:40]:<40}  {c.ppp_profile or "-":<16}  {msg}')
