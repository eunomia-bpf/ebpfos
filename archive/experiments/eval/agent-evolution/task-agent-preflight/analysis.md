# Native profiling can decline an unhelpful proposal before compilation

Raw:`results/wk-task-agent-preflight-20261017T150128Z/`. Six real KVM boots use the same controller and unchanged4ef3acb80f74 image,4CPUs/2GiB,actual tsc before/after and guest CLOCK_MONOTONIC. Four primary boots run always-forward,preflight-forward,preflight-reverse,always-reverse on the same already-aligned N client. A positive retry-control boot uses the raw-hint L client;one separate probe boot witnesses actual compiled entries. This continues the existing no-hook memory component and [cold-inclusive horizon result](../task-agent-cold-horizon/analysis.md),including its330ms kept loss. It changes a userspace agent’s proposal decision,not kernel dispatch or verifier semantics.

The shared helper asks whether a completed native profile has observed retries and more calls than units. The profile actually executes4096 allocations. In both primary preflight boots,the already-aligned client uses4096 calls with0 retries;the agent declines before emitting a host compilation event. In the forced controls,the same observation is retained but preparation still occurs,followed by normal verification and measured qualification. This deliberately isolates the earlier-versus-later refusal objective. The retry-control observes8192 calls/4096 retries and does propose through the same helper,so abstention is not a disconnected always-native path. This necessary call-count opportunity test does not predict future timing or prove policy correctness. [Actual profile](profile.csv),[decision](preflight.csv),[all arms](arm-counts.csv).

| Boot | Propose | Real graphs | Actual cold ms | Live source/delivery wait ms | Checks |
|---|---:|---:|---:|---:|---:|
| always-forward | 1 | 12 | 1743.869 | 920.953 | 539 |
| preflight-forward | 0 | 0 | 200.352 | 0.000 | 350 |
| preflight-reverse | 0 | 0 | 216.414 | 0.000 | 350 |
| always-reverse | 1 | 12 | 2063.476 | 863.468 | 539 |
| retry-control | 1 | 12 | 1822.179 | 1107.437 | 90 |
| observed | 1 | 12 | 2063.350 | 1298.839 | 254 |

Every proposed body is freshly composed after that same PID’s native profile,delivered over binary serial and admitted by the ordinary loader/verifier. Exact arrived bytes equal the compiled body in all four proposing boots. The existing scalar hint policy changes only mmap’s pure hint argument;munmap remains its unchanged Linux-derived body. Both exports switch together through immutable per-task views. The two abstaining boots have no compiler callback,no received object,no manager/view/admission and no selection requests. They gain no admission or placeholder credit;their actual work stays native. The source is available to the launcher but no proposal is present in any initial guest filesystem. [Fresh commands](live-compilation.csv),[cold costs](cold-costs.csv),[real admissions](admissions.csv),[requests](requests.csv).

| Primary boot | Positive charged episodes | Signed sum vs faster native s |
|---|---:|---:|
| always-forward | 0/3 | -2.237 |
| preflight-forward | 2/3 | -0.572 |
| preflight-reverse | 0/3 | -0.376 |
| always-reverse | 0/3 | -2.527 |

Each native-before,agent,native-after episode on the same selected task completes65536 already-aligned allocation units plus a64-unit probe. Three independent resident original/proposal pairs are used in each forced boot;their initial qualification executes original/proposal/original4096-unit trials. Fewer calls fails after the first round because native and proposed both use one mmap per unit;all forced primary proposals therefore refuse after real verification/qualification. Abstention avoids those optional stages and keeps native code. Neither arm shortens useful work. All refusals,each signed comparison and both native neighbors remain. [Useful-work matches](native-work-matches.csv),[trials](trials.csv),[decisions](decisions.csv),[signed episodes](episode-comparisons.csv). Copy order is reversed as recorded;shared-host scheduling,code placement,execution history and the different refusal paths prevent causal or future-profit claims.

Actual profile/preparation and optional source/delivery/admission are charged once to the first consumed copy. Qualification,useful windows,held native control probes,selections,checks/reporting and restoration remain inside actual agent wall. Final retirement is charged once to the last copy,including the empty native-only path’s measured reporting overhead. [Cost partition](cost-components.csv) sums exactly to each charged total. Host command times are nested within the guest wait and never added across clocks. Installed tools/harness builds,startup and common backing/CLONE_VM setup remain excluded,as do native oracle windows. These are charged guest episodes,not agent-lifetime profit or a production delivery price. Avoided compiler invocations and graph loads are actual counts;cross-boot elapsed differences are not isolated compiler savings.

All 2,122 checks pass over 2,479,680 completed allocation units including native profiles;all 48 actual graph instances release. The native control shares the actual CLONE_VM address space but has its own stack,descriptors,PID/group and raw-syscall-only worker. Private marker,actual bytes,addresses,VMA restoration,retries and completion counts are checked;worker disassembly has0 direct calls/FS/GS operands. [Sharing](sharing.csv),[worker](raw-control-code.csv),[functional samples](samples.csv),[release](releases.csv). Work is sequential;finite checks do not prove concurrent compatibility,arbitrary policy safety or all-eBPF mm closure. Native Linux still owns permission,locking and lifetime checks.

The separate probe observes960 compiled mmap+960 compiled munmap calls across all twelve exact selected-PID slots and0 native-control hits;its instrumented timings enter no benefit table. [Witnesses](observed-entry.csv),[diagnostic checks](observed-checks.csv),[diagnostic metadata](observed-programs.csv),[diagnostic releases](observed-releases.csv). The positive retry-control adds actual source/verification and qualification evidence;its timings enter no primary comparison. Existing algorithm demonstrations stay two,memory exports two,and distinct link gains0.

[Five research questions](research-questions.csv) keep scopes separate. [Matched ordinary-call cost](../task-component-cost/analysis.md),[switching progress tails](../task-switch-matrix/analysis.md) and [earlier cold-inclusive usefulness](../task-agent-cold-horizon/analysis.md) remain independent evidence. Selection durations in requests are synchronous API spans,not global pause or ordinary-call cost. No kernel,verifier,JIT,KOperation,code cache or budget change;inherited2048 subprograms versus upstream256 and million instructions remain disclosed. Raw contains compressed commands,serial,tables,normal verifier metadata and source/prepared/initial-guest/derived-arrival archives;no canonical IR/BTF/image copy. Replay`run.py --prepare`,six`--state STATE --arm ARM`,then`report.py --raw RAW --out OUT`.

[Host reader-controls](reader-controls.csv) add no KVM execution.

After pushed result`7f2eff2a7`,122 archived members matched;the completed owned build and older demand full raw were removed after analysis/CSV readback. [Allocated-file retirements](retirement.csv) are not net physical bytes freed. Latest cold-horizon/preflight full raws,six minimal replay inputs and active census remain.

[Post-retirement readback](retirement-readback.csv) reproduces both retained CSV sets with removed paths absent;no new KVM calls.
