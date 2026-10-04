# Cut-mode pointer rejection audit (2026-10-04)

The pinned matching-image BusyBox cut run has 1,031 selected functions, 855
BPF objects, and 140 stock-verifier admissions. Its image is Linux
`f696333e3` (`7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`);
the linked Clang/LLVM 18.1.3 IR is
`c9fc6ff4c7f16747e6702f3868b0323abf4232cf92c024538b35214229936fda`.
The raw four-CPU KVM baseline is
`results/u-closure-20261004/canonical-cut/`; the extracted per-root
diagnostics are `results/v-cut-pointer-audit-20261004/pointer-failures.tsv`.

| First verifier diagnostic and source pattern | Roots |
| --- | ---: |
| Native import is not an allowed kfunc; 221 distinct callees with bodies in the linked IR | 322 |
| Native read-only pointer write | 15 |
| Pointer range or arithmetic | 11 |
| Per-CPU pointer provenance | 7 |
| Unbounded loop | 6 |
| Pointer bitwise operation | 4 |
| Typed effect or memory argument | 4 |
| **Total pointer-type first failures** | **369** |

The denied-import cluster spans source files rather than one subsystem:
`fs/namei.c` has 17 roots, `mm/vma.c` 16, and `fs/file.c` and
`fs/namespace.c` 13 each. Its most frequent denied callees are `_raw_spin_lock` (29),
`_raw_spin_lock_irqsave` (13), and `kmem_cache_alloc_noprof` (8). The stock
verifier's denial is valid: FUNC BTF visibility does not grant kfunc call
permission. A source body exists in the exact linked IR for every one of the
221 named callees.

I tested a generic feedback-driven split rule: when a native import was
denied by the stock verifier, keep its linked-IR body in the caller's BPF
unit. The 221 names are extracted from guest errors, never hand selected.
This leaves the source body and stock verifier intact. The first 322-root
trial compiled 178 objects and admitted 36 in four-CPU KVM, versus 322
objects and zero admissions for those roots in the original cut. The broad
fallback made 110 roots stop at an unmapped x86 operation in a retained
callee. Its raw run is archived at
`results/v-cut-denied-fallback-20261004/pilot322.tar.gz`.

A second generic preflight filter retained only the 163 denied callees whose
source closures clear the pinned P x86 preflight. Its 322-root four-CPU KVM
trial compiled **280** and admitted **38**. It preserved all 36 broad-trial
admissions and newly admitted `anon_vma_clone` and `free_bprm`. The measured
subset movement from the original cut is **-42 compiled, +38 admitted**.
Its raw objects, coverage, and guest logs are in
`results/v-cut-denied-fallback-20261004/safe322/`. The temporary splitter
and generated deny/preflight tables are under
`results/v-cut-pointer-audit-20261004/`.

The full 1,031-root paired trial used the same image, linked IR, P table,
entry settings and 163-name filter. All eight four-vCPU KVM guest batches
exited 0 and recorded 778 matched begin/end case markers. The raw fallback
variant compiled **778** objects and admitted **173**; it gained 43 admissions
and lost ten prior admissions compared with the first cut. Retaining more
source also made 86 formerly compiled roots fail codegen, while nine newly
compiled. The raw variant therefore moves **-77 compiled / +33 admitted**.
The standard per-root verified-object selector keeps the admitted fallback
object when it passes, and otherwise retains the original cut object. After
the first full rerun, this gave **864 compiled / 183 admitted** against the
first cut's 855 / 140. Raw:
`results/v-cut-denied-fallback-20261004/full1031/`; selected coverage and
object paths: `results/v-cut-denied-fallback-20261004/selected/`.

The first selected census exposed eleven additional denied callee names;
nine cleared the same-image source preflight. The first rerun's binding
table showed twelve roots importing them. Recompiling those twelve with the
same generic rule admitted `pick_task_fair` and `internal_add_timer`; the
other ten kept their previously selected objects. The next feedback pass
exposed two more preflight-clear names in two roots. Recompiling those two
admitted `mmap_action_prepare`. The two incremental KVM rounds exited 0 and
recorded matched guest case markers. Per-root selection across all 1,031
rows now gives **864 compiled / 186 admitted**, or **+9 compiled / +46
admitted** over the original cut. Round raw and complete selected tables:
`results/v-cut-denied-fallback-20261004/{round2-nine,round3-two,selected-round3}/`.
The changed filter names occur only in the roots reevaluated according to
the full split binding table; other per-function units retain their exact
prior objects. No newly exposed denied name remains in the selected guest
failures. The remaining `verifier_pointer_type` first-failure count is 193,
including 130 denied native imports whose source bodies either failed
preflight or whose expanded units failed compilation/admission. The next
distinct group is 20 writes through pointers that the verifier exposes as
read-only.

Selecting among this lane's final objects and U's independently verified
provider-cut objects yields **868 compiled / 196 admitted** on the same
cohort (`results/v-cut-denied-fallback-20261004/combined-u-v/`). Every
selected compiled object path exists. This is a selection of already checked
variants, not a new guest execution or a composed-function result.

The rule is in the opt-in `--denied-native-imports` splitter and driver path.
The filter is generated by `select_denied_imports.py` from stock-verifier
guest failures and the matching-image source preflight. The production path
compiled and admitted `__sigqueue_free` and `update_deadline` in a two-root
four-vCPU KVM smoke run, versus zero admissions for these roots in the first
cut (`results/v-cut-pointer-audit-20261004/driver-smoke/`). The full paired
trial used the experimental splitter implementing the same rule with the
pinned driver revision; the production splitter also passed `test_cut.py`.

These are synthetic-entry verifier admissions. Neither the focused nor full
trial ran the new functions as composed BusyBox providers. The most recent
pinned-cohort route measured 23 substituted and 20 exercised functions; the
composed-function movement for this rule is **unmeasured**. Arena compat
isolation is not type verification. No verifier code, verifier budget, or
kernel source changed in these trials.
