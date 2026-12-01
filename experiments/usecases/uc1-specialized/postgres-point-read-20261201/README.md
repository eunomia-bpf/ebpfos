# PostgreSQL point read: Native profile and scoped placement (jobs 3139, 3155)

This folder holds the committed records of use case B6 of [the use-case inventory](../../../docs/evaluation/use-cases.md#b6-postgresql-point-read-native-profile-and-scoped-placement-jobs-3139-3155): A stock kernel applies one wake-up and placement behaviour to PostgreSQL point reads and to every other service on the machine.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

`experiments/usecases/uc1-specialized/postgres-point-read-20261201/point_read.py`, `experiments/usecases/pg-point-read/run.py`, `placement.patch`.
