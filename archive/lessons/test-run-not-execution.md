# A -524 test-run return was not execution

An admitted BPF object may lack a usable execution method on the configured guest. Load success followed by an unsupported test-run is not a function execution result.

The [October20 file-assembly memory rerun](../../experiments/p-asm-files/memory-20261020/analysis.md)
repeats this distinction: canonical stock admits all three lifted memory bodies
at 369,038 processed instructions, then test-run returns `-524`. The unchanged
object executes on the existing L1 test-run image; 1,024 separate-native pairs
and the independent full-buffer model match. Stock admission and different-image
execution remain separate evidence; no kernel change or whole-image gain follows.

The [October19 address-word entry application](../../experiments/v-verifier/ENTRY-ADDRESS-OFFSETS-20261019/analysis.md)
adds 3 checked links but records 0 new-target calls. Address-based disassembly,
including aliases,finds 0 direct calls/jumps to the retained RCU/Intel entries
and 3 to page validation;indirect calls are outside that count. Source-level
references therefore do not establish an exercised out-of-line native entry.
The existing VT control separately records 130 compiled calls and 384 matching
state checks. [Per-function counts](../../experiments/v-verifier/ENTRY-ADDRESS-OFFSETS-20261019/functions.csv)
keep that representative ABI differential separate from the three unexecuted
bodies. Raw:`results/v-entry-offsets-20261019/`.

## What happened

The 2026-10-05 [explicit-relocation archive](../history/2026-10-10-p-planner-kop-opcodes-rounds.md), raw `results/q-kop-explicit-reloc-20261005/`, records canonical/development comparison: syscall test-run returned `-524` with CONFIG_NET=n after admission. The [inline archive](../history/2026-10-10-p-inline-asm-rounds.md) and [U history](../history/2026-10-10-u-imports-rounds.md) retain later canonical load successes and alternate matching-L1 execution attempts without reclassifying the unsupported result.

The [earlier I record, Step 2](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) dates the same boundary to 2026-10-03: the canonical Clang image admitted its fixture but returned -524 on invocation. A separate existing GCC-built full-config image executed five nested diagnostic cases; its successful execution was explicitly a different-image fixture result and supplied no canonical composed gain. Raw: `results/i-indirect-20261003/fixture-kvm-status-live/guest.log` and `fixture-nested-kvm/guest.log`.

The 2026-10-10 current-task control reproduced that exact failure after four
instructions were admitted. Source inspection found the syscall test-run
implementation in `net/bpf/test_run.c` and its CONFIG_NET=n `-ENOTSUPP` stub
in `include/linux/bpf.h`. Kernel `ac2b96f21` moves the unchanged routine into
`kernel/bpf/syscall.c`, with no verifier change. On the identical NET-disabled
configuration, four-vCPU KVM then executes all five priority cases, matching
the separately run native IR oracle. Raw before/after verdicts and JIT bytes:
`results/u-current-task-control-20261010.tar.gz`; retained
`results/u-current-task-control-20261010/core-test-run/summary.json`.

