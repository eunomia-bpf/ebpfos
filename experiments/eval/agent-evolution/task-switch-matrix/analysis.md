# Switching observer resolution and backing-file controls

Eight new real KVM boots test the [unresolved short selections](../task-switch-continuity/analysis.md) without changing the component objects or kernel. One controller binary runs a 2×2 matrix: 20µs requested worker cadence versus continuous sampling,and shared backing with disjoint pages versus independent backing files. Unpaced sampling removes the clock wait;every arm retains reporting and a yield every32 pairs. Every configuration runs both copy-consumption orders;the reverse half also reverses configuration order. Loading always creates three resident original/proposal pairs. Actual device/inode pairs verify file identity rather than relying only on the arm label. [Configurations](configurations.csv), [per-boot outcomes](arm-summary.csv).

| Worker pacing | Backing files | Selections with complete worker pair | In-window completions | Measured median cadence µs,boot range | Largest full completion gap ms |
|---|---|---:|---:|---:|---:|
| paced | shared | 1/48 | 14 | 20.051–20.051 | 68.742 |
| unpaced | shared | 0/48 | 18 | 5.340–5.400 | 94.873 |
| unpaced | separate | 6/48 | 22 | 5.200–5.270 | 198.295 |
| paced | separate | 0/48 | 8 | 20.051–20.051 | 120.598 |

Overall,7/192 selections contain a complete pair;185 remain without one. There are 62 completions inside 55 selection windows,including pairs that began before the request. Lifecycle progress is observed in 15/16 cold-load/retirement windows;1 has no complete pair and remains unresolved. Higher pair density does not guarantee more complete-pair observations inside a few-microsecond request.

The worker remains pinned to CPU1 and forks before any manager or compiled view exists. Parent work stays on CPU0 with exactly the same 3072 complete allocation units and 24 actual selections per boot. File-shared variants map/write only page 7 in the worker while the selected process maps pages 0..6 and writes page 0. Independent-file variants retain the same page sizes,offsets and expected contents on a different memfd. [All selected samples](samples.csv), [all checks](checks.csv). Neither mode establishes arbitrary mixed-version shared-state compatibility.

| Boot | Complete-pair windows | Selection median µs | Selection maximum µs | Full gap maximum ms | Maximum-gap overlap |
|---|---:|---:|---:|---:|---|
| paced-shared-forward | 0/24 | 3.640 | 10.050 | 68.742 | cold-cohort-load |
| unpaced-shared-forward | 0/24 | 3.391 | 6.510 | 25.672 | cold-cohort-load |
| unpaced-separate-forward | 2/24 | 3.645 | 12.030 | 198.295 | baseline-after |
| paced-separate-forward | 0/24 | 3.370 | 6.951 | 120.598 | cold-cohort-load |
| paced-separate-reverse | 0/24 | 3.455 | 6.330 | 17.804 | cold-cohort-load |
| unpaced-separate-reverse | 4/24 | 4.020 | 16.180 | 10.969 | baseline-after |
| unpaced-shared-reverse | 0/24 | 3.485 | 6.300 | 94.873 | cold-cohort-load |
| paced-shared-reverse | 1/24 | 3.620 | 17.080 | 9.708 | cold-cohort-load |

All 192 selection windows retain their complete-pair,completion,partial-overlap and zero-observation cells. A completion inside a request may have begun before it;that is not a complete pair wholly inside it. [Every interval](intervals.csv). The full neighboring-completion gap includes work,reporting,yield and scheduling. The clipped gap records only its intersection with a request and cannot bound the full gap or attribute it to publication. [Full tails](worker-tails.csv), [all cadence/pair distributions](worker-distributions.csv), [matrix totals](matrix-summary.csv). Cold loading and graph retirement remain separate lifecycle intervals rather than being amortized into ordinary-call cost.

This is an observer/input control,not a kernel or compiler speedup. Different pacing creates different CPU,syscall and shared-file pressure;different boots retain placement,history and shared-host variation. The table reports observations,not a causal estimate of a file lock or publication pause. The earlier 41.209ms full gap and 0/48 complete-pair result remain in their original report;this matrix cannot erase them. Missing observations stay unresolved;no zero-cost or machine-wide pause bound follows from a favorable cadence or short API interval.

The largest full gap here is 198.295ms in `unpaced-separate-forward`,overlapping `baseline-after`. It occurs with independent backing files in a native baseline,so a shared-file/publication explanation alone is unsupported. The other long cold-load and baseline tails also remain. Neither a short clipped selection gap nor removal of the requested clock wait bounds these full gaps.

All 3,100 controller checks pass across 416,255 worker pairs and 24,576 selected allocation units. All 48 real original/proposal graph instances admit and release;they are repeated versions/copies,not 48 new functions. The worker inherits native selection before any view is created,holds no compiled view descriptor,and restores its VMA count with zero content/address errors. Native mmap retains permission,locking and lifetime ownership. [Admissions](admissions.csv), [exports](exports.csv), [releases](releases.csv), [five research questions](research-questions.csv). No new agent proposal or usefulness gain is measured.

[Identical-input ordinary mmap cost](../task-entry-identical/analysis.md), [charged guest-episode benefit/loss](../task-agent-episode/analysis.md),and these observer effects remain separate. All boots use the same CLOCK_MONOTONIC reader,actual TSC before/after, 4 CPUs/2 GiB and retained 4ef3acb80f74 image. Forced TSC is not a measured cross-CPU synchronization proof. No new verifier,JIT,kernel,KOperation or budget;the inherited 2048-subprogram ceiling versus upstream 256 and million-instruction limit stay unchanged.

Raw:`results/wk-task-switch-matrix-20261017T123358Z/`:full compressed worker series,commands/serial,real verifier/JIT outputs,and prepared/source/all-eight-guest launch input archives. No canonical IR/BTF/image copied. [Actual KVM attempts](attempts.csv), [host build attempts](build-attempts.csv), [preparation](preparation.md). Replay:`run.py --prepare`,then`--state STATE --arm ARM` for the declared eight arms;read with`report.py --raw RAW --out OUT`.

An [independent full-gap walk](interval-readback.csv) reproduces all224 interval projections and their complete-pair/completion counts. This host readback adds no KVM execution.

After result commit `cec36e261` was pushed, all 92 archived build members matched. The completed matrix build and older guest-episode full raw were removed after confirming their analysis/CSV were pushed. [Allocated-file retirements](retirement.csv) are not exclusive physical bytes freed. The latest task-continuity/matrix full raws, six frozen replay inputs and active census remain.
