#!/bin/bash
# Exécuté UNE SEULE FOIS, à la première initialisation du volume PostgreSQL.
# Les variables viennent de l'environnement du conteneur (jamais de mot de passe en dur).
set -euo pipefail

# 1) Bases logiques et rôle Airflow (on se connecte à la base 'postgres')
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname postgres <<EOSQL
CREATE DATABASE retail_dwh;
CREATE ROLE airflow LOGIN PASSWORD '${AIRFLOW_DB_PASSWORD}';
CREATE DATABASE airflow_meta OWNER airflow;
EOSQL

# 2) Schéma de la source simulée (ERP)
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname retail_source <<EOSQL
CREATE SCHEMA IF NOT EXISTS erp;
COMMENT ON SCHEMA erp IS 'Source OLTP simulée : ERP et caisses';
EOSQL

# 3) Schémas Medallion de l'entrepôt
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname retail_dwh <<EOSQL
CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;
CREATE SCHEMA IF NOT EXISTS audit;
COMMENT ON SCHEMA bronze IS 'Données brutes, append-only';
COMMENT ON SCHEMA silver IS 'Données nettoyées et normalisées';
COMMENT ON SCHEMA gold   IS 'Modèle dimensionnel et KPIs';
COMMENT ON SCHEMA audit  IS 'Journal des ingestions et rejets';
EOSQL

echo ">>> Initialisation terminée : retail_source, retail_dwh, airflow_meta"
