# ADR-003 : Une seule instance PostgreSQL, plusieurs bases logiques

- **Statut** : Accepté
- **Date** : 2026-11-25

## Contexte
Il faut une source OLTP simulée, un entrepôt et une base de métadonnées Airflow, sur une machine à RAM limitée.

## Décision
Une instance PostgreSQL 16 avec trois bases : `retail_source`, `retail_dwh`, `airflow_meta`.
Les couches Medallion sont des schémas de `retail_dwh`.

## Alternatives étudiées
- Une instance par rôle : isolation réelle mais coût mémoire x3.
- Tout dans une seule base : mélange source et entrepôt, perd la séparation OLTP/OLAP.

## Conséquences
+ Faible empreinte mémoire. - Pas d'isolation des ressources : une requête lourde sur l'entrepôt peut ralentir la source simulée.
