# current_time queried-bit proposal (RQ7, RQ5)

The question is whether the queried-bit XOR C version shortens a real build
when published only to its build scope. Producer1848 emitted different code;
ordinary1850 accepted the version and the standalone site report remained
OPEN8/0 failures,not a full proof. Separate untimed witness1852 observed the
candidate entry in make9724 and completed0 before timing.

The frozen kernel is c6426300d83284b1a41d6fc039ca20944912e017,Native
image in the shared edit-loop-native tree. The guest uses4CPUs/2GiB with
nginx,Redis and PostgreSQL beside make -j4 of tools/lib/api/libapi.a from
the kernel tools subtree. This is not a kernel image build. The original
alternating five-pair schedule,inputs,scope and memory guard stayed fixed;
timed arms used no debugger. See [plan](../next9-time-plan.json).

Job1860/trial1795710174982655377 completed with actual receipt0 at
2026-11-27T00:26:18.935991023Z. Full raw is
/workspaces/store/trees/edit-loop-native/raw/usecase-applications/20261126-time-queried-xor-linux-five-pairs;
retained [result](cohort-1860/result.json),[pairs](cohort-1860/completed-pairs.csv)
and the per-arm raw directories include exports,serial/archive and checks.

| Pair | Control s | Candidate s | V-C s | nginx timeouts C/V | Host load1 max C/V |
|---|---:|---:|---:|---|---|
| 00 | 8.159192724 | 7.506834689 | -0.652358035 | 0/0 | 13.98/22.23 |
| 01 | 17.495169493 | 45.430317962 | +27.935148469 | 32/70 | 33.13/23.49 |
| 02 | 23.356037974 | 12.742847161 | -10.613190813 | 58/0 | 32.74/31.03 |
| 03 | 21.810012479 | 14.832292803 | -6.977719676 | 42/43 | 30.08/32.11 |
| 04 | 21.715357869 | 22.784957402 | +1.069599533 | 33/55 | 29.68/31.96 |

Operator9b2312e512 removes the workstream-added agreement and0.5% gates.
Median paired difference-0.652358035s is below0 and integrity plus
publication/restoration checks pass,so this cohort is KEPT. Pair01 and
pair04 remain slower observations without a veto. Allfive candidate
publications already restored1/1 with errors0;selection does not mean the
body remains installed. The earlier withdrawal is superseded without a rerun.

All10 arms have driver/build/ELF/validation and all16 scalar statuses0,
including named-byte integrity and pg checks. Nginx timeouts are165 across
controls and168 across candidates and remain separate from those exit codes.

| Arm | p99 ms: nginx / Redis SET / GET / PostgreSQL |
|---|---|
| pair-00-image | 444.67 / 53.983 / 42.591 / 996.45 |
| pair-00-upstream | 482.27 / 68.415 / 69.055 / 931.286 |
| pair-01-upstream | 157.27 / 58.847 / 44.735 / 15339.329 |
| pair-01-image | 432.05 / 104.063 / 142.719 / 5144.393 |
| pair-02-image | 1320.0 / 138.751 / 93.631 / 7808.864 |
| pair-02-upstream | 1220.0 / 103.231 / 119.615 / 3561.75 |
| pair-03-upstream | 1170.0 / 123.967 / 105.151 / 3458.616 |
| pair-03-image | 857.33 / 121.023 / 120.511 / 11060.448 |
| pair-04-image | 1490.0 / 123.199 / 122.367 / 5869.717 |
| pair-04-upstream | 1140.0 / 123.007 / 124.159 / 5079.778 |

The host is shared;load and vCPU wait remain recorded per arm without
exclusion or repeat. These windows do not establish a causal positive
speedup. The untimed entry witness is not a timed call-frequency or branch
count. The site report still has unresolved premises. After-withdraw named
bytes precede the actual outer restoration,and restored binding does not
prove physical retirement. This cohort qualifies under the corrected median rule. The retrospectively
earliest qualifying cohort is1623;no cohort is repeated.
