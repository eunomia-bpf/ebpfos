# Admission, refusal and code restoration on the catalog image

All 282 already admitted graphs load twice in each of four compiled KVM boots:
**2,256 healthy full-graph admissions**. All 256 fixed jobs pass,
and every fixed-job output matches separate native Linux. CPU
hotplug, worker/pipe data and accounting normalization/monotonicity checks pass.
All 2,256 selected-target/native-prefix observations match.
[Outcomes](catalog-cohort-completions.csv), [checks](catalog-cohort-checks.csv),
[healthy admissions](catalog-cohort-admissions.csv). These finite checks do not
establish individual argument/result or whole-kernel state equivalence.

Each compiled boot rejects a scalar-address BPF probe at instruction 1 with
EACCES and `invalid mem access 'scalar'` (two processed instructions). That
probe is not a faulty Linux replacement. [Actual refusal diagnostics](catalog-cohort-probe-refusals.csv). Four invalid binding requests leave
the descriptor inactive; four stale requests return ESTALE and preserve
version 2. Deliberately signaling a sleeping workload exercises recovery:
all 282 native entry prefixes restore and a subsequent BusyBox block passes.
It is not a faulty replacement executing in the kernel. The earlier
[actual faulty-memory-body refusals while healthy work continues](stream-analysis.md)
retain their original image and stronger, separate scope.

No verifier semantics, instruction contract, authority or budget is relaxed.
The inherited subprogram-cap deviation remains explicit. Restored code does
not undo prior effects: the earlier memory-fragmentation/ENOMEM counterexample
still limits general state recovery. Full frame drain/reclamation, state undo
and layout migration remain open.

Raw: `results/ev-eval-20261016-34/`, eight real KVM boots.
[Image/method](../overhead/catalog-cohort-analysis.md).
