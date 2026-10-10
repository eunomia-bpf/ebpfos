# Generated load wrappers hid the actual pointer storage slot

A compiler-generated shared wrapper can make an ordinary source load look like a general opaque call. Treating all wrapper calls as one storage observation then conflates distinct slot arguments.

## What happened

The September 8 [pointer-wrapper record](https://github.com/eunomia-bpf/ebpfos/blob/de0c47de/results/source-pointer-read-wrapper-20260908-v85/README.md) found global loads wrapped in shared noinline functions before storage analysis. The analyzer treated them as general calls and rejected differing slot arguments. It recognized only an exact private/internal load-argument/return-load body and recorded each call’s own slot, retaining calls, volatility, alignment and atomic ordering. Twenty-four tests and a compiled host case produced 40/58/40 from two live origins. Actual v82 replay found 1,663 matching calls across 260 slots but zero pointer materializations; the scalar-cache KVM blocker remained. Raw results/source-pointer-read-wrapper-20260908-v85/.

## Root cause

The producer introduced a transparent wrapper that its analysis consumer did not understand; shared function identity incorrectly replaced per-call operand identity. The record states both facts.

## Options and trade-offs

Keeping calls opaque is conservative but loses source facts the compiler itself wrapped. Recognizing the exact body adds analysis effort and preserves each actual observation; summaries must reject extra writes or changed returns. Inlining is another possible route with code-size/optimization trade-offs. Names, initializer values or equal types cannot grant pointer lifetime or authority. Today’s C++ pipeline must preserve source identity through its own transformations under stock rules. The zero full-image gain remains explicit; no speed or workload success follows.

## Decision and rule location

The historical analyzer understood the exact wrapper shape; dynamic allocation/publication closure remained open. [Design P2/P3/P4](../design.md) owns complete generic source analysis; [AGENTS.md Safety invariant](../../AGENTS.md) excludes fabricated pointers.

For the 2026-10-10 LLVM case, [9a5feb6b](https://github.com/eunomia-bpf/ebpfos/commit/9a5feb6b2fb8057fe00cfadc4cb3ce8ef370ecd9)
checks original returned-view graphs before introducing caller-local argument
stores and still rechecks changed available bodies. Ignoring every store
would erase genuine Linux writes; tracking compiler-owned observations keeps
that distinction with more pass-order/dataflow work and no measured runtime
gain. Extraction, either module order and logical linking-type controls remain
host checks, separate from the 4,096 KVM value pairs. [Narrowed-index lesson](narrowed-alignment-displacement.md)
records the distinct numeric-terminal repair and unchanged Linux budget stop.

## Notice it early

Inspect wrappers introduced before analysis and follow each actual argument to its storage slot. Test two different slots through the same wrapper plus a body with an extra effect.

## Caller-owned argument storage obscured a read graph

The October 10 alignment check exposed the same ordering trap: lowering a
callee first inserted local argument-tail stores in its caller, then a fresh
read-graph check treated those compiler stores as source pointer escapes.
The compiler now checks original returned-view graphs before changing any
callee interface, retains only each owner's loads through weak handles, and
still checks source kinds and changed available bodies. The
[host checks and separate KVM control](../../experiments/v-verifier/NARROWED-OFFSETS-20261010.md)
retain the failed ordering check and final extraction/idempotence checks;
whole-image admission remains for WK.

## Related lessons

[Narrowed alignment indices](narrowed-alignment-displacement.md),
[loaded offsets versus pointer values](loaded-offset-versus-pointer-value.md),
[optimizer effect attributes](optimizer-attributes-effects.md),
[IR function identity](ir-function-order-reporting.md).
