# A compiled exception path lacked the guest's unwind support

Emitting a stock BPF exception call does not establish that the configured guest JIT can unwind it. LLVM's noreturn handling can independently omit the terminal instruction required by a BPF program.

## What happened

The [I archive, Steps 1–2](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) records both failures on 2026-10-03: the initial miss handler's noreturn call omitted the mandatory final BPF exit, and the canonical `CONFIG_UNWINDER_GUESS` image did not support stock `bpf_throw`. Failed `fixture-kvm-*` attempts were retained. The replacement diagnostic returned private `{value,status}` results and propagated failure before further caller effects. Five stock loads and nested calls passed on a separate full-config image; canonical syscall test-run still returned -524. Raw: `results/i-indirect-20261003/fixture-nested-kvm/guest.log`, `fixture-kvm-status-live/guest.log` and the initial attempts. These fixtures supplied no canonical composed gain.

## Root cause

The source record identifies separate compiler terminal-emission and configured JIT/unwinder failures. Inference: availability of a helper declaration was mistaken for usable control transfer on the actual image.

## Options and trade-offs

A supported stock exception facility can express nonlocal failure cheaply, but depends on the real unwinder and complete compiler emission. Changing the image can provide a diagnostic baseline at build and comparison cost; it cannot repair the old result retroactively. Explicit status propagation avoids that unwinder dependency with caller ABI/control-flow effort and possible call overhead. It must preserve the source's specified failure and effect order, rather than create a new runtime escape for unproved memory or callbacks. Bytecode terminal patching and private unwind engines are excluded. Today's all-compiled closure still needs ordinary typed calls and faithful Linux traps/recovery.

## Decision and rule location

[Design P3/P4 and Compilation](../../docs/design.md) require unchanged stock semantics and source fault behavior. [CONTRIBUTING.md](../../CONTRIBUTING.md) requires actual compiler/verifier identities and prohibits private execution engines and structure-hiding object repairs. The historical private status ABI is evidence, not an architectural requirement.

## Notice it early

Inspect final emitted control flow and test exception paths on the intended configured image. Record load, invocation, unwind and output separately; preserve the rejected original rather than claiming the alternate image executed it.

The October15 [NULL-use PoC/CSVs](../../experiments/v-verifier/CHECKED-NULL-USES-20261015.md) repeats this configuration failure: all eight stock bpf_throw candidates reject because the actual c74a822dde65 image uses UNWINDER_GUESS. The compiler reuses the already registered terminal UD2 instruction instead, retaining Linux exception-entry dependencies. That permits scoped admission, not test-run execution; the terminal-effect refusal is recorded separately. Raw: results/v-null-use-poc-20261015/unsupported-stock-exit/.

The October15 [generated caller-codec diagnostic](../../experiments/p-asm-files/native-record-callers-20261015.md) repeats the same bpf_throw rejection in five real loads on image 9c1972c4742a. A second attempt called the existing UD2 operation as an ordinary kfunc; all four loads reject before instruction analysis (`KOperation btf_id 33313 cannot be called as a kernel function`). Reuse must follow the operation’s established compiler encoding, not merely its C declaration. No caller-codec BPF execution occurred. Raw: results/p-native-record-callers-20261015/.

## Image-aware stock NULL failure exit, October15

The [NULL exception comparison/CSVs](../../experiments/v-verifier/NULL-EXCEPTION-EXIT-20261015.md) retains an ungated8-function/16-load PoC that loses four admissions on image5b663475275d: a real bpf_throw BTF declaration and registration still do not supply x86 JIT unwind support. Native nonempty ORC tables now select the stock error exit; otherwise the previous terminal encoding remains byte-identical for45 complete objects and preserves four admissions. On borrowed ORC imageaf0d0727a7a3,4,096 typed-container observations match native fork PIDs, NULL returns -EFAULT before later writes, and a live acquired task rejects with bpf_throw would lead to reference leak. LLVM must retain a structural BPF exit after an always-throwing last function and clear incompatible optimization-only effects through its callers. Stock __bpf_kfunc has no BTF declaration tag; actual registration is the verifier’s responsibility. A compatible source declaration is imported conservatively, while a local body/wrong cookie prototype is never overwritten. Failed serial recovery lacks a complete CRC-checked chunk set and gets no execution credit; the final negative uses the actual native acquire prototype, rather than the initially incompatible forward declaration. Stock exceptions also cannot cross helper callback frames; conservative address-use roots and their compiled callees retain the terminal exit, while direct/transitive callback controls refuse without that exit.

The [common native boundary KVM family/CSVs](../../experiments/p-asm-files/native-common-catalog-20261015.md)
registers5895 IDs but still rejects the actual bpf_throw caller with -524 on
the guess-unwinder base. A separate leaf frontend explicitly returns error91
before later effects; it supplies256 BPF/native matches and8 rejected-target
observations without changing SC's exception path. Registration and a successful
status-return diagnostic do not prove production exception support or scheduler
admission. Raw: results/p-native-common-catalog-20261015/checked-family/ and
checked-return-family/.

The [common substrate composition/CSVs](../../experiments/p-asm-files/common-context-20261015.md) repeats the ordinary-kfunc UD2 refusal before any instruction is processed. Its corrected load-only control uses the already-supported KOperation sidecar protocol. Only the marked non-sleepable native replacement and original syscall contexts load; observers and sleepable variants still refuse. No UD2 execution or source-body differential is claimed. Raw: results/p-common-context-20261015/.


The [scheduler dispatch exit comparison/CSVs](../archive/experiments/sc-static-calls/SCHEDULER-DISPATCH-EXITS-20261015.md) repeats the registered-but-unsupported stock throw failure on the common image. Reuse the existing terminal instruction encoding and retain Linux exception-entry dependencies; an ordinary kfunc call is insufficient. The real KVM verifier admits the representative typed caller and the released-heap-reference control, but refuses the live reference with `terminal effect would lead to reference leak`. These are load-only results; UD2 was not executed. Propagate changed failure effects through callers while retaining parameter/resource contracts, and retain a structural BPF return after either terminal protocol. Shared NULL controls cover both real ORC and guess-unwinder images. Initial context-slot and same-named task-pointer refusals preceded the intended resource check; only the stock heap allocation/drop pair reaches it. Failed header/link and dependent preparation attempts remain diagnostic in `results/sc-dispatch-exits-20261015/`; no guest was launched for the incomplete-object attempt.

The October24 [checked-guard run/CSV](../experiments/p-asm-files/checked-guard-cost-20261024/analysis.md) repeats this distinction with completed images whose ORC section names exist but their tables are empty. They correctly retain terminal refusal; only nonempty tables select the stock exit. Loop exhaustion now reuses that same selection, callback exclusion, structural return and caller-effect invalidation as NULL failures. KVM observes normal completion, ELOOP on exhaustion and EFAULT on NULL; selected-process rollback remains unmeasured. A separate nullable-global timing fixture reaches the verifier's SCC-visit error and is retained for U rather than repaired through private analysis or bytecode changes.
