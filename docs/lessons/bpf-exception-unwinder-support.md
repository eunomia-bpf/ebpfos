# A compiled exception path lacked the guest's unwind support

Emitting a stock BPF exception call does not establish that the configured guest JIT can unwind it. LLVM's noreturn handling can independently omit the terminal instruction required by a BPF program.

## What happened

The [I archive, Steps 1–2](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) records both failures on 2026-10-03: the initial miss handler's noreturn call omitted the mandatory final BPF exit, and the canonical `CONFIG_UNWINDER_GUESS` image did not support stock `bpf_throw`. Failed `fixture-kvm-*` attempts were retained. The replacement diagnostic returned private `{value,status}` results and propagated failure before further caller effects. Five stock loads and nested calls passed on a separate full-config image; canonical syscall test-run still returned -524. Raw: `results/i-indirect-20261003/fixture-nested-kvm/guest.log`, `fixture-kvm-status-live/guest.log` and the initial attempts. These fixtures supplied no canonical composed gain.

## Root cause

The source record identifies separate compiler terminal-emission and configured JIT/unwinder failures. Inference: availability of a helper declaration was mistaken for usable control transfer on the actual image.

## Options and trade-offs

A supported stock exception facility can express nonlocal failure cheaply, but depends on the real unwinder and complete compiler emission. Changing the image can provide a diagnostic baseline at build and comparison cost; it cannot repair the old result retroactively. Explicit status propagation avoids that unwinder dependency with caller ABI/control-flow effort and possible call overhead. It must preserve the source's specified failure and effect order, rather than create a new runtime escape for unproved memory or callbacks. Bytecode terminal patching and private unwind engines are excluded. Today's all-compiled closure still needs ordinary typed calls and faithful Linux traps/recovery.

## Decision and rule location

[Design P3/P4 and Compilation](../design.md) require unchanged stock semantics and source fault behavior. [AGENTS.md](../../AGENTS.md) requires actual compiler/verifier identities and prohibits private execution engines and structure-hiding object repairs. The historical private status ABI is evidence, not an architectural requirement.

## Notice it early

Inspect final emitted control flow and test exception paths on the intended configured image. Record load, invocation, unwind and output separately; preserve the rejected original rather than claiming the alternate image executed it.

The October15 [NULL-use PoC/CSVs](../../experiments/v-verifier/CHECKED-NULL-USES-20261015.md) repeats this configuration failure: all eight stock bpf_throw candidates reject because the actual c74a822dde65 image uses UNWINDER_GUESS. The compiler reuses the already registered terminal UD2 instruction instead, retaining Linux exception-entry dependencies. That permits scoped admission, not test-run execution; the terminal-effect refusal is recorded separately. Raw: results/v-null-use-poc-20261015/unsupported-stock-exit/.

The October15 [generated caller-codec diagnostic](../../experiments/p-asm-files/native-record-callers-20261015.md) repeats the same bpf_throw rejection in five real loads on image 9c1972c4742a. A second attempt called the existing UD2 operation as an ordinary kfunc; all four loads reject before instruction analysis (`KOperation btf_id 33313 cannot be called as a kernel function`). Reuse must follow the operation’s established compiler encoding, not merely its C declaration. No caller-codec BPF execution occurred. Raw: results/p-native-record-callers-20261015/.
