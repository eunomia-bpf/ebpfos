# Ordinary workload costs with the memory proposal in the full cohort

Six ordinary boots compare native, two unchanged compiled copies and the
original/revised memory policy. Two counted boots stay separate. All 80 fixed
jobs pass and each complete workload output matches. Primary unlocked batch
reductions are 58.5–62.3% for one worker and 92.9–93.8% per aggregate update for
four; the [usefulness analysis](../usefulness/cohort-policy-analysis.md) retains
copy controls, zero-hit locked cases, scope and all variation.

Whole-command ordinary original-cohort/native ratios are:

| Workload | Original/native range |
|---|---:|
| BusyBox | 0.988–1.010 |
| Round-robin workers | 1.063–1.094 |
| Pipe/syscalls | 1.005–1.029 |
| CPU accounting | 0.776–1.849 |
| Complete guarded-memory command | 0.815–0.960 |

Other unchanged/revised copies remain in the full extract; accounting spans
0.472–2.004x across all compiled copies. These large spreads prevent a
universal compiler-price or broad speedup claim. Revised/native comparisons
also include the other 338 compiled functions; they do not isolate the memory
predicate's compilation overhead. [All whole-command ratios](cohort-policy-job-ratios.csv),
[all samples](cohort-policy-workloads.csv).

No new per-call span or full caller-to-caller price is measured. This step
measures application-level usefulness under the current request; earlier
per-call medians belong to a different retained image. Root JIT sizes and
processed instructions are recorded, not execution counts or latency. The
original/revised memory roots report 508/720 bytes and 220/279 processed
instructions. Healthy log level 1 is common to all arms and reduces diagnostic
output; load timings cannot be compared with EV38's level 2/retry timings.
[Memory admissions](../safety/cohort-policy-admissions.csv),
[all cohort admissions](../safety/cohort-policy-cohort-admissions.csv).

Raw: `results/ev-eval-20261017-39/`. [Runner](../cohort_policy_run.py),
[reader](../cohort_policy_report.py), [C++ evaluation control](../cohort_policy_control.cpp).
Linux 7.1.8 build 6, four vCPUs/2 GiB, context8459 boot SHA256
`9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d`;
actual before/after TSC readbacks, no separate cross-CPU clock proof.
Clang/LLVM 18.1.3, BPF v4 bodies/BPF v3 manager/counter; GCC 13.3.0 C client.
Libsodium 1.0.18-1ubuntu0.24.04.1 is unchanged; its prebuilt compiler is unknown.
The C++ image/field tools report zero descriptor/GEP/materialized-instruction
changes; all three newly emitted objects/field tables equal EV35's bytes.
Native entry sites are freshly prepared for this ELF. The existing full-C
proposal is reused, not newly compiled or inserted into IR here.
Healthy loads use the unchanged RT loading primitive at stock log level 1;
actual negative-control logs stay at default level 2. No proof budget changes.
The inherited 2,048-subprogram ceiling differs from upstream 256; the million
instruction budget and verifier semantics are unchanged. Other Linux code
stays native under the declared boundary. No kernel/product-runtime/verifier/
JIT/authority or source-policy change; no scheduler policy or whole-image batch.
