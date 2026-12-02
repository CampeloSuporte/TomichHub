from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('clientes', '0131_agentconfig_grafo_contexto_ativo'),
    ]

    operations = [
        migrations.AddField(
            model_name='openvpnconfig',
            name='modo',
            field=models.CharField(choices=[('completo', 'Configurar o servidor'), ('anexar', 'Nova VPN no servidor existente')], default='completo', max_length=10),
        ),
        migrations.AddField(
            model_name='openvpnconfig',
            name='ca_nome',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='openvpnconfig',
            name='ovpn_cifra',
            field=models.CharField(blank=True, max_length=30),
        ),
        migrations.AddField(
            model_name='openvpnconfig',
            name='ovpn_auth',
            field=models.CharField(blank=True, max_length=20),
        ),
        migrations.AddField(
            model_name='openvpnconfig',
            name='ovpn_proto',
            field=models.CharField(blank=True, max_length=5),
        ),
        migrations.AddField(
            model_name='openvpnconfig',
            name='ovpn_dev',
            field=models.CharField(blank=True, max_length=5),
        ),
        migrations.AddField(
            model_name='openvpnconfig',
            name='ovpn_remote_cert_tls',
            field=models.BooleanField(default=True),
        ),
    ]
