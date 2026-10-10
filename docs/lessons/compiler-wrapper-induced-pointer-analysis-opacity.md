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

## Notice it early

Inspect wrappers introduced before analysis and follow each actual argument to its storage slot. Test two different slots through the same wrapper plus a body with an extra effect.
