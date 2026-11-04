# Reversing the agent's comparison order

Four predeclared KVM boots measure the same prepared real bodies and ordinary native entry as the [initial agent loop](../../../../../experiments/eval/agent-evolution/analysis.md). Each holds two processes on one running kernel: PID1 is selected and the concurrent control retains the original behavior. The sequence is native BP, compiled PB, native PB, compiled BP. Each boot warms once, runs seven original/candidate pairs in its declared order, then observes its keep/rollback decision once. `B` means original and `P` the proposal; in native boots both labels execute native code. No new compiler rule, image, budget or whole-image coverage run is introduced.

Whole mprotect-pair medians (ns; seven windows/version):

| Arm | Selected B | Selected P | Control B | Control P | Decision |
|---|---:|---:|---:|---:|---|
| native-BP | 6312.32 | 6194.69 | 6223.64 | 6779.46 | native reference |
| compiled-PB | 5338.34 | 820.57 | 5456.11 | 3166.89 | keep |
| native-PB | 5889.35 | 6238.83 | 6642.09 | 6826.16 | native reference |
| compiled-BP | 5691.50 | 731.17 | 6641.00 | 2245.12 | keep |

All 594 checks pass across 128 windows, 2,560,000 protection pairs, 7,680,000 timed sentinel comparisons and 128 fork/COW checks. Each selected proposed/kept window has three VMAs; the control always has one. Actual malformed-body loads refuse at -13 in both compiled boots; both healthy bodies admit. All 31 entry-byte checks match, including final native restoration. The PB keep path explicitly republishes the candidate after its last original window; a decision label alone is not evidence of active code. [Every window](samples.csv), [paired differences](paired-windows.csv), [decisions](decisions.csv), [loads](loads.csv), [checks](checks.csv), [entries](entries.csv).

This tests whether the bounded timing decision survives one reversed schedule. It supplies neither an isolated per-call selector/binding cost nor a causal application-speed claim. Versions perform different VMA work; control timings, chronology, host scheduling and memory history remain visible. Seven windows in each of two compiled boots do not establish a general policy improvement, confidence interval or arbitrary shared-state safety. The previously observed extra VMA/resource/ENOMEM costs remain relevant. This is a repetition of one bounded demonstration, not four new component capabilities.

Raw: `results/wk-agent-order-20261017T080625Z/`; compressed plan, exact source/tools/derived inputs, build/CLI controls and all actual QEMU commands, serial logs, guest exports, verifier logs and JIT/journal data. Reproduce extracts with `python3 experiments/eval/agent-evolution/order-control/report.py --raw results/wk-agent-order-20261017T080625Z --out OUT`. Restore the retained prepared-input archive and use the regular `../run.py` with the recorded state/image and `--order BP|PB --rounds 7`; use a fresh label for every boot. Borrowed 9fee8d4a292c image, four CPUs/2GiB, before/after TSC, unchanged million-instruction budget and inherited 2048-versus-upstream-256 subprogram cap. No canonical IR/BTF/image copy is made. The whole-image linked headline remains RT's separate cohort; coverage refreshes remain twice daily.

After the result and its analysis/CSVs were pushed, 79 archived file members were byte-compared before retiring `.build/wk-whole-kernel/wk-agent-order-20261017T080625Z`: 91 regular files /74289152 allocated file bytes. [Retirement](retirement.csv). All generated CSVs reproduce byte-for-byte after deletion. Only the active whole-image census build remains;compressed evidence and borrowed images remain. Allocated file bytes do not establish exclusive disk reclamation.
