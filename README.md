# Moroccan Retail Data Platform

Plateforme Data Engineering de bout en bout pour un réseau de distribution marocain
(simulation) : ingestion, architecture Medallion, modélisation dimensionnelle,
orchestration, qualité, streaming et restitution BI. Tout fonctionne en local.

## Statut

| Phase | Contenu | État |
|---|---|---|
| 1 | Architecture et conception | En cours |
| 2-12 | Voir `docs/` | À venir |

## Démarrage rapide

    cp .env.example .env     # puis modifier les mots de passe
    make up                  # PostgreSQL + MinIO
    make ps                  # vérifier l'état

- MinIO Console : http://localhost:9001
- PostgreSQL : localhost:5432 (bases `retail_source`, `retail_dwh`)

## Architecture

Voir `docs/architecture/` et les ADR dans `docs/architecture/adr/`.

## Stack

Python, PostgreSQL, MinIO, dbt, Airflow, Great Expectations, Kafka, Spark, Iceberg, Superset, Docker Compose.
