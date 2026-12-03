"""
Confere nas RBs (só leitura) se o .ovpn de cada VPN OpenVPN já gerada precisa
de route-gateway próprio e grava `OpenVPNConfig.ovpn_route_gateway`.

Por que: quando o local-address do profile PPP fica fora da faixa do cliente
(VTX, 03/12/2026: local 10.255.255.255, pool 10.35.2.x/24), o cliente recusa
as rotas e não alcança nada da rede interna. Com o campo preenchido, o
download do .ovpn já sai corrigido, sem reexecutar a VPN na RB.

    python manage.py openvpn_route_gateway            # todas as concluídas
    python manage.py openvpn_route_gateway --id 92    # só uma
"""
from django.core.management.base import BaseCommand

from clientes.models import OpenVPNConfig
from clientes.openvpn_manager import atualizar_route_gateway


class Command(BaseCommand):
    help = 'Confere/grava o route-gateway do .ovpn das VPNs OpenVPN já geradas (só leitura na RB).'

    def add_arguments(self, parser):
        parser.add_argument('--id', type=int, action='append', help='ID da OpenVPNConfig (repetível)')

    def handle(self, *args, **opts):
        qs = OpenVPNConfig.objects.filter(status='concluido').select_related('cliente').order_by('id')
        if opts.get('id'):
            qs = qs.filter(id__in=opts['id'])
        for c in qs:
            try:
                gw = atualizar_route_gateway(c.id)
                msg = f'route-gateway {gw}' if gw else 'ok (não precisa)'
            except Exception as exc:
                msg = f'ERRO: {str(exc)[:150]}'
            self.stdout.write(f'{c.id:>4}  {str(c.cliente)[:40]:<40}  {c.ppp_profile or "-":<16}  {msg}')
