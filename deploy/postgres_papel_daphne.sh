#!/bin/bash
# Usuário próprio do Daphne no Postgres, com teto de conexões (01/12/2026).
#
# Por quê: Gunicorn, Daphne e Celery dividem as 100 conexões do Postgres. Em
# 01/12/2026 o proxy web prendeu 92 conexões no Daphne e o CRM inteiro deu
# ERRO 500. Com o Daphne entrando como crm_daphne (CONNECTION LIMIT 40), um
# vazamento dele derruba só o que roda no Daphne (proxy web, terminais) e o
# resto do CRM continua no ar.
#
# crm_daphne é membro de crm_user e já abre a sessão como crm_user
# (ALTER ROLE ... SET role), então tabelas, permissões e donos não mudam.
#
# Uso (como root):  bash /opt/crm/deploy/postgres_papel_daphne.sh
# Desfazer:         rm /etc/systemd/system/daphne.service.d/db.conf &&
#                   systemctl daemon-reload && systemctl restart daphne
set -euo pipefail

PW=$(grep -oP "'PASSWORD': '\K[^']+" /opt/crm/crm/settings.py)
LIMITE=${LIMITE:-40}

cd /tmp
if sudo -u postgres psql -Atc "select 1 from pg_roles where rolname='crm_daphne'" | grep -q 1; then
    sudo -u postgres psql -v ON_ERROR_STOP=1 -q -v pw="$PW" -c \
        "ALTER ROLE crm_daphne LOGIN PASSWORD :'pw' CONNECTION LIMIT $LIMITE"
else
    sudo -u postgres psql -v ON_ERROR_STOP=1 -q -v pw="$PW" -c \
        "CREATE ROLE crm_daphne LOGIN PASSWORD :'pw' CONNECTION LIMIT $LIMITE"
fi
sudo -u postgres psql -v ON_ERROR_STOP=1 -q <<SQL
GRANT crm_user TO crm_daphne;
ALTER ROLE crm_daphne SET role TO 'crm_user';
SQL

# Confere antes de ligar no Daphne: tem que agir como crm_user e ler tabelas.
PGPASSWORD="$PW" psql -h localhost -U crm_daphne crm_db -Atc \
    "select session_user || ' -> ' || current_user, (select count(*) from clientes_acesso) || ' acessos'"

mkdir -p /etc/systemd/system/daphne.service.d
cat > /etc/systemd/system/daphne.service.d/db.conf <<CONF
# Daphne entra no Postgres como crm_daphne (teto de $LIMITE conexões).
# Ver /opt/crm/deploy/postgres_papel_daphne.sh
[Service]
Environment=CRM_DB_USER=crm_daphne
CONF
chmod 644 /etc/systemd/system/daphne.service.d/db.conf
systemctl daemon-reload
systemctl restart daphne
sleep 4
systemctl is-active daphne
sudo -u postgres psql -Atc \
    "select usename, count(*) from pg_stat_activity where usename like 'crm%' group by 1"
