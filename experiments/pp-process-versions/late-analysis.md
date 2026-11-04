# Publish a new process policy while old policies run, 2026-10-16

The supervisor now loads and publishes the aligned memory-policy version
after two BusyBox-launched process groups are already running. They start
with only deny-all and allow-all views. While the same live RT manager admits
and publishes the new graph, background callers in both groups keep using
their old VMA operations. Each group then imports the new view through stock
`pidfd_open`/`pidfd_getfd` and selects it independently at later updates.
No new kernel service, transport configuration or image build is needed.

Separate native/compiled four-CPU, 2-GB KVM guests pass:

| Observation | Native | Compiled |
|---|---:|---:|
| Initially available / later published versions | 2 / 1 | 2 / 1 |
| Minimum whole old-policy calls during load/publication | 19,456 | 799,744 |
| Successful late imports / refused imports | 2 / 4 | 2 / 4 |
| Updates / same-view no-ops | 9 / 3 | 9 / 3 |
| Existing VMA bindings replaced | 79 | 79 |
| Real split-policy checks / earlier policy checks | 28 / 1,130 | 28 / 1,130 |
| Shared alias bytes checked across six phases | 25,165,824 | 25,165,824 |
| Errors in final paired run | 0 | 0 |

Each background ioctl performs 1,024 validated calls using the existing VMA
operations pointer, then increments a shared userspace counter. The supervisor
snapshots counters immediately before loading the new program and after
publishing its view. Compiled counters advance 390/393 batches. Discarding
the first batch from each difference gives the lower bound above: that first
batch could have begun before the initial snapshot. The interval includes
libbpf loading, verification, JIT capture and manager publication; these
counts are progress evidence, not isolated verifier throughput or latency.
Only userspace test coordination updates counters; policy code is unchanged.

The two groups duplicate a newly created supervisor descriptor rather than
inherit a prepublished third table. The supervisor closes both its view and
source-program handles after both imports. The new graph remains alive with
the imported table handles alone, before either process installs it in a VMA.
Imports from missing and now-closed source descriptors return `EBADF`; all
four subsequent old-policy batches still match. The closed-source test keeps
the source in a high descriptor slot and pauses supervisor descriptor
allocation until both refusals complete, avoiding accidental descriptor reuse.
These are privileged guest processes: ordinary Linux ptrace permission rules
authorize `pidfd_getfd`. No unprivileged import is established.

Both groups then follow different six-phase version sequences. The aligned
policy accepts only 64-KiB split boundaries, and requests span 64 KiB with
fresh endpoints. Shared-file contents, existing COW/fork controls, live RT
entry readbacks, switching and restoration pass. The manager again publishes
eleven views and refuses ten requests; roots verify at 176/21 processed
instructions. The three policy graphs verify at 6/8/11 instructions with two
functions each, once per version. The unused deny graph retires while allow
and aligned mappings remain callable; all view graph registry entries are
gone after final unmap. RT's separate entry graphs retain their older lifetime.

The new policy's callback-plus-loop medians are **2.432 ns aligned / 2.139 ns
unaligned compiled**, versus **1.826 / 1.826 ns native**, over 640 windows of
1,024 calls per argument class. Lookup and locking precede the timer; the
background callers run only between phase-zero measurements and late import.
These are window means from one resident copy per version, not individual-call
tails, whole-syscall costs or a causal improvement over earlier copies. The
exact saved image is reused, including the previously compared, unchanged
71-byte Linux caller prefix. All import, publication and selection work stays
cold; no per-call version-selection instructions are added.

The first native attempt, `results/pp-late-20261016-01/`, reaches both worker
exits but fails its final backing-file check: the harness still expects the
phase-five marker after adding a sixth phase. Controller statuses are
35/20; no compiled arm runs. Deriving the marker from the phase count repairs
that harness error. Final paired evidence is `results/pp-late-20261016-02/`;
all logs, actual sources/binaries and the failed attempt remain compressed.

Image: `results/pp-aligned-image-20261016-01/bzImage.gz`, retained Linux 7.1.8
#6, Clang/LLD18.1.3, CONFIG_NET=n, older pair-entry API and historical
2,048-subprogram cap. There is no whole-image batch, kernel/verifier/budget
change or pristine upstream-budget claim. Native attachment/rebinding remains
a diagnostic carrier; publication and policy bodies are verified eBPF, while
page-cache/COW code remains native Linux. General direct-call routing,
VMA-field-reading policies and full current RT workload integration remain open.

[Progress](../../archive/experiments/pp-process-versions/late-data/late-progress.csv), [imports](../../archive/experiments/pp-process-versions/late-data/late-imports.csv),
[refusals](../../archive/experiments/pp-process-versions/late-data/late-refusals.csv), [outcomes](../../archive/experiments/pp-process-versions/late-data/late-outcomes.csv),
[attempts](../../archive/experiments/pp-process-versions/late-data/late-attempts.csv), [policy costs](../../archive/experiments/pp-process-versions/late-data/aligned-costs.csv),
[phase results](../../archive/experiments/pp-process-versions/late-data/aligned-phases.csv) and [RT journal](../../archive/experiments/pp-process-versions/late-data/rt-integration.csv)
reproduce with `late_report.py --run results/pp-late-20261016-02 --failed-run
results/pp-late-20261016-01 --out <directory>`. `rt_run.py --late-views` builds
only focused C/C++ workers/controllers and the small manager/policy objects.
All seventeen earlier aligned-policy CSVs still reproduce with the extended
reporter.

After evidence commit `d80505171` reached origin/main, both owned attempt
build trees were removed with no live cwd/file/mapping references. The
[retirement extract](../../archive/experiments/pp-process-versions/late-data/build-retirement.csv) records 78,200,832
allocated bytes removed. Exact compressed sources/binaries and both raw
attempts remain, together with the reused image; no `.build/pp-*` tree
remains. Raw receipt: `results/pp-late-20261016-02/build-retirement.json.gz`.
