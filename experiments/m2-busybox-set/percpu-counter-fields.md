# Per-CPU counter fields on the matching BusyBox set

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

On the same 993 BusyBox-executed functions, BPF compilation rises from
**159 to 215 (+56)**; stock-verifier admissions stay **59 (+0)**. No previously
compiled or admitted function is lost. This is a compiler-coverage gain,
with no increase in the main admitted-function count.

| Paired arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Frozen compiler control | 159/993 | 59/993 |
| Generic counter fields | 215/993 | 59/993 |
| Change | +56 | 0 |

The generic machine pass now lowers `incq`, `decq`, and `decl` counter
operands through the existing typed current-CPU pointer path. It accepts
fields of named per-CPU objects and pointers loaded from native fields,
preserving every GEP and the increment/decrement operation. The old counter
rule accepted only an unoffset named global. No per-function cases, kernel
changes, or verifier changes are involved.

Both memory operands must identify the same counter. The compiler emits
stock `bpf_this_cpu_ptr` (helper 154) followed by the width-specific BPF
atomic, as in the existing named-global counter rule. The stock verifier
must establish per-CPU provenance, access bounds, write permission, and
atomic alignment. This lowering does not manufacture a typed native pointer
from a scalar address. Unsupported bases and mismatched operands are left
unchanged.

Per-CPU assembly dominates the remaining x86 compiler blockers. This rule
reduces the codegen inline-asm first-failure class from 107 to 36. Fifty-six
functions newly emit BPF, while 15 advance to other codegen failures. Of the
56 new objects, 55 fail in libbpf before verifier analysis because static
tracepoint trampolines have no external BTF; `mnt_put_write_access` reaches
a stock pointer-type rejection. Missing-BTF failures rise 4→59. Unmapped
preflight closures remain 724. The compiler improvement therefore does not
improve admission: the tracepoint import and pointer contracts remain open.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`, `results/u-busybox-cmpxchg8-20261003/candidate/`, `results/s-busybox-counter-fields-20261003/`, `results/s-busybox-counter-fields-20261003/paired.py`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#percpu-counter-fields).
