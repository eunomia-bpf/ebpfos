# Per-call cost stays small while the workload gain comes from a policy change

Two corrected observed native/compiled pairs compare the same C argument
regime, direction, return and CPU. Each cell retains 2,048 reservoir samples.
Both guest order and source slot order reverse. Native policy is original.

| Workers / direction | Native median | Original compiled median | Difference | Native p99 range | Compiled p99 range |
|---|---:|---:|---:|---:|---:|
| 1 / previous | 30 ns | 40 ns | +10 ns | 40–50 ns | 60–70 ns |
| 1 / next | 30 ns | 30 ns | 0 ns | 30–40 ns | 40 ns |
| 4 / previous, CPUs 0–3 | 30 ns | 40 ns | +10 ns | 50–120 ns | 60–80 ns |
| 4 / next, CPUs 0–3 | 30 ns | 30 ns | 0 ns | 30–40 ns | 40–50 ns |

[All matched comparisons](exec-call-comparisons.csv),
[all distributions and sampled maxima](exec-call-spans.csv).
Revised false-return medians are 50 ns in every case/direction/CPU. It does not
make this predicate faster. Lower application cost is consistent with avoiding
later merge work, not a measured attribution of the large four-worker gain to
a particular lock, cache effect or downstream function.

Input reads occur before the entry timestamp, warming fields used by both
bodies. The fexit timestamp precedes bookkeeping, but tracing machinery remains
inside spans. Most values have roughly 10 ns steps. Thirty-one context-switched
spans are excluded; these p99s and reservoir maxima do not bound interrupted
or whole-run latency. Equal medians do not prove zero production overhead.
The first four observer guests are diagnostics after an argument-width review
correction, with no established direction-mismatch count. Only corrected
observations supply this table. [Scope/correction](../coverage/exec-call-analysis.md).

Four contemporaneous ordinary guests run the exact EV31 binary without probes.
Whole BusyBox/CPU-accounting/round-robin/pipe compiled/native ranges are
0.858–0.918x / 1.012–1.047x / 0.639–0.979x / 1.029–1.175x. Full memory-command
ratios are 0.207–1.064x. These are one-entry commands, not all-kernel overhead.
[All job times](exec-call-workloads.csv), [ratios](exec-call-job-ratios.csv).
Observed/plain whole memory-command ratios span 0.951–1.876x, including
independent-guest variation. Unlocked revised measured batches cost
1.702–1.866x their ordinary copies. Keep rather than subtract these effects.
[Whole-command disturbance](exec-call-observer-cost.csv),
[case disturbance](exec-call-case-observer-cost.csv).

Raw: `results/ev-eval-20261016-32/`. Twelve successful serial KVM guests comprise
eight primary (four ordinary/four corrected observed) and four initial observer
diagnostics. Four vCPUs, 2 GiB, before/after TSC readbacks; no separate cross-CPU
synchronization proof. Image SHA256
`44ee138af79de0913260cba55b81eeabef9fd217b5b9eb14e459f16c5e1c8540`,
`results/rt-export-symbol-20261016-01/execution-image/bzImage`, Linux 7.1.8 #6,
Clang/LLD 18.1.3. Only the removable BPFv3 observer is compiled, with Clang
18.1.3. Commands/dependencies/source remain in raw build archives, including
the initial version. The EV31 C client (GCC 13.3.0), libsodium
1.0.18-1ubuntu0.24.04.1, loader/libc, controller and verified bodies are reused
exactly. The library's prebuilt compiler remains unknown.

Original/revised full-source roots freshly admit as 508/720 JIT bytes and
220/279 processed instructions. [Admissions](../safety/exec-call-admissions.csv).
The inherited 2,048-subprogram cap versus upstream 256, million-instruction
limit and partial native boundary remain. No kernel, product-runtime,
verifier/JIT, authority, budget or source-policy change; no whole-image batch.
[Runner](../exec_call_run.py), [reader](../exec_call_report.py).
