# Mount function versions

## Question

Case 5: does a published mount function version change a userspace mount
operation within its scope, beside trusted nginx, peer nginx and PostgreSQL?

## Setup

Frozen kernel c6426300d8, the existing images, four vCPUs, 4096 MiB guest
memory. Jobs 2916-2918 ran once on 2026-11-30. The two inside arms used the
existing timestamp_truncate fixed and frozen packages respectively. Those
packages carry the same frozen clone_mnt; the word fixed in job 2917's run
name refers to timestamp_truncate only. These three runs do not compare a
changed mount body. Full paths and all numeric rows are in results.csv.

## Results

| Job | Arm | unbindable rc | loop rc | nginx req/s / p99 ms | peer req/s / p99 ms | PG TPS / p99 ms | load1 max / queue ms |
|---|---|---:|---:|---|---|---|---|
| 2916 | native-out | 0 | 3 | 15613.23 / 7.65 | 16047.45 / 7.93 | 865.530706 / 76.469 | 3.12 / 17.0394 |
| 2917 | aot-census-view-fixed | 0 | 3 | 9719.53 / 25.64 | 11648.36 / 20.65 | 771.923344 / 92.203 | 7.45 / 17.36655 |
| 2918 | aot-census-view-frozen | 0 | 3 | 9793.79 / 9.45 | 11805.25 / 9.36 | 784.934304 / 81.253 | 4.09 / 15.60021 |

unbindable_copy reports bindable, mount rc=0 and errno=0 in all three
arms. loop_cycle reports setup-failed no-device and rc=3 in all three;
the intended device-release observation was not reached. Both inside arms
report 1368 verified, 0 trusted, 1334 published/restored entries, and
publication/restoration errors 0. The outside arm has no publication.

## Next version

clone_mnt.c copies the frozen function and adds the one upstream statement
from 1ab8904ae61b, assigning T_UNBINDABLE from the old mount. clone_mnt is
published in publication-1622.csv. The existing tstamp/prepare.py supports
--function, --source, --recipe and --definition; it compiles this single
component without changing the frozen source or image. Its dry-run passed.
No changed clone_mnt component has been executed in these three runs.

## Limits and next step

The three service windows are individual concurrent runs, not paired causal
performance estimates. The loop program did not reach its functional path.
The uncommitted console probe from the preceding loop was removed before
execution; the runnable test list remains unchanged. Next, compile and
publish the upstream clone_mnt body using the existing component path.
Vulnerability programs are not executed here; source/configuration checks
can record existing protections separately.
