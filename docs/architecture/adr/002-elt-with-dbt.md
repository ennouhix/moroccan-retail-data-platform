# ADR-002 : ELT avec dbt plutôt que ETL en Python

- **Statut** : Accepté
- **Date** : 2026-11-25

## Contexte
Les transformations (nettoyage, étoile, KPIs) sont majoritairement relationnelles.
L'historique du porteur du projet repose sur du SQL et du PL/SQL.

## Décision
Python se limite à l'extraction et au chargement (EL). Toutes les transformations
Silver et Gold sont du SQL versionné, testé et documenté avec dbt.

## Alternatives étudiées
- Procédures stockées PL/pgSQL : peu testables, lineage absent, peu de bonnes pratiques CI.
- Transformations en pandas : charge mémoire élevée, logique éloignée des données.
- Spark SQL : surdimensionné à cette échelle.

## Conséquences
+ Lineage, tests et documentation automatiques. + Transformations rejouables depuis le Bronze.
- Les règles très complexes (parsing, ML) devront rester en Python ou Spark.
