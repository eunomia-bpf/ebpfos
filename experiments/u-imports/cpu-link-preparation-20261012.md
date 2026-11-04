# Preserve CPU storage during linked-source preparation

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| The load driver retains native per-CPU sections until GS lowering binds their original storage. | **0 admission gains.** Real `_prb_read_valid` and its six real callees now prepare; KVM rejects the unchanged nullable descriptor access at 32 processed instructions. WK containing scoped check confirms the new failure. | **1,024/1,024** read-only GS records match separate native Linux, 256 per CPU on four CPUs; five packet guards remain unchanged. |

WK's scoped hub result `005630747204Z` exposed the regression: preparation
removed `.data..percpu..hot..cpu_number`, so subsequent GS lowering found zero
matching CPU symbols. The driver now preserves that storage class. Ordinary
native placement sections still receive normal BPF placement. After removing
that one section fact, paired prepared modules are identical, including all
source bodies, initializers, arguments and debug records. One CPU-placement
control and both existing output-storage controls pass.

Only this original and its actual callees are linked from WK's prepared image;
no placeholders, source checks or verifier changes. Matching fixture-free L1
`35c68d729`, image `1d1d9af62b94`, LLVM 18.1.3, four-CPU KVM, unchanged limits.
The original load entry is never executed. Its next failure is
`R2 pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first`.
Zone's dynamic CPU index/live producer and the ring's construction/nullability
obligations remain open.

The differential executes identical GS-read source: BPF reads Linux's actual
`cpu_number` slot while pinned to each CPU; native Linux runs separately on
canonical image `b068d04e3e74`, with a private GS template containing that
CPU number. This validates the read instruction and storage binding, not
execution of the rejected ring function, CPU counter writes, or general
allocation/lifetime proofs. No kernel state is modified. Annotations **+0 /
1 total**.

Raw **`results/u-cpu-link-repair-20261012/`**, [CSV](cpu-link-preparation-20261012.csv):
paired compiler logs, complete verifier output, separate native/BPF execution,
frozen compiler sources, selected source and recipes are compressed. Initial
diagnostics are retained: an output-storage test was given an already repaired
baseline, the scalar-only adapter refused GS assembly, and `--inspect` produced
no bitcode. Corrected checks complete; none of those preparation mistakes is
a verifier result. WK alone measures whole-image acceptance.

[WK containing scoped check](../../archive/history/wk-runs/wk-hubs-20261012T013553593767Z.md) at `177bec5bb` independently
confirms both CPU preparation stops disappear. The ring reaches the nullable
pointer rejection; nofault-copy reaches unresolved storage binding. Fixed
six-hub compiled/own-body/closure delta **0/0/0**, two diagnostic changes.
Raw `results/wk-hubs-20261012T013553593767Z/`; full-image admission pending.
