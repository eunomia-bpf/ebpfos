# Body cost from RT's complete scheduler object

Question: do the scalar scheduler bodies still have direct-call cost when
called from RT's **complete checked object**, rather than separately compiled
scalar adapters?

Setup: borrow RT's unchanged135-original ELF and complete842-row write table.
Load the entire object normally, then bind63 pure scalar functions from that
same resident graph. Call the actual native symbols separately on the same
inputs in KVM. Both arms use the same diagnostic image, CPU0 and ordered TSC
reads. Target resolution, program references and patching happen outside calls.

Result: three complete-object admissions independently check all135 originals,
with15,517 processed instructions under the unchanged1,000,000 limit.
All284,256 timing windows /3,190,320 timed calls match. Median32-call window
means, ns per call (median across three resident copies):

| Body / input | Native | Compiled |
|---|---:|---:|
|59 constant/empty bodies, median across cases |3.13|3.13|
|`__accumulate_pelt_segments`, delta63 |4.38|7.81|
|`calc_load_n`,31-bit exponent |52.19|50.31|
|`to_ratio`, nonzero divide |8.44|8.44|
|`sugov_effective_cpu_perf`, last input |3.44|4.06|

What it teaches: the complete loaded graph adds no measurable general call
penalty to these bodies. The59 trivial-body differences range−0.31 to+0.31 ns
in these averaged windows. PELT's large generated branch tree is the largest
measured excess here; its JIT body is1,251 bytes versus99 native bytes.
Single-call timing is much coarser and does not establish sub-nanosecond tails.

**Real Linux entries switched:0.** The63 bindings are diagnostic call sites;
42 bodies are no-op tracepoint stubs. These guests do not execute a compiled
BusyBox workload. RT owns real-entry publication, the common quiescent point
and rollback journal.72 originals remain untimed; a whole-set runtime ranking
is still unavailable.

[Short analysis](analysis.md), [RT/U/V/P handoff](handoff.md),
[per-input costs](comparison.csv), [per-copy median/tail samples](latency.csv),
[whole-set coverage](coverage.csv), [admissions](admissions.csv).
Raw:`results/proto-sched-linked-body-cost-20261015-01/`.

```sh
python3 experiments/proto/archive/performance/sched-linked-body-cost/run.py --out results/NEW --stage build
python3 experiments/proto/archive/performance/sched-linked-body-cost/image.py --out results/NEW
python3 experiments/proto/archive/performance/sched-linked-body-cost/run.py --out results/NEW --stage native
python3 experiments/proto/archive/performance/sched-linked-body-cost/run.py --out results/NEW --stage compiled
```

The scripts borrow RT's prepared files; restore their exact retained inputs
first if its build has retired. Report the actual attempt labels with
`report.py --native LABEL --compiled LABEL`. No whole-image batch, product
compiler, kernel verifier, JIT or limit changes.
