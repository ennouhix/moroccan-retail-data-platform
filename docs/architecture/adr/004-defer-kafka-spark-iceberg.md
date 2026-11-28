# ADR-004 : Kafka, Spark et Iceberg introduits en phases 9-10

- **Statut** : Accepté
- **Date** : 2026-11-25

## Contexte
Ces technologies sont lourdes en mémoire et ne se justifient que par des besoins précis.

## Décision
- Kafka : quand un besoin temps réel existe (tickets de caisse).
- Spark et Iceberg : quand le volume est artificiellement multiplié et que time travel
  et schema evolution deviennent utiles.
- Activation par profils Docker Compose (`streaming`, `lakehouse`).

## Alternatives étudiées
Tout déployer dès le début : démonstration de technologies sans justification, machine saturée.

## Conséquences
+ Chaque outil répond à un besoin démontré. - Le streaming arrive tard dans le planning.
