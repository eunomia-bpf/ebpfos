# Assembly outputs and scalar globals disappeared from the write census

Counting only explicit field stores omits writes performed through inline-assembly destination operands and writes to scalar globals. A missing label can then conceal the source write that a verifier diagnostic concerns.

## What happened

On 2026-10-06, 8a6a710a used LLVM InlineAsm::ParseConstraints and ConstraintInfo::hasArg to locate indirect output destinations, and recorded scalar/global stores. Field-write roots rose from 541 to 597; 224 roots had global writes, including per-CPU __preempt_count. First-failure associations rose from 336 to 339 of 367 classified historical failures. The recorded readonly-write diagnoses all had a write/escape/native-mutation candidate, without proving their causes. Twenty-nine host fixtures passed; a separate [invalid assembly fixture](invalid-inline-assembly-fixture.md) was corrected and its diagnostic retained. Raw: `results/m2-idiom-memory-outputs-20261006.tar.gz`. This read-only measurement changed neither lowering nor the stock verifier and ran no new KVM experiment. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8a6a710a).

The 2026-10-10 [clock-reader check](../../experiments/sc-static-calls/port-memory-effects.md)
found the opposite error: unmodeled scalar port I/O was treated as a possible
callback-storage access. The C++ MC rule now distinguishes the twelve scalar
`IN`/`OUT` forms from string I/O. Four canonical calls in two clock readers
gain an addressless-storage summary; six other clock-path calls, including
four memory writers, remain identical. Existing MC controls check register
changes, adjacent accesses, string I/O refusal and retained source attributes.
Raw: `results/sc-port-memory-effects-20261010.tar.gz`; the analysis has a
bounded CSV. These are host effect-analysis results, with WK acceptance and
KVM differential pending; other unresolved writers keep the bindings open.

## Root cause

An IR-store-only view omitted source writes represented by assembly constraints and non-record storage. Register outputs consume no call argument, so output position alone is also an unreliable argument index. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8a6a710a).

## Options and trade-offs

Explicit-store counting is simple but incomplete. Treating every operand or memory clobber as a destination invents writes. Parsed indirect outputs identify actual destinations with compiler-analysis effort; input-only operands, bare clobbers and stack outputs do not grant field authority. Preserving actual widths, ordering and per-CPU context fits [kernel writes](../idioms/kernel-writes.md); stock acceptance still requires real pointer bounds and permission. No runtime speed result follows. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8a6a710a).

## Decision and rule location

The census retained structural constraint parsing and separate field/global labels. [Design source write sets](../design.md) derive exact operations; compiler assembly lifting must preserve their semantics rather than manufacture broader permission. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8a6a710a).

## Notice it early

Test register outputs before indirect outputs, mixed inputs, input-only constraints, scalar globals and bare memory clobbers. Validate fixture constraints with LLVM before using their failure as evidence about Linux lowering. [October 6 round](../history/m2-busybox-unified-rounds.md#2026-10-06-census-of-assembly-memory-outputs-and-global-writes), [commit](https://github.com/eunomia-bpf/ebpfos/commit/8a6a710a).
