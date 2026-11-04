# Worker progress during mmap task-entry publication

Two new real KVM boots measure an unselected native mmap worker during cold graph loading, 24 actual task-view selections per boot,and final graph retirement on the same 4ef task-entry image used by the [matched agent episodes](../task-agent-episode/analysis.md). This supplies current-component observations that the earlier predicate/different-image continuity study cannot provide. Same original/proposal objects and one controller binary;copy consumption reverses in the second boot. No new component or whole-image link credit.

| Phase | Windows with a complete worker pair | Complete pairs | Request median µs | Largest clipped completion gap µs |
|---|---:|---:|---:|---:|
| cold-cohort-load | 2/2 | 25,694 | 412690.830 | 6849.666 |
| original | 0/12 | 0 | 3.385 | 14.681 |
| proposal | 0/12 | 0 | 3.745 | 13.561 |
| original-restored | 0/12 | 0 | 3.530 | 12.180 |
| native-restored | 0/12 | 0 | 3.695 | 15.271 |
| graph-retirement | 2/2 | 16 | 156.663 | 21.430 |
| baseline-before | 2/2 | 5,641 | 200951.603 | 6820.726 |
| baseline-after | 2/2 | 17,231 | 202329.547 | 7656.964 |

0/48 selections contain a complete native mmap/write/unmap pair;48 have no complete pair and remain unresolved at that granularity. There are 7 completions inside 7 selection windows;they are not complete pairs wholly inside those requests. Completions and partially overlapping pairs are separate in [every interval](intervals.csv). Cold load and graph retirement retain their actual counts rather than being hidden in per-call cost. The clipped gap is the largest part of that interval with no recorded completion,including its edges;it is not time attributed to publication or a machine-wide stall bound. [Summary](progress-summary.csv).

The largest full worker completion gap is 41.209ms and overlaps several selection windows. A short request can sit inside a much longer native operation/gap;clipping each window cannot bound that full gap or establish which work caused it. The actual short selection requests are also frequently below one ordinary worker pair's duration. No complete-pair observation is fabricated from a favorable median cadence.

The worker requests 20µs cadence using a userspace clock wait with a yield every 32 pairs. Actual start-to-start cadence: forward median 20.051µs, p99 406.909µs, maximum 41330.001µs; reverse median 20.051µs, p99 286.706µs, maximum 5347.412µs. [Worker distributions](worker-distributions.csv) retain pair duration,completion gaps and all tails; [largest 50 full completion gaps per boot](worker-tails.csv) include any interval overlap without treating overlap as cause. Reporting,yield,ordinary mmap work,scheduling and shared-host preemption all remain in these gaps. Clock-interface readbacks and CPU affinity are recorded;forcing TSC is not an independently measured cross-CPU synchronization proof.

The controller is pinned to CPU0; the worker forks and pins CPU1 **before the manager or any compiled graph exists**,so it inherits native selection and holds no view descriptors. Both map one shared backing file with separate mm trees. The selected workload maps pages 0..6 and writes page 0;the worker maps/writes page 7. Disjoint byte ownership avoids a fixture race while retaining real shared-file allocation/locking paths. The parent exercises both legacy and already-aligned clients after every selection;original/native legacy work retries 64 times while the proposal removes those retries. [All checks](checks.csv), [functional samples](samples.csv). This does not establish arbitrary mixed-version shared-state compatibility.

All 768 controller checks pass;the selected process completes 6,144 allocation units and the native worker completes 61,654 mapped/write/unmap pairs with no content/address error or retained VMA. All 12 real body instances admit and release. [Admissions/exports](admissions.csv), [exports](exports.csv), [releases](releases.csv), [five research questions](research-questions.csv). The worker stops only after the final native baseline;all measured pairs remain in compressed raw output,with no source work cap. Native mmap owns locking,permissions and lifetime validation.

These are switching-progress measurements with an extra CPU1 observer workload. They do not establish improved call cost or repeat the earlier workload-benefit result. [Identical-input ordinary mmap cost](../task-entry-identical/analysis.md) and [charged guest-episode benefit/loss](../task-agent-episode/analysis.md) retain their separate scopes. Both boots use CLOCK_MONOTONIC,actual TSC before/after, 4 CPUs/2 GiB and retained 4ef3acb80f74 image. No new verifier,JIT,kernel,KOperation or budget;the inherited 2048-subprogram ceiling versus upstream 256 and million-instruction limit are unchanged.

Raw:`results/wk-task-switch-continuity-20261017T122436Z/`:full compressed worker series,commands/serial,actual verifier/JIT outputs,and prepared/source/all-guest launch input archives. No canonical IR/BTF/image copied. [Attempts](attempts.csv), [host preparation](preparation.md). Replay:`run.py --prepare`,then`--state STATE --arm forward` and`--arm reverse`;extract with`report.py --raw RAW --out OUT`.

An [independent walk of every full completion gap](interval-readback.csv) reproduces all56 interval projections,complete-pair and completion counts. This host readback adds no KVM execution.

After result commit `7a05116e2` was pushed, all 44 archived build members matched. The completed owned build and older shortcircuit full raw were removed after confirming their analysis/CSV were pushed. [Allocated-file retirements](retirement.csv) do not state exclusive physical bytes freed. The latest episode/task-continuity full raws, six frozen replay inputs and active census remain.
