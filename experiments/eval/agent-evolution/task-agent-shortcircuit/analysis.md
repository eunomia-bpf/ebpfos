# Stop qualification after an objective has already failed

Four new real KVM boots compare full three-trial qualification with early refusal, using one controller binary and the exact retained original/proposal bodies. The order is full-forward, early-forward, early-reverse, full-reverse; copy consumption reverses while load order stays fixed. This responds to the [previous run](../task-agent-regime/analysis.md): aligned-input monitoring continued for three trials despite already losing the required call-count benefit. Early mode stops only after a measured trial fails the conjunction. **Every accepted candidate still requires all three trials**, each more than 5% faster than both original neighbors, fewer actual mmap calls, and the unchanged measured qualification-cost/payback gate. No source retry/work loop, verifier check or budget is truncated.

| Boot | Initial keeps /3 | Initial refusals | Actual deployed rollbacks | Charged qualification s |
|---|---:|---:|---:|---:|
| full-forward | 3 | 0 | 3 | 2.163 |
| early-forward | 3 | 0 | 3 | 1.294 |
| early-reverse | 3 | 0 | 3 | 1.349 |
| full-reverse | 2 | 1 | 2 | 2.037 |

| Aligned-input monitoring | Trial rounds | Selected trial units | Monitor wall ms |
|---|---:|---:|---:|
| full-forward | 9 | 110,592 | 773.085 |
| early-forward | 3 | 36,864 | 256.742 |
| early-reverse | 3 | 36,864 | 252.412 |
| full-reverse | 9 | 110,592 | 775.526 |

Both versions require one mmap per aligned allocation, so all monitors fail the fewer-call requirement. Early mode therefore performs one trial per copy rather than three: exactly two thirds of these qualification trial units are avoided. This is an executed work-count reduction, not an inferred timing speedup. The table retains each boot's actual wall cost; different histories, placements and shared-host contention remain. [Per-decision costs](qualification-cost.csv), [totals](qualification-totals.csv), [every trial](trials.csv), [recomputed decisions](models.csv). Initial refusals remain separate from actual post-deployment rollback; no favorable copy or timing-only result is promoted to acceptance.

The selected process still performs 1,048,576 deployed legacy allocations, 65,536 shifted aligned allocations **before any new selection**, 65,536 after fresh monitoring, and the same native-before/after workloads and raw-hint restoration probe. All eight useful windows per copy retain their complete original work, independently of how many qualification trials ran. The held unselected process retains native code with shared backing but distinct mm/VMA trees. [Matched useful work](useful-work.csv), [all samples](samples.csv), [windows](windows.csv), [selection requests](requests.csv). This remains the same second bounded no-hook mmap loop, not a new component or arbitrary shared-state composition.

Ordinary-call cost, publication and benefit remain separate. [Legacy loop comparisons](legacy-comparisons.csv) retain signed native-neighbor differences alongside both actual qualification costs. The 11 kept legacy loops show signed steady savings of 1.185–2.107s against their faster native neighbor; 0 fail the limited observed-gain-versus-initial-qualification comparison. full-reverse copy2 passes all three timing/call trials but refuses: projected saving 605.271ms is below charged qualification 669.056ms. The prior run's145ms saving versus306ms qualification remains an adverse forecast outcome; this new cohort cannot erase it. Even a refused original loop can have a favorable signed difference between noisy native neighbors. Setup, original source composition, startup and final retirement are excluded, so this is not net agent-lifetime profit or a causal speedup estimate. [Publication API costs](publication-cost.csv) are synchronous wall times, not a machine-wide pause. [Identical-input mmap costs](../task-entry-identical/analysis.md) and [dense worker continuity](../switch-continuity-dense/analysis.md) retain their separate timing scopes; this experiment does not isolate per-call dispatch cost.

All 5,268 checks pass over 41,650,176 allocation units and 68,170,240 mmap calls (with equal munmap counts); all 24 graph instances admit and release. Exact returned alignment/addresses, shared contents, PIDs and restored VMA counts remain checked. Successful original raw-hint behavior restores after rollback. [Admission](admissions.csv), [exports](exports.csv), [releases](releases.csv), [five research questions](research-questions.csv). No new whole-image link, source proposal, kernel, JIT or KOperation. Native mmap retains locking, permission and lifetime ownership.

All boots use the same CLOCK_MONOTONIC reader, actual TSC before/after, 4 CPUs/2 GiB and retained 4ef3acb80f74 image. The inherited 2048-subprogram ceiling versus upstream 256 and million-instruction limit are unchanged. The host build is diagnostic; the four guest runs supply execution evidence. Raw:`results/wk-task-agent-shortcircuit-20261017T120155Z/` contains compressed tables/serial, commands, real verifier/JIT exports, prepared-input/source archives and all four guest launch inputs. No canonical IR/BTF/image is copied. Replay:`run.py --prepare`, then`--state STATE --arm ARM` for each declared arm; extract with`report.py --raw RAW --out OUT`.

[Host reader controls](reader-controls.csv) refuse a forged monitor keep and an omitted executed trial; neither adds KVM execution.

After result commit `5a0be93cd` was pushed, all 60 archived build members matched. The owned build and older identical-entry full raw were then removed after confirming their analysis/CSV were pushed. [Retired allocated-file counts](retirement.csv) are not a claim of exclusive physical space freed. The latest regime/shortcircuit full raws, six frozen replay inputs and active census remain.
