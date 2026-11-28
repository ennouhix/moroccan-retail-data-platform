# ADR-001 : Architecture Medallion sur PostgreSQL et MinIO

- **Statut** : Accepté
- **Date** : 2026-11-25

## Contexte
Volumétrie cible : 3 à 5 millions de lignes de ventes sur 24 mois. Machine personnelle
limitée (8 Go de RAM), sans cloud payant. Besoin de conserver les données brutes pour rejouer les traitements.

## Décision
- Bronze : fichiers Parquet immuables dans MinIO + tables brutes dans le schéma `bronze` de PostgreSQL.
- Silver et Gold : schémas `silver` et `gold` de PostgreSQL, produits par dbt.

## Alternatives étudiées
- Tout dans PostgreSQL : pas de copie brute immuable, migration Lakehouse plus difficile.
- Tout sur Spark + Iceberg dès le départ : consommation mémoire disproportionnée pour ce volume.
- DuckDB : excellent, mais moins représentatif des entrepôts d'entreprise et d'Airflow/dbt en équipe.

## Conséquences
+ Léger, reproductible, rejouable. + Chemin de migration naturel vers Iceberg.
- Deux copies du Bronze (MinIO et PostgreSQL) : acceptée pour la pédagogie et la reprise sur incident.
