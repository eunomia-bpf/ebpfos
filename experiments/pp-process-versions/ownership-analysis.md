# Views remain live through the last mapping

The process-table implementation now has direct KVM evidence for unpublished
cleanup and code lifetime after every source handle closes. The same run
repeats all five process evolution phases against separate native Linux:
360 new-mapping and10 old-mapping checks pass in20 workers/20 fork children.
All eight process-view refusals remain. Native and compiled module removal
both succeed.

Raw: `results/pp-process-ownership-20261016-01/`.
[Lifetime/error results](../../archive/experiments/pp-process-versions/ownership-data/ownership.csv),
[process phases](../../archive/experiments/pp-process-versions/ownership-data/phases.csv), [outcomes](../../archive/experiments/pp-process-versions/ownership-data/outcomes.csv)
and [costs](../../archive/experiments/pp-process-versions/ownership-data/costs.csv). The default per-device interface also
passes its136-check compiled KVM regression against the unchanged original
source objects: raw `results/pp-process-tables-legacy-20261016-01/`,
[extract](../../archive/experiments/pp-process-versions/ownership-data/legacy.csv). Both are focused runs, not image batches.

A two-member table acquires its first verified program, then refuses the
second native type with EINVAL. Nothing publishes. Closing the source object
makes that program ID disappear from the stock BPF registry. A separate
readable but non-writable response buffer forces EFAULT after a single-member
table has been created; closing that temporary descriptor also releases every
program reference. Neither error leaves a live program behind.

For each actual policy, a freshly loaded program and table create one mapping.
The parent and child then close every source program and table descriptor,
including the selected process descriptor. The stock program lookup still
finds the code while the mapping alone pins its table. The child executes
Linux's actual split-policy callback and checks all12,288 bytes, then unmaps.
After the child exits, the program ID disappears. Both versions pass. Registry
polling only observes final lifetime; no registry check, counter or reference
operation is added to the policy call. These bounded tests establish the
observed ownership cases, not a general reclamation proof for asynchronous
callbacks or other object owners.

The new generic table API from kernel9bb7bc653 is unchanged. The diagnostic
adds a batch request to exercise its existing complete-before-publish path,
and accepts tables with additional slots when its own first slot has the
correct native prototype. The source objects, verifier limits and kernel
image remain the preceding process-table inputs. No new verifier behavior,
source transformation, JIT or code cache is involved.

Callback timing uses the same1,024 windows of1,024 calls per version, with
process-table lookup outside the loop. See the CSV for this run's medians,
p99 windows and maxima; variation from the previous run is not assigned to
these cold ownership controls. TSC remains2,200,000kHz; these are per-call
batch averages with one resident copy, not single-call latency tails.
Mapping creation, descriptor selection and complete application cost remain
unmeasured. Ordinary callbacks still have zero added version-selection
instructions.

Reproduce with `run.py --process-views --ownership --reuse-objects
PRIOR_SOURCE_RAW --work SMALL_BUILD --out NEW_RAW`; the raw output includes
all actual binaries, source/header snapshots, verifier logs and lifetime
records. The [process-table analysis](process-analysis.md) describes the
inherited descriptor representation and its private-mapping scope.

After the analysis and extracts are pushed in7a05007b1, retire the completed
owned build tree: 187600896 allocated bytes
([receipt](../../archive/experiments/pp-process-versions/ownership-data/retirement.csv)). No live command or open file uses
it; all compressed raw outputs and borrowed RT inputs remain. Zero PP build
trees remain.
