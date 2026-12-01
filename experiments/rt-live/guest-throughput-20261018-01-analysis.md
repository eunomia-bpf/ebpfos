# Concurrent guests through the shared named linker

Raw: `results/rt-guest-throughput-20261018-01/`.

Offer all566 retained emitted entries from eight completed boundary-binding
cohorts through `python3 tools/rt.py batch`. This is a scoped replay of existing
verified candidates,not a new whole-image compile/verifier batch. Each actual
load still checks the running image,prototype,native entry and execution
context. Frozen controller sources exclude another workstream's pending launch
isolation change. All1,132 copied object/authority inputs retain their hashes.

| Guest execution | Candidates | Active together | Refused | Guest wall seconds | Repeat activations/hour | New links/hour |
|---|---:|---:|---:|---:|---:|---:|
| Serial native,then compiled |566|264|302|158.649|5,990.6|0|
| Concurrent native and compiled |566|264|302|128.274|7,409.2|0|

Both pairs perform264→0→264→0 through one resident named service. Each passes
3,216 file/pipe/memfd/copy checks and1,320 native-entry byte checks;6,432 and
2,640 combined. Every workload window matches its independent native Linux
boot. The checked candidate outcomes are identical. Concurrent guest intervals
overlap for33.8 seconds;the serial intervals do not overlap. One matched pair
of runs reduces this guest wall interval19.1% and raises repeat-activation
throughput23.7%. The interval includes staging,boot,execution and export;
it excludes compilation,preparation and differential readback. This is a
single comparison,not a throughput distribution or a per-call timing study.
[Serial throughput](../../archive/experiments/rt-live/guest-throughput-20261018-01-data/serial/throughput.csv),
[parallel throughput](../../archive/experiments/rt-live/guest-throughput-20261018-01-data/parallel/throughput.csv),
[guest intervals](../../archive/experiments/rt-live/guest-throughput-20261018-01-data/guests.csv),
[identical outcomes](../../archive/experiments/rt-live/guest-throughput-20261018-01-data/comparison.csv).

All264 names already occur in the frozen3,401-name source union. After each
batch the union remains**3,401 (+0)**. The17 names above RT's preceding3,384
readback are other published sources,not this change. Neither rate counts
revalidation as new coverage. These are264 simultaneous bindings in this
scope,not3,401 simultaneous activations. Individual calls,function
differentials and per-call costs remain unmeasured;no observer is installed.
[Headline](../../archive/experiments/rt-live/guest-throughput-20261018-01-data/parallel/headline.csv),
[all bindings](../../archive/experiments/rt-live/guest-throughput-20261018-01-data/parallel/live/functions.csv).

The shared batch and global/task plan frontends now use the same independent
guest pool. `--guest-jobs 2` starts native/compiled guests concurrently;
`--guest-jobs 1` retains serial operation. Both terminal exports are joined
before differential readers run. A failing arm retains its failure and the
other arm's terminal result;no checked throughput is granted to a failed pair.
Candidate verification,switch journals,rollback and workload checks remain
unchanged. Named link-all already offers every emitted entry at one request;
increasing its legacy `--batch-size` flag would not change this path or turn
independent journals into an atomic module switch.
[Command](../rt-component-runtime/README.md).

All302 refusals retain actual stage,errno and diagnostics:249 sleepable global
bodies offered in a non-sleepable native-entry domain,34 cold execution-context
refusals,7 KOperation registration,5 BTF prototype,2 cold ABI,2 result ABI,and
one each offset bounds,pointer-type mismatch and ownership. The shared diagnostic
reader now preserves the explicit scalar/void replacement-result refusal rather
than reporting its processed-instruction statistic. No refusal is bypassed.
[Every outcome](../../archive/experiments/rt-live/guest-throughput-20261018-01-data/parallel/outcomes.csv),
[classes](../../archive/experiments/rt-live/guest-throughput-20261018-01-data/parallel/refusal-classes.csv).

The249-entry leading class is an execution-domain obligation,not a queue-size
limit. Of these,23 are actual x64 syscall exports;the existing task-scoped
interface supplies their real sleepable caller domain. The other226 interior
functions cannot acquire that permission by relabeling their programs. The
next scoped step offers the23 syscall exports through that interface,keeping
all ordinary global refusals and L1 callable/context checks. This throughput
step improves framework capacity but does not finish the coverage objective.

All four KVM boots use L1-capable Linux7.1.8,4 vCPUs/2GiB per guest,image SHA256
`5aefbb4de9dc89daf4099495165c5a761a30ba36749217e7df6ed33d29a3030e`,
Ubuntu Clang/LLVM18.1.3 and existing limits. Native boots publish no functions.
No kernel,verifier,budget,KOperation,ordinary-call-path or algorithm changes.
The19 host controls pass;an initial frozen host-test run omitted its two
committed CSV fixture directories,then passes after capturing those fixtures.
No KVM failure or execution credit is inferred from that host setup failure.
[Controls](../../archive/experiments/rt-live/guest-throughput-20261018-01-data/controls.csv),
[inputs](../../archive/experiments/rt-live/guest-throughput-20261018-01-data/inputs.csv).
PoCs5/6 remain unaccepted and their timeboxes closed.

After `9c93ad1ef` pushed the evidence,retirement removes both owned build/raw
roots:7,784 files/130,457,600 summed allocated path bytes (not measured net freed
space). Active23-entry task inputs already live in a separate30MiB owned tree;
no replay archive is retained. The common reader still accepts both264-entry
cohorts after raw deletion. Its current source union is3,402/244 witnessed,
including one additional other-workstream publication after the frozen3,401 baseline.
[Retirement](../../archive/experiments/rt-live/guest-throughput-20261018-01-data/retirement.csv),
[post-deletion readback](../../archive/experiments/rt-live/guest-throughput-20261018-01-data/post-retirement.csv).
