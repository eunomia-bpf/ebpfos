# BusyBox matching-image set (canonical)

**One cohort:** 999 exact-joined BusyBox-executed functions, 107,108 traced calls. The 4-vCPU KVM image SHA-256 is `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`; matching linked IR SHA-256 is `6711fdb806cada815cbcc36441cfd07128a445c75a3a8328a47993f7d574b726`. Linux 7.1.8 `515e6c58c`, Clang/LLVM 18.1.3. The fixed names and image/IR identities are in [canonical-executed.tsv](../experiments/m2-busybox-set/cohorts/999-515e6c58c/canonical-executed.tsv) and [canonical.json](../experiments/m2-busybox-set/cohorts/999-515e6c58c/canonical.json); trace: `results/p-atomicxor8-20261003/trace/trace.txt`. The older 993-function cohort is not comparable.

The original linked IR is currently missing; the exact image survives under `.build/m2-busybox-canonical/`. The standard-driver `677feac1` run stopped after 800 compiler cases and before KVM, so it contributes no full-set result. Previous complete rounds and first-failure splits: [round history](m2-busybox-set-rounds-before-closure-cut.md). Arena compat provides isolation, not verification. Verifier admission of synthetic entries is not live replacement.

## Latest complete full-set rounds

| Landing / mode | BPF compiled | Stock verifier admitted | First failures and raw evidence |
| --- | ---: | ---: | --- |
| `c7172f31fc4a` standard closure, guest features `f8c954dc7b4d` | 260/999 | 101/999 | x86 671, external BTF 75, inline asm 61, pointer type 34, invalid access 31, unknown opcode 12, reject 6, LLVM 3, call ABI 2, libbpf open 1, memcpy 1, backend 1; x86 [split](../../experiments/m2-busybox-set/residue/c7172f31fc4a.tsv), [75-hub table](../../experiments/m2-busybox-set/hubs/c7172f31fc4a.tsv) (54 own / 617 callee); `results/m2-canonical-u-c717-20261003` |
| `677feac12fd3` workstream I typed dispatch on frozen control | 276/999 | 109/999 | x86 676, libbpf open 77, inline asm 42, invalid access 38, pointer type 36, reject 8, external BTF 7, LLVM 3, backend 2, libbpf load 1; x86 [split](../../experiments/m2-busybox-set/residue/9185fb2a113a.tsv), [79-hub table](../../experiments/m2-busybox-set/hubs/9185fb2a113a.tsv) from its frozen control preflight (56 own / 620 callee); `results/i-indirect-20261003/step5` |

`run-current.sh` selects workstream I's typed-dispatch pass when `M2_TYPED_DISPATCH_PLUGIN` and `M2_NATIVE_ADDRESSES` point to a built pass and addresses for the matching image; the default remains the standard compiler. The existing [workstream I canonical runner](../experiments/i-indirect/rerun.py) measured 276/109 on the same 999 names. That separate compiler configuration is not a delta against the standard 260/101 row. The earlier `5a34635d` typed-dispatch round reported 272 compiled / 96 admitted on its pinned control. The newly wired `run-current.sh` option has no full rerun yet because the original linked IR is missing.

## Direct-call closure hubs (full-feature preflight)

The full-feature preflight at `results/m2-canonical-fullfeatures-20261003/preflight.tsv` covers all 999 canonical roots. **671** first stop at an unmapped x86 operation: **53** in the root body and **618** solely through an extracted direct-call callee. The run's compiler census was interrupted before KVM; this table measures preflight blockers, not new admissions. Each root appears once under its first blocking callee. `form_class` is the first unmapped form in that callee, using the same labeling as the round residue. Full 74-hub table: [TSV](../../experiments/m2-busybox-set/hubs/fullfeatures-preflight.tsv); generator: [hub-table.py](../../experiments/m2-busybox-set/hub-table.py).

| Blocking callee | Roots blocked | Form class |
| --- | ---: | --- |
| `prb_reserve` | 245 | `atomic_cmpxchg64:descriptor_needed` |
| `switch_mm_irqs_off` | 112 | `section:.altinstructions` |
| `___d_drop` | 63 | `opcode:shrl` |
| `flush_tlb_kernel_range` | 33 | `opcode:invlpgb` |
| `flush_tlb_mm_range` | 29 | `opcode:invlpgb` |
| `extract_entropy` | 17 | `opcode:rdseed` |
| `refill_sheaf` | 15 | `section:.smp_locks` |
| `__d_lookup` | 12 | `opcode:shrl` |
| `bpf_selem_unlink_nofail` | 11 | `percpu_access:typed_pointer_proof_needed` |
| `handle_mm_fault` | 9 | `section:.altinstructions` |
| `strncpy_from_user` | 9 | `section:.altinstructions` |

When U lands its closure cut, record a same-image canonical pair for each round: whole closure and per-function cut, plus native calls per root. The missing original linked IR currently prevents a fresh 999-function KVM rerun.