On 2026-09-19 [79ffd64e](https://github.com/eunomia-bpf/ebpfos/commit/79ffd64e) reported a CONFIG_NET-disabled compiler guest admitting every fixture and executing none, with CALL_ORACLE_LOAD_ONLY and a failing execution claim. [6b5d1fcd](https://github.com/eunomia-bpf/ebpfos/commit/6b5d1fcd) separately measured EPERM for component-marked test-run and required the real executor ABI. Its non-component twin returned 42 and distinguished no-op/wrong callees, but the commit explicitly kept that execution separate from the marked-provider load verdict. This earlier separation anticipates the October -524 case; different configured drivers are diagnostics, not interchangeable execution evidence.

The 2026-10-10 P register-alternative control again admitted on canonical Linux, then returned `-524` before its first case. The same source control executed 1,024 pairs with zero differences using the existing test-run-enabled L1 image and a separate native guest. Canonical invocation remains unexecuted; the original `clear_page` load has a separate missing-global failure. Both attempts: `results/p-call-registers-20261010.tar.gz`; [key CSV](../../experiments/p-asm-files/call-registers-20261010.csv).

September 29 [1aa7fd418](https://github.com/eunomia-bpf/ebpfos/commit/1aa7fd41873d03118b32b8c8629ef1ecd581a790) added an opt-in scalar test-run to the compiler: argument zero in context at byte 40, two supplied inputs and comparison against the API's 32-bit retval. The patch limits expected values to UINT32_MAX; it adds the driver, not a matching retained executed result. Separately, [756df51c](https://github.com/eunomia-bpf/ebpfos/commit/756df51cfddba893a3f28971d43e50a283e3dc6d) extracts and force-inlines the retained nsecs_to_jiffies64 body into a provider and invokes it through the then-modified component root-call API. The whole [513386e6 stdout](https://github.com/eunomia-bpf/ebpfos/blob/513386e6ed3576fa4cb2456ecba4b5d0711d2254/results/component-canonical-nsecs-call-kunit-kvm-20260929/stdout.log) records four CPUs, dirty Linux 7.1.8-g7c7ed6284272, a NET-enabled guest, a PASS token reporting provider/caller pairs 9/16 and 18/25 for inputs 8,000,000 and 40,000,000, state 10, invalid-target ENOENT, and guest/debug exit 0. Its whole stderr contains the cpio block count. This is a retained executed diagnostic on a different modified kernel, not a new run, stock closure admission or BusyBox success; the [whole README](https://github.com/eunomia-bpf/ebpfos/blob/513386e6/tests/component-call-execution/README.md) states that limit.
The 2026-10-10 combined CR3 oracle transport likewise loaded on canonical
Linux but returned `-524` before any comparison case. Separate native/BPF
guests on retained L1 `070ca0e24` execute 1,024 matching pairs. The original
kernel function has a separate canonical stock admission, with no canonical
execution claim. Evidence: `results/p-combined-cr3-20261010.tar.gz`,
`differential-final/native-execution.log`, `differential-matching/` and
`scoped/verdict.json`; [CSV](../../experiments/p-asm-files/combined-cr3-20261010.csv).

The short-lived September 25 [generated-state runner](https://github.com/eunomia-bpf/ebpfos/blob/a33e42c6b7ef6ee12c9dd89b0c9a058b9ac98117/tests/source-state-component/runner-kvm.c) uses a syscall program with `ctx_in` pointing at its 304-byte frame and no `ctx_out`, then checks modified output bytes. That is consistent with the pinned kernel's complete `bpf_prog_test_run_syscall` implementation: it duplicates the input, executes, returns u32 `retval` and copies the modified context back through `ctx_in`; it explicitly rejects `ctx_out`. The historical pin is [a15b1437](https://github.com/eunomia-bpf/ebpfos-linux/commit/a15b1437c8165a78111130bb81fc8d2a9bb64e29), and the API source is [net/bpf/test_run.c](https://github.com/eunomia-bpf/ebpfos-linux/blob/a15b1437c8165a78111130bb81fc8d2a9bb64e29/net/bpf/test_run.c). Absence of `ctx_out` is therefore not evidence of a missing result-copy operation for this program type. Neither the [addition](https://github.com/eunomia-bpf/ebpfos/commit/a33e42c6b7ef6ee12c9dd89b0c9a058b9ac98117) nor [withdrawal](https://github.com/eunomia-bpf/ebpfos/commit/02d81ac0cdeecb6c81af2bd818b9f393b9af0651) names an executed demonstration. Reading the API resolves a source-review hypothesis, not the missing KVM witness.

The whole [September 29 runner](https://github.com/eunomia-bpf/ebpfos/blob/513386e6ed3576fa4cb2456ecba4b5d0711d2254/tests/component-call-execution/runner.c) clarifies what the canonical-conversion token observes. It directly checks eight-byte caller outputs 16 and 25, frame output sizes, unchanged input fields, persistent provider state, invocation counts and the invalid target's -ENOENT/no-entry behavior. A third valid call follows the two distinct input checks; final state 10 and three invocation entries therefore do not describe only two calls. The final `provider=9`/`provider=18` fields are fixed text, rather than separately captured intermediate return values. Inference: those values follow from checked caller outputs minus the toy caller's seven if that compiled caller preserves its stated operation; the console alone supplies no independent intermediate observation. This limits interpretation without withdrawing the retained guest's actual caller/state assertions. [Whole caller emitter](https://github.com/eunomia-bpf/ebpfos/blob/513386e6ed3576fa4cb2456ecba4b5d0711d2254/tests/component-call-execution/emit-nontail-caller.py), [whole stdout](https://github.com/eunomia-bpf/ebpfos/blob/513386e6ed3576fa4cb2456ecba4b5d0711d2254/results/component-canonical-nsecs-call-kunit-kvm-20260929/stdout.log).

## Root cause

The configured test-run facility differed from the admission path. Inference: one success flag could conceal that the body never ran.

The 2026-10-11 FS-base fixture admitted 294 verifier instructions, then returned `-EINVAL` before execution because its raw syscall wrapper set `test.repeat=1`. The syscall-program test-run implementation explicitly rejects nonzero repeat; ordinary libbpf supplied zero. Preserving the caller's zero repeat admits and executes all 1,024 cases. This was a fixture syscall-argument error, not an instruction rejection. Evidence: `results/p-fsbase-20261011.tar.gz`, `family-repeat-rejected/bpf-execution.log`, and the later family outputs; [analysis/CSV](../../experiments/p-asm-files/BATCH.md).

## Options and trade-offs

Counting load as execution is easy but false. Enabling a different guest configuration provides a useful execution diagnostic, with build effort and an explicitly different comparison baseline. A supported driver on the intended image best preserves context and fidelity. Stock limits stay unchanged; no performance can be measured from a failed execution request.

An opt-in test-run can cheaply expose wrong scalar results after load, but a 32-bit return comparison cannot establish the full 64-bit Linux result domain. A component frame can carry a 64-bit output and caller continuation at additional wrapper/runtime effort; the recorded two-input conversion covers those specific values, not every input or lifetime effect. A different NET-enabled image permits the diagnostic while retaining an explicitly different checker/driver subject. These choices provide bounded execution evidence without changing today's stock target or demonstrating performance. [Driver patch](https://github.com/eunomia-bpf/ebpfos/commit/1aa7fd41873d03118b32b8c8629ef1ecd581a790), [conversion test](https://github.com/eunomia-bpf/ebpfos/commit/756df51cfddba893a3f28971d43e50a283e3dc6d), [Design Measurement](../../docs/design.md).
## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) requires real KVM output; [design Measurement](../../docs/design.md) separates admission and differential execution.

## Notice it early

Trace a printed field to its actual checked or captured value before calling it an independent measurement. A fixed expected-value token can faithfully summarize assertions, but does not add an intermediate observation; distinguish distinct input count from total successful calls and persistent-state transitions. Inspect the actual emitted caller alongside the provider before attributing an aggregate result to an unchanged Linux call path. This audit only read the retained evidence. [Canonical-conversion runner and token](https://github.com/eunomia-bpf/ebpfos/blob/513386e6ed3576fa4cb2456ecba4b5d0711d2254/tests/component-call-execution/runner.c).

Inspect the operation for the actual program type before assuming that identically named test attributes have the same input/output rules. For this historical syscall implementation, adding `ctx_out` would introduce EINVAL; context-size and guest-configuration requirements still apply, and successful copy-back supplies no permission to invoke a component through a prohibited route. Frame fields, scalar retval and persistent map state are separate observations. [Pinned API](https://github.com/eunomia-bpf/ebpfos-linux/blob/a15b1437c8165a78111130bb81fc8d2a9bb64e29/net/bpf/test_run.c), [September runner](https://github.com/eunomia-bpf/ebpfos/blob/a33e42c6b7ef6ee12c9dd89b0c9a058b9ac98117/tests/source-state-component/runner-kvm.c), [width lesson](test-run-return-width.md).

Require completed body observations, not only LOAD_RESULT. Keep admission, invocation return and native/eBPF comparison separately reported.

## Related lessons

[global verification attribution](global-verification-attribution.md), [measurement identity drift](measurement-identity-drift.md), [guest output attribution](interleaved-serial-records.md).

## RT tracker controller recurrence, 2026-10-12

The [first runtime target](../../experiments/rt-component-runtime/selection-analysis.md)
admits its identical 235-instruction object in both attempts. In
`results/rt-minmax-20261012-01/` the compiled controller sets `repeat=1`
and exits 8 without an update; its API errno was not captured. The configured
syscall test implementation refuses that option, so the errno diagnosis is
source-based. Removing the field in `rt-minmax-20261012-02/` completes 32,768
compiled updates, matching every return and all six fields against a separate
native guest. No verifier limit or source function changes. The corrected
controller also records API error, errno and retval on future failures.

## Core mask unfolding reproduced the configured-API boundary

The [2026-10-11 finite-mask prototype](../../experiments/proto/archive/loops/core-mask-unfold/analysis.md)
admits two actual `hrtimer_bases_first` bodies in canonical stock KVM. Its first
comparison controller passed a `repeat` option unsupported by the syscall API
and recorded no individual API errno. Removing that option still returns actual
`rc=-524, errno=524` for every canonical invocation. The initial attribution to
`repeat` alone is withdrawn; no comparison completed in either canonical guest.
The preserved native body is then compared with the same BPF objects on the
existing L1 test-run-enabled image: 4,096 cases per variant, zero differences.
[Guest identities](../../experiments/proto/archive/loops/core-mask-unfold/guests.csv) and
[all comparison attempts](../../experiments/proto/archive/loops/core-mask-unfold/differential.csv)
keep stock admission, unsupported canonical invocation and separate L1 execution
distinct. Raw `results/proto-core-mask-unfold-20261011/` retains every attempt.
This is another recurrence of the configured test-run limitation, with no new
kernel change or claim that the canonical body executed.


## Atomic-OR comparison attempts, 2026-10-11

The [core atomic-OR prototype](../../experiments/proto/atomic-or-retry-collapse/analysis.md)
repeats the configured-API boundary. Stock admits both collapsed globals,
but its first comparison helper exits on absent fixture DATASEC metadata.
After fixing that lookup, helpers fail test-run with `repeat=1` and no
recorded API errno. Removing the option then captures `errno=524` for both
entries. The first attribution to the option alone is withdrawn: checking
the newer checkout's option rules did not establish the canonical image's
configured facility. None of those canonical attempts executes a BPF entry.

The identical BPF objects execute on the existing L1 image, matching 8,192
sequential inputs and 64 concurrent-round outcomes against separately built
native original bodies. Stock admission and that different-image execution
remain separate in the [attempts](../../experiments/proto/atomic-or-retry-collapse/attempts.csv)
and [guests](../../experiments/proto/atomic-or-retry-collapse/guests.csv).
The initial transport's completion text did not check the helper rc;
publication now requires the actual helper success. A guest's final marker
proves transport completion, not source entry execution. Raw
`results/proto-atomic-or-retry-collapse-20261011/` retains every attempt.

## Held runtime abort used the wrong output attribute, 2026-10-13

The first corrected [abort-command run](../../experiments/rt-component-runtime/abort-command-analysis.md)
finishes natively, but its compiled guest exits 21 after four original calls.
The held-call transport supplied `ctx_out`, which the actual syscall test
implementation in `kernel/kernel/bpf/syscall.c` rejects before entering BPF.
This recurrence removes that attribute and reads the private reply copied back
through `ctx_in`. The manager had admitted at 10,654 processed instructions;
admission did not establish that the rejected held call ran. Raw and CSV keep
that partial guest separate from the successful rerun.

## A retention observer read the previous hold channel, 2026-10-13

The first [retention diagnostic](../../experiments/rt-component-runtime/retention-analysis.md)
read the preceding abort channel's entered bit instead of its own retention
channel. The native guest ran four original calls but reported three unexpected
ordering results and exited 22; the intended hold was not established. The
compiled guest was not launched. The corrected observer uses its actual channel;
raw output retains the failed guest separately from the later counterexample.

The October15 [NULL-use PoC/CSVs](../../experiments/v-verifier/CHECKED-NULL-USES-20261015.md) admits the actual generic_fillattr object, then BPF_PROG_TEST_RUN returns EPERM before invocation. This image explicitly excludes programs with prog->aux->kop_terminal_effect; an inserted UD2 failure edge sets that property even when the intended input is non-NULL. The separate native boot completes128 cases, but compiled executions remain0. Preserve the operation and refusal; use the permitted component-entry route for a future differential. Raw: results/v-null-use-poc-20261015/differential-bpf-*.gz.

## Atomic bounds diagnostic, October16

The [scheduler atomic-word prototype](../../experiments/proto/archive/typed-memory/sched-atomic-word-checks/analysis.md)
first loads six two-function programs and then receives EPERM before its
first timing window. The configured `bpf_prog_test_run` refuses a program with
`kop_terminal_effect`; none of those invocations is execution evidence.
Its later integer-result fixture uses the same bounds check with an explicit
error return and completes the separately recorded calls. This changes the
diagnostic failure policy, not the kernel restriction or original void
scheduler body's execution status. Both attempts stay in the cited raw run.


The [October16 destructive-dispatch controls](../../experiments/p-asm-files/native-destructive-dispatch-20261016/analysis.md) first omit BPF_F_EBPFOS_COMPONENT and then set syscall test repeat=1. The former refuses load; the latter loads but returns EINVAL before invocation. Use the actual component interface and syscall default repeat=0; unchanged BPF bytes then execute the invalid-target failure path. The separate middle boot supplies16,384 native userspace pairs, while the final boot supplies checked-call execution and the capability refusal. Neither is original scheduler activation evidence.

## October 17: an unreachable terminal trap still marked the program

The [field-storage replay/CSVs](../../experiments/u-imports/field-storage-layout-20261017/analysis.md)
admits its private period fixture, then records actual `rc=-1,errno=1` at
test-run. `bpf_prog_test_run` refuses `kop_terminal_effect` programs before
invocation, even when this caller's non-NULL private objects make the source
trap unreachable. Inlining the private call and ordinary LLVM optimization
remove that unreachable branch before code generation; no bytecode or kernel
check is changed. The corrected native/BPF guests match256 full8-KiB buffers.
The failed invocation remains unexecuted evidence, and a larger serial export
that timed out supplies no completed comparison. Production source bodies
and the32 in-place links retain their ordinary checks.

The October20 [RT BTF batch/CSV](../../experiments/rt-live/array-query-batches-20261020/analysis.md) repeats this exact boundary: the separately linked type-count body loads, then test-run returns -1/EPERM on input0 in both original and restored arms. All compiled-body execution counts remain0; the named publication transaction and its five workload controls pass separately.
