# Scheduler instruction audit

| Rule / finding | Functions newly admitted | Differential / code evidence |
|---|---:|---|
| Zero high half plus nonzero divisor uses word division; full wide fallback remains | WK pending | 200,000 host quotient/remainder comparisons match; applies to actual `cputime_adjust` source |
| Duplicate outlined scalar calculations | 0 new; diagnostic only, U owns product rule | Five calls removed in four originals; complete object checks 151 functions, 19,072 processed instructions |
| Inline transparent native-member forwarders | 0; **disabled** | 8,216 host pairs match, but full-object load rejects `R1 must be referenced or trusted` at 1,386 processed instructions |

No timing study was run. Two load/readback KVM guests dump the original and scalar-sharing candidate; a third records the rejected direct-call candidate. No scheduler function is invoked or installed. Original object: 156 functions, 18,001 processed instructions, unchanged verifier limits and 372 writer rows. Runtime/admission growth stays with WK/RT.

[`instructions.csv`](instructions.csv) lists every decoded instruction in ten selected bodies, their outlined/native forwarding callees, and native caller-path segments (`do_task_stat` / adjusted cputime; `show_stat` / CPU sums). [`calls.csv`](calls.csv) resolves the actual JIT call addresses. These are static paths, not an observed stack or a unique alignment between differently optimized instructions.

`cputime_adjust`: native61 instructions versus JIT177. Its 38-instruction limb multiply replaces one `mulq`; the 28-instruction divider loop repeats64 times instead of one `divq`. Seven spill slots produce14 frame operands. Three probe-load expansions and two NULL guards remain. [Exact offsets/origins](cputime-ranges.csv), [all body counts](code-counts.csv). The two lock calls already target native code directly. `balance_push_set` adds two nine-instruction forwarding frames; deleting them needs the missing per-CPU trusted-pointer proof. No guard or verifier contract is bypassed.

The empty `arch_cpu_idle_prepare` has native3/JIT8 instructions: five stock entry/frame instructions, not hundreds. Body-observer gaps alone cannot identify an equivalent instruction penalty. The few-nanosecond runtime target remains unproved.

Raw: `results/p-scheduler-code-audit-20261016/`; [checks](checks.csv), [identities](identities.csv). `dump.cpp` performs load/readback only; `decode.py --help` documents decoding; `annotate.py` adds static instruction origins. The disabled `direct_candidate.h` and its test preserve the failed rewrite for the pointer-contract repair.

Cleanup: removed the pushed catalog diagnostic raw and inactive derived IR, 135,143,424 allocated bytes; [paths](retirement.csv). Both existing P build roots remain active borrowed dependencies; no new build tree or canonical copy.

After publication `d35546148`, retired this cited raw run and its two inactive temporary trees: **303,706,112 allocated bytes**, zero open-file readers. Full instruction listings, counts, failure and reproduction source remain committed. No canonical artifact or active build dependency was removed.
