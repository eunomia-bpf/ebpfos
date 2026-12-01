# A BPF diagnostic depended on configured probe and test-run interfaces

A BPF diagnostic depends on configured interfaces as well as the source program. An unavailable program type can make a feature probe misreport global-data support; an unavailable test-run driver separately prevents execution after loading. The failed stage must be identified before attributing the result to the source compiler or verifier. The September and October evidence below establishes these distinct dependencies.

## What happened

On 2026-10-04 [56526faa](https://github.com/eunomia-bpf/ebpfos/commit/56526faa) switched the composed cut runner to the syscall-probe libbpf archive used by U. The pinned guest had `CONFIG_NET=n`; system libbpf's socket-filter probe incorrectly reported unavailable global-data maps. With the matching archive, `copy_fs_struct` advanced from a missing `.bss` map to stock denial of `kmem_cache_alloc_noprof`. All 129 objects were tried; 25 remained enabled, so this repaired diagnostic reachability without increasing composed participation. Evidence: [matching libbpf probe record](../history/runtime-before-end-state/composed-canonical.md), `results/r-f696-cut-route-20261004/round5-static-diagnostic129/`, and the final 25-provider KVM run at `round5-static-final25/` beneath that result directory. The prior 867 compiled /167 admitted census was unchanged.

The earlier [September 8 stored-pointer control](https://github.com/eunomia-bpf/ebpfos/blob/a6af0532/results/arena-pointer-storage-20260908-v2/review.md) retained a NET-disabled first attempt that failed admission before a verifier log. Its separate NET-enabled image then ran the diagnostic; the [runner README](https://github.com/eunomia-bpf/ebpfos/blob/f46c9103/tests/arena-pointer-storage/README.md) explicitly states that the configured upstream syscall test-run depends on CONFIG_NET. This record does not itself attribute the first admission failure to a particular libbpf feature probe. It establishes the configuration dependency and the changed-image boundary; the October socket-filter false-global-data diagnosis is separately observed. A supported driver on a different image must remain an explicit diagnostic rather than becoming evidence for the unchanged canonical guest.


The September experiment's [whole original probe](https://github.com/eunomia-bpf/ebpfos/blob/a6af0532ae8d679fc8f35fdf107ce03988b5443c/tests/arena-pointer-storage/probe.c) uses direct `__NR_bpf` syscalls, not libbpf feature detection. It creates a map, loads a sleepable `BPF_PROG_TYPE_SYSCALL` program with a 65,536-byte verifier log, queries nonzero JIT size, then invokes `BPF_PROG_TEST_RUN` only for the admitted positive case. The two negative cases require both a failed load and the specific scalar-memory diagnostic; an empty-log setup failure cannot count as their intended rejection. Its [whole original runner](https://github.com/eunomia-bpf/ebpfos/blob/a6af0532ae8d679fc8f35fdf107ce03988b5443c/tests/arena-pointer-storage/run.sh) builds this native driver, runs a four-vCPU/2,048-MB KVM guest and requires the pass marker plus `probe_exit=0`. This distinguishes the September setup from the later libbpf socket-filter probe problem.

At the matching parent gitlink [b9f21ad1](https://github.com/eunomia-bpf/ebpfos-linux/commit/b9f21ad136a09594ec22f255f2c35e7c81fd9ba2), the whole [program/map type registration header](https://github.com/eunomia-bpf/ebpfos-linux/blob/b9f21ad136a09594ec22f255f2c35e7c81fd9ba2/include/linux/bpf_types.h) puts socket-filter registration under `CONFIG_NET`, while syscall-program registration and ordinary array-map registration lie outside that block. The relevant [bpf.h declarations and fallback](https://github.com/eunomia-bpf/ebpfos-linux/blob/b9f21ad136a09594ec22f255f2c35e7c81fd9ba2/include/linux/bpf.h) select the real `bpf_prog_test_run_syscall` with `CONFIG_NET && CONFIG_BPF_SYSCALL`; otherwise its inline stub returns `-ENOTSUPP`. Thus absence of networking removes this syscall execution driver, not the registration of the syscall program type itself. This is a scoped source check at the historical project pin, not a new stock load experiment or a claim that every BPF test-run path needs networking.

The [complete dispatcher](https://github.com/eunomia-bpf/ebpfos-linux/blob/b9f21ad136a09594ec22f255f2c35e7c81fd9ba2/kernel/bpf/syscall.c) dispatches test-run through the loaded program's `ops->test_run`; the syscall-program ops name that function. The [complete actual syscall test-run function](https://github.com/eunomia-bpf/ebpfos-linux/blob/b9f21ad136a09594ec22f255f2c35e7c81fd9ba2/net/bpf/test_run.c) validates its own input contract and invokes the admitted program on a pinned CPU. This validates the execution dependency, but cannot retrospectively explain a **program-load** failure before that operation. The [September review](https://github.com/eunomia-bpf/ebpfos/blob/a6af0532ae8d679fc8f35fdf107ce03988b5443c/results/arena-pointer-storage-20260908-v2/review.md) leaves v1 uncommitted; that directory is absent in this workspace. Its original errno, command and complete guest log were not recovered, so its load-failure cause remains historically open. Assigning it to libbpf or the test-run stub would exceed the evidence.

The [whole v2 serial](https://github.com/eunomia-bpf/ebpfos/blob/a6af0532ae8d679fc8f35fdf107ce03988b5443c/results/arena-pointer-storage-20260908-v2/stdout.txt) retains two scalar-dereference load rejections with errno 13 and a casted positive with 71 JIT bytes, return 42 and memory 42. Its [identity](https://github.com/eunomia-bpf/ebpfos/blob/a6af0532ae8d679fc8f35fdf107ce03988b5443c/results/arena-pointer-storage-20260908-v2/identity.txt) binds the reported probe, initramfs, image and configuration hashes; the retained config enables NET, BPF_SYSCALL, BPF_JIT_ALWAYS_ON and four CPUs. The [a6af0532 patch](https://github.com/eunomia-bpf/ebpfos/commit/a6af0532ae8d679fc8f35fdf107ce03988b5443c) adds `CONFIG_NET=y` to the parent compiler configuration. The [subsequent v3 report](https://github.com/eunomia-bpf/ebpfos/blob/60a1ff6ada6152a7c031a349c93652443745434d/results/arena-pointer-storage-20260908-v3/review.md) describes a fourth, LLVM-generated positive on the same v2 image; it is not a return to the NET-disabled configuration. The two positive cases and two negatives establish a bounded storage diagnostic, with no canonical Linux closure, lifetime or BusyBox credit. This follow-up read retained records and ran none of these controls.

The October 11 [PTE-store controller](../../experiments/proto/archive/native-abi/pte-preserve-jit/analysis.md)
stops its native guest before fork when its first `MADV_DONTNEED` reset is
unavailable. The selected image has `CONFIG_ADVISE_SYSCALLS` disabled; no
compiled body runs in attempt 08. Replacing only the controller's already-owned
mapping uses an available interface, with the same final reset sequence in
the separate native and compiled guests. Attempt 09 then measures 1,024
compiled field stores. Raw `results/proto-pte-preserve-jit-20261011-{08,09}/`
retains the configuration-dependent setup failure and successful execution;
this is not a verifier repair or reason to alter the kernel configuration.

The October 14 [Boolean retry prototype](../experiments/proto/archive/loops/frequency-retry-source-bound/analysis.md)
reuses a TC entry from its older NET-enabled fixture on the current NET-disabled
image. Raw `results/proto-frequency-retry-20261014-01/` records EINVAL for both
attempted loads with BTF output only, no instruction-verification verdict and
no compiled execution. Selecting the configured syscall entry and its size-only
test-run interface in `-02/` completes 6,540 comparisons against 3,270 separate
native originals. All three function-code sections and entry instruction
sections are byte-identical across attempts; only section/program type and
controller invocation options change. Image configuration and verifier budgets
stay unchanged. Diagnose registration/configuration before counting a load
errno as the intended source-loop rejection.

The [L8b retest](../../experiments/v-linking/l8-pcid/analysis.md) repeats
requested-versus-active capability drift outside BPF. KVM rejects forced
PCID/INVPCID with `enforce`; without it, QEMU boots after filtering those
features out. Guest flags and CR4.PCIDE remain clear. A requested `+pcid`
argument therefore supplies no tagged-switch execution credit. LA57 is also
rejected on this node. Raw requests and the actual guest flags remain under
`results/ptview-l8-pcid/capability/`.

Its Native read control separately stops before timing because
`CLOCK_PROCESS_CPUTIME_ID` returns EINVAL with `CONFIG_POSIX_TIMERS=n`.
The same image supports the monotonic wall clock and `getrusage`; those
interfaces complete the corrected read control. The clock probe and the
failed first reader boots remain in the raw output. This changes the
measurement fixture, not kernel compilation, admission or I/O behavior.

## Root cause

U's [October18 alias-writer fixture](../archive/experiments/u-imports/writer-aliases-20261018/analysis.md)
repeats the socket-filter trap: two load attempts return EINVAL before
verification on the unchanged NET-disabled image, including a freshly built
libbpf retry. The configured ordinary syscall entry admits at 193 processed
instructions and executes 2,048 matching private records. Rebuilding libbpf
alone does not repair a program type omitted by the image configuration.
Both failed raw attempts remain; no configuration or verifier budget changes.

The October 11 [complete GCD steps](../../experiments/proto/archive/loops/gcd-compiled-steps/README.md)
repeat both configured-interface failures. Raw
`results/proto-gcd-compiled-steps-20261011/attempt-1/` and `attempt-2/`
retain four socket-type loads each failing with EINVAL before source
verification on canonical NET-disabled Linux 7.1.8 #10. Debug output confirms
both global maps were created. Changing only the entry to the configured
syscall type in `attempt-3/` independently admits all three steps/groups, but
the absent userspace test-run driver prevents execution. Their comparison
errors are failed setup, not compiled GCD mismatches. `final/` keeps canonical
stock admission and a separate native source guest, then executes identical
BPF objects on the existing NET-enabled test Linux #63: 29,184 completions /
303,330 JIT entry calls with zero measured errors. Image/configuration and
the earlier failed stages remain explicit in the adjacent CSVs; this does
not establish canonical test-run availability or a product admission gain.

On October 10 the [configured MC handoff](../../experiments/p-asm-files/BATCH.md)
and [small CSV](../../experiments/p-asm-files/configured-inputs-20261010.csv)
retained both loader failures on a NET-disabled image. Rebuilding libbpf with
its tracepoint fallback still failed the trivial probe. Direct program loads
with logs revealed **in-kernel BTF is malformed**, before any instructions;
the socket-filter attempt separately lacks its configured program type.
Standard BTF generation then admitted trivial tracepoint/sleepable syscall
programs and the representative family. Four actual originals advanced to
real pointer/type/KOperation stops, with zero admissions. Raw
`results/p-configured-handoff-20261010.tar.gz` retains `kvm/0.tar.gz`,
`kvm/1.tar.gz`, both direct probes and `kvm/2.tar.gz`. An empty source verifier
log alone did not identify the cause; changing the library alone did not fix it.

The probe inferred one capability through another configured interface. A socket-filter failure on this guest did not establish that ordinary global-data maps were unsupported. Object loading stopped before the real source-call rejection. In September, a different diagnostic depended on a separately configured execution driver; the initial load-failure cause is not established by that dependency. The [raw-syscall probe](https://github.com/eunomia-bpf/ebpfos/blob/a6af0532ae8d679fc8f35fdf107ce03988b5443c/tests/arena-pointer-storage/probe.c) and [configured stub](https://github.com/eunomia-bpf/ebpfos-linux/blob/b9f21ad136a09594ec22f255f2c35e7c81fd9ba2/include/linux/bpf.h) show why load and test-run must be attributed separately.

## Options and trade-offs

Enabling networking supplies the September syscall execution driver and the later socket-filter probe interface, but changes the measured kernel configuration and requires another image. The [historical September design](https://github.com/eunomia-bpf/ebpfos/blob/a6af0532ae8d679fc8f35fdf107ce03988b5443c/docs/design.md) still allowed native adapters; this native diagnostic driver is not an implementation of today’s compiled runtime. A supported stock execution interface can provide another diagnostic, but must exercise the intended operation and retain its exact configuration. Replacing unavailable test-run with a private interpreter/JIT would violate [CONTRIBUTING.md](../../CONTRIBUTING.md). A supported syscall probe can test the intended feature on the same configured guest, at the cost of maintaining the actual loader build. Forcing a positive probe result would conceal genuinely missing support. Retrying with the correct probe preserves Linux behavior and exposes stock rejection; it supplies neither permission for the denied call nor a performance result. Today's compiled source closure must resolve compiled callees, rather than reinstate the historical native import.

## Decision and rule location

The historical runner used the matching syscall-probe library and retained the subsequent denial. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns real tool identities and raw failures; [Design measurement](../../docs/design.md) separates load preparation from stock admission and execution. The observed October false capability diagnosis is **fixed** in that scope; the September driver configuration was supplied for the separate image, while the original pre-log load failure remains **open historically**. Complete source-call admission remains **open**, an inference from the current design rather than this loader repair.

## Notice it early

Record the program type and configuration needed by a failed feature probe. Distinguish map creation, program-type registration, load-time verifier analysis and execution through test-run. Inspect the selected driver and any disabled-config stub; its return does not explain a failure at an earlier operation. Test the intended feature through an available stock interface before attributing the probe's failure to the source program.

The October 15 [timestamp runtime step/CSVs](../archive/experiments/rt-component-runtime/native-entry/timestamp-analysis.md) separates two more configured interfaces on the retained L1 image. Native run02 returns EINVAL for `CLOCK_MONOTONIC_COARSE`: `CONFIG_POSIX_TIMERS=n` leaves the minimal clock implementation. Native run04 returns ENOSYS through libc `adjtimex`; disassembly shows that wrapper invokes `clock_adjtime` syscall 305, whereas raw `adjtimex` syscall 159 remains implemented. The corrected controller retains both refusal cases, checks supported monotonic reads and calls raw adjtimex for its guest-only offset. It does not change kernel configuration, source code or verifier checks. Run05's native observer sees eight positive-carry inputs as well as signed borrow; this is the actual source operation, not a substitute clock implementation. Raw `results/rt-busybox-timestamp-20261015-{02,04,05}/` preserves the errors and corrected calls.

The October16 [wide-division prototype/attempts](../experiments/proto/archive/performance/sched-wide-digit-division/analysis.md) first requests a socket-filter program on RT's CONFIG_NET=n image. Its load returns EINVAL without verifier arithmetic work. The existing syscall program type admits the same arithmetic; its test-run accepts neither packet data nor repeat/duration arguments. The corrected fixture compares full outputs in65,536 cases. Program-type registration, verification, byte export and execution remain separate stages; no configuration or check is weakened. Raw: results/proto-sched-wide-digit-division-20261016-01/.

## libbpf adds syscall sleepability during preparation, 2026-10-16

The [verified function-view manager run/CSVs](../archive/experiments/pp-process-versions/manager-analysis.md)
first tries to submit a non-sleepable syscall program using
`bpf_program__set_flags(program, 0)`. libbpf's built-in `syscall` section
handler adds `BPF_F_SLEEPABLE` later, in program-load preparation. The
program therefore correctly admits; the negative test fails its own
expectation. Raw `results/pp-verified-views-20261016-02/` retains that actual
successful verifier log and failed test. A custom prepare-load callback clears
the flag on the real load options; the final `-04/` guest refuses the intended
non-sleepable program with EINVAL. The unrelated raw-tracepoint context also
refuses. Kernel registration, verifier rules and budgets are unchanged.
A public setter's intermediate value does not establish the flags submitted
by a later loader callback; inspect that preparation path when a control
unexpectedly admits.

## Process coordination also depends on networking configuration, 2026-10-16

The [PP/RT integration](../archive/experiments/pp-process-versions/rt-analysis.md)
reaches native callback measurement but stops at `socketpair` on RT's retained
`CONFIG_NET=n` image: process controller rc17, outer controller rc14. Raw
`results/pp-rt-combined-20261016-02/` is a failed setup, not a policy mismatch.
Two pipes replace the phase channel and fork inheritance transports the same
shared object files; no kernel configuration changes. Separate native and
compiled `-03/`, `-04/` and `-05/` guests pass all 630 checks. The older NET-enabled
module carrier separately reruns its existing socket/SCM_RIGHTS path, including
unload/reload and last-owner controls. Transport changes must keep the actual
shared pages and owner lifetimes under test; successful pipe coordination
does not establish SCM_RIGHTS support on the NET-disabled image.

The [PP on-request resolver](../archive/experiments/pp-process-versions/resolve-analysis.md)
repeats this trap in `results/pp-resolve-20261016-01/`: the native setup reaches
socketpair and returns ENOSYS/38 at resolve_control.cpp:78 before resolver
requests or worker launch; outer controller.rc is1 and the compiled arm is
unexecuted. The corrected `-02/` uses connected pipes and stock pidfd_getfd
on the identical NET-disabled image. A courier execs before dropping to
UID1000, retains only the view and coordination pipes, and holds the offered
FD until acknowledgement. This permits copying the result under normal ptrace
permissions while direct copying from the privileged resolver remains denied.
All eight requests, two actual verifier refusals and two no-change callback
refusals per guest retain correct old/new decisions; graph lifetimes also pass.
No configuration, syscall or verifier change is hidden behind the transport
repair. The raw failed socket source and the final pipe/pidfd sources remain.

The [2026-10-17 reader family/CSVs](../experiments/p-asm-files/native-readonly-bodies-20261017/analysis.md) first attempts XDP on the unchanged NET-disabled scheduler image:load−22 before program verification,0 executed cases. The existing syscall test-run instead accepts fixed-offset context access and copies `ctx_in` back;the final run executes4,096 complete native-C/eBPF comparisons on that same image. No configuration change or XDP repair is claimed.

RT's October17 [shared-mm follow-up](../../experiments/rt-live/shared-mm/analysis.md) repeats the clock-domain trap: raw `clock_gettime(CLOCK_MONOTONIC_RAW)` on the retained minimal-time image returns `EINVAL`(22), leaving a sentinel timespec unchanged, while raw `CLOCK_MONOTONIC` and libc/vDSO reads of both clocks succeed. Three diagnostic workload boots ignored the return and emitted all-zero durations; those timing rows are excluded. Three corrected boots resolve/check the immutable vDSO before shared-mm cloning, and the extractor refuses zero elapsed samples. A separate native KVM probe preserves all four actual return/output pairs; it does not justify calling the entire syscall absent or changing kernel configuration. Socket setup in the same workload separately returns `ENOSYS` on the NET-disabled image; real `pidfd_getfd` reference transfer replaces that transport. Probe each actual interface/clock and check its result before interpreting output bytes as time.

RT's [live task derivation](../../experiments/rt-live/task-derive-analysis.md)
repeats the transport trap on 2026-10-17: the first native controller exits7
at socketpair before any target execution on the unchanged NET-disabled image.
Its binary/source and raw remain in replay archives; it is not a verifier or
compiled differential failure. The corrected test uses CLONE_FILES plus two
pipes, keeping distinct process groups/address spaces while sharing the real
file table and memfd backing. The parent exclusively owns producer/probe
descriptors: closing copied handles in a CLONE_FILES child would close the
parent's actual descriptors too. Each child instead owns a separate manager,
and the parent closes source handles after both selections. The final native/
compiled guests pass114 functional rows/eight BusyBox blocks/125 graph checks;
one derived eleven-export view reuses resident graphs. This is shared-file-table
ownership, not evidence of SCM_RIGHTS or arbitrary queued callback transfer.
No kernel configuration, verifier budget or target call-path instruction changes. The [October22 shared-table batch](../experiments/rt-live/shared-table-batch-process-20261022/analysis.md) ([CSV](../experiments/rt-live/shared-table-batch-process-20261022/results.csv)) prepares four distinct duplicated view handles before cloning two process groups with a shared table. Each worker consumes and retires only its own handoff; the parent closes its original handles after both selections. Both tasks observe 2,304 descriptor replacements and 768 closes/reuses across native/compiled guests while keeping different selected task versions; all six tracked task IDs disappear after exit. Shared table membership does not transfer ownership of the same numeric handoff to both clients. The [fork/exec continuation](../experiments/rt-live/shared-table-child-exec-batch-20261022/analysis.md) ([CSV](../experiments/rt-live/shared-table-child-exec-batch-20261022/results.csv)) keeps these shared-table parents live while their children use separate copied tables: private slot replacement leaves the parent slot and file offset unchanged. All 384 compiled children refuse copied-owner reuse before exec; exec leaves only four application descriptors above standard I/O, and inherited task versions remain engaged. Eight framework comparisons and 384 native-equal child receipts pass; all six tracked task IDs are reclaimed after normal exit. This distinguishes a forked child closing its copied handles from a CLONE_FILES peer closing the shared originals.

RT's [queued task-view attempt](../../experiments/rt-live/policy-conflict/queue-attempt-analysis.md) repeats the recorded socketpair setup trap:the native workload returns34 before forking/selecting,and a separate same-image KVM probe records−1/ENOSYS38. The attempt closes unaccepted at2026-10-17T23:49:53.912238+00:00;no compiled guest or queued graph survival is claimed. Its unaccepted source/binary and base CONFIG_NET=n configuration remain in replay. Existing pipe/pidfd or shared-file-table successes do not fill this missing SCM_RIGHTS result. No configuration change or new runtime transport is landed.


## A timer-dependent signal fixture on a timer-disabled image, October18

The [RT sleepable-entry arrival step](../../experiments/rt-live/file-sleepable-analysis.md)
first calls setitimer without stopping after its failed precondition,then waits
in sigsuspend. The retained execution image has CONFIG_POSIX_TIMERS=n:two guests
time out and a progress diagnostic is stopped,with zero completed-run credit.
Two corrected KVM precondition controls actually return ENOSYS. The workload
uses supervisor-observed blocked syscalls and a signal blocked before readiness,
so no timer feature or signal-before-sleep assumption is required. Three final
native/observed/probe-free boots pass;five existing sleepable-source refusals
bind through the already supported syscall context. This is a fixture repair,
not a verifier or kernel configuration change. Retain the failed controller,
commands and serial output separately from the successful evidence.

The October18 [record-register family/CSVs](../experiments/p-asm-files/record-registers-20261018/analysis.md) submits an ordinary socket-filter program to an image configured without CONFIG_NET. Both native/compiled windows stop with EINVAL and empty verifier logs before linking;this is an unavailable program type,not a stack-bounds rejection. The corrected workload uses the image's existing syscall program type and base random-scalar helper prototype,without running or attaching the submitted programs. `results/p-record-registers-20261018/after/runtime/` retains the failed pair;the final named run is recorded separately.

WK’s [October18 ordinary perf/BTF client](../history/wk-runs/wk-entry-witness-20261018T2102Z/analysis.md) repeats the configured-type trap: the initial native/compiled pair returns EINVAL withan empty verifier log for SOCKET_FILTER onthe unchanged NET-disabled image. The supported sleepable SYSCALL type repairs client reachability onthe same image andlimits;two fresh KVM guests pass5 workload comparisons andrecord512 compiled perf-validation entries. The failed pair/configuration remain raw;this isnot a compiler/verifier admission gain.

The [October26 scheduler object session/CSVs](../archive/experiments/rt-linking/scheduler-20261026/analysis.md) repeats this at the unused native-manager byte reader. Its object contains helper 113, but libbpf's unavailable probe-read feature rewrites that call to legacy helper 4, which the syscall verifier refuses. No replacement executes in that attempt. Object sessions compile out the unused diagnostic reader; the native entry diagnostic keeps its default reader. Journal preparation, prototype checks, switching and stack-audited retirement are unchanged, and the kernel configuration stays fixed. Retain the raw verifier log rather than attributing the failure to the scheduler method.
