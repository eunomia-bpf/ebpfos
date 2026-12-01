# AOT export memory preflight

## Question

Does the existing AOT export CLI honor the required 12 GiB available-memory preflight for each batch and still complete real KVM export?

## Setup

The rung 4 canonical A continuation uses corrected Native37/global-VAR Source, matched native-entry engine44, the RUNG2 exporter, four guest CPUs and 8192 MiB guest RAM. Source, corpus preparation and target/pool binding have already completed. The earlier batch003 memory receipt records 11 GiB available: export.main called the shared helper with its default 6 GiB minimum. The outer A-stage preflight did not enforce the maintainer requirement for each later batch.

The existing call now explicitly requests minimum=12. The existing parametrized CLI control checks that this happens before export_units for both block-capable and other guest configurations; no test function was added. The next batch004 in the same full run supplies the actual KVM check. Exact paths and commands are in config.json and the raw export-memory-repair.json receipt.

## Results

| Check | Result |
| --- | --- |
| Focused existing CLI controls | Pass, 0.26 s |
| Batch004 below the minimum | Waited at 7–8 GiB available |
| Batch004 after recovery | Recorded 22 GiB available before preparing guest inputs |
| Real KVM launch and exporter | Both returned 0; host completed collection and published the batch manifest |
| Guest scratch | Removed by the existing producer after completion |

## Limits

The available-memory check does not reserve memory against other workstreams. This result establishes the host preflight and one batch’s actual KVM export, not immunity to OOM, a verified-definition total, complete rung 4 A, or B boot equivalence. No compiler, verifier, JIT, input membership or guest runtime path changed.

## Conclusion

Every fresh AOT export CLI now uses the maintainer’s 12 GiB minimum through the existing shared helper. The observed memory wait recovered and the same batch completed KVM export successfully. The sole full A continuation remains running.
