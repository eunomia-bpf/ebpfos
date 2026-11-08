# The persistent vmlinux no longer matched the saved image

A path named canonical can be overwritten. Using its changed vmlinux for symbol inventory or BTF IDs would join different source and runtime artifacts.

## What happened

The [M2 2026-10-10 archive](../history/2026-10-10-m2-busybox-set-rounds.md) repeatedly records a persistent ELF/hash discrepancy and refuses to recount its denominator. Its file-assembly review extracts the original ELF from the pinned image and uses saved linker-map extents. [WK history](../history/2026-10-10-wk-whole-kernel-rounds.md) explicitly avoids the changed vmlinux while retaining saved IR/BTF/image `20261006-2d3e88d9f`. The source reports the discrepancy; this lane has not established who overwrote it.

The October 1 [whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md) identifies `results/tmpfs-clean-kvm-20261001T091934Z/` as a pre-boot failure: a concurrent kernel build replaced vmlinux during BTF extraction. The next run, `...T092049Z/`, used a complete image and retained provider-load and routed Linux-mode read/append observations. This earlier record attributes its own race to concurrent construction; it does not identify the cause of the separate October 10 discrepancy.

SC hit the same discrepancy in the 2026-10-11
[record-domain check](../archive/experiments/sc-static-calls/RECORD-DOMAIN-EFFECTS-20261011.md):
the shared ELF's embedded BTF hashes to `33d4b0b76e3f`, while saved native
`vmlinux.btf` hashes to `2148e80a7b61`. The ELF query is retained as a discarded
diagnostic; the final paired query uses the saved native BTF in place. The
CSV records both identities. No canonical input was copied and no changed
ELF result supplies a compiler delta or new denominator.

## Root cause

Inference: a stable path was confused with immutable bytes. The cause of the October 10 discrepancy is unknown; do not assign it to a lane.

## Options and trade-offs

Recounting the changed ELF is easy but invalidates historical joins and apparent compiler deltas. Copying canonical assets per run wastes disk. Reading saved originals, or streaming extraction from the matching image, preserves comparability with orchestration effort and no extra canonical copy. If originals cannot be recovered, a new explicit baseline is honest. These choices support P4/P9; hashes here catch an observed bug, not a new admission gate.

Waiting for the actual image producer to finish and using its matching ELF/BTF avoids this observed race without duplicating canonical inputs. Retrying extraction against a still-changing path can mix type IDs/layouts or fail again. The repair costs coordination and rerun time; it neither changes Linux semantics or stock checking nor establishes a component-mode execution or performance result. [Tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md).

## Decision and rule location

[WK input protocol](../history/2026-10-10-wk-whole-kernel-rounds.md) and [design Measurement](../../docs/design.md) keep matching canonical inputs and require full reruns on changes.

## Notice it early

Compare actual saved identity before reading a shared path. Keep a discrepancy visible and distinguish original denominator from new-source inventory.

Establish that the shared producer is complete before BTF extraction; distinguish preparation failure from a guest or verifier verdict. The failed October 1 attempt never booted. [Tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md).

## Related lessons

[canonical inputs tmp](canonical-inputs-tmp.md), [descriptor id drift](descriptor-id-drift.md), [measurement identity drift](measurement-identity-drift.md).


## A retained seed and the final linked image are different stages,October17

The [8471-interface WK handoff/CSVs](../history/wk-runs/wk-string-catalog-20261017T000152Z/analysis.md) starts from P's older8459 BTF seed,but its actual link log already runs the newer post-kallsyms storage finalizer. A fresh replay against the final ELF finds10813 exact allocation coordinates and0 remaining moves;all8459 prior callable IDs/20362 reachable prototype records remain equal to the current final-storage guest. Inspect the actual final artifact and executed link tail before inferring a storage regression from seed age. Conversely,preserved numeric callable IDs alone do not justify old verdict reuse:the changed boot/BTF and12 extra interfaces still require matching-image cache keys. The one unchanged4CPU/4GiB bootstrap checks registry/native guards only;it adds0 original admissions,links or timing samples. Raw commands/serial/finalizer readback remain under `results/wk-string-catalog-20261017T000152Z/`.


## Retained code did not retain its native entry address,October17

The [RT339 WK readback/CSVs](../history/wk-runs/wk-runtime-progress-20261015/logretry339-readback.md) rehashes338 unchanged graph/authority pairs andall1014 retained IR/object/authority records,but269 canonical native entry coordinates still refer to an earlier ELF. Native BTF IDs stay equal. L1 resolves the actual functions andinstalls281;the observer reads old sites,reports538 mismatches andrestores281 before the new arrival. Fresh entry preparation repairs the canonical export,with339 entries matched independently to current ELF symbols and7104 successful actual entry-byte observations. Refresh ELF-dependent site metadata even when compiled triples retain their old paths/bytes. This fixes observation/intake rather than relaxing binding checks or claiming a source semantic failure. The reader also initially deduplicates boot commands by argv;control phases reuse the same argument paths,so ten retained command files have6 distinct argv butnine actual phase boots,withone explicitly copied native oracle. Use actual phase execution records rather than argv uniqueness to count boots. Failed/corrected host readers remain under `results/wk-sched-compiler-refresh-20261016T234507Z/sched/runtime-logretry-readback/`.


## Formatter IDs stayed stable while the verification image changed,October17

The [8501-interface bootstrap/CSVs](../history/wk-runs/wk-formatter-catalog-20261017T005847Z/analysis.md) independently matches all8471 prior function IDs/20386 reachable prototype nodes and69 compiler contracts,with10813 final linked storage coordinates and0 remaining moves. Thirty typed formatter-list interfaces extend the catalog;the corrected image registers8501 IDs on the same4CPU/4GiB configuration with7 guards and64 unchanged native outputs. P's first link used a stale initcall selector andskipped registration;the corrected artifact's actual registration,not preserved old IDs alone,establishes this handoff. Changed final ELF/BTF/boot still require matching-image verdict keys. Existing original body/closure checks,RT entry substrate,execution hits andper-call costs remain separate. This extends the prior catalog recurrence rather than crediting a new admission or weakening a contract.
