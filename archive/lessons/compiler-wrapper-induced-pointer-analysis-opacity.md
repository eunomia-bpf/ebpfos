# Generated load wrappers hid the actual pointer storage slot

A compiler-generated shared wrapper can make an ordinary source load look like a general opaque call. Treating all wrapper calls as one storage observation then conflates distinct slot arguments.

## What happened

The September 8 [pointer-wrapper record](https://github.com/eunomia-bpf/ebpfos/blob/de0c47de/results/source-pointer-read-wrapper-20260908-v85/README.md) found global loads wrapped in shared noinline functions before storage analysis. The analyzer treated them as general calls and rejected differing slot arguments. It recognized only an exact private/internal load-argument/return-load body and recorded each call’s own slot, retaining calls, volatility, alignment and atomic ordering. Twenty-four tests and a compiled host case produced 40/58/40 from two live origins. Actual v82 replay found 1,663 matching calls across 260 slots but zero pointer materializations; the scalar-cache KVM blocker remained. Raw results/source-pointer-read-wrapper-20260908-v85/.

The complete [C++ matcher](https://github.com/eunomia-bpf/ebpfos/blob/de0c47de6f8b6a9e8bf0e946644eb46be0414d2e/tools/component-gen/source_pointer_storage.inc) requires a direct internal/private function with one parameter, one actual argument equal to this analyzed slot address, a result of the stored pointer type, and exactly one block containing a pointer load from that parameter followed by a return of that same load. Extra instructions, a different return and operand bundles refuse the read summary. The enclosing slot analysis also refuses calls with operand bundles before its other call cases. This is an exact structural rule, not a summary inferred from the helper's name or from every caller using the same prototype. The [whole retained fixture](https://github.com/eunomia-bpf/ebpfos/blob/de0c47de6f8b6a9e8bf0e946644eb46be0414d2e/tests/test_source_pointer_storage.py) supplies separate negatives for an extra store, returning @a instead of the load, and a `deopt` bundle carrying the slot even when the body is just load/return. Those are retained host controls, not newly executed bundle semantics or guest verdicts.

The positive [two-slot fixture](https://github.com/eunomia-bpf/ebpfos/blob/de0c47de6f8b6a9e8bf0e946644eb46be0414d2e/tests/test_source_pointer_storage.py) stores a live @a/@b choice into @slot and @b into @other, then calls the same noinline reader with each address. @a/@b contain 11/29, so reading @slot plus @other yields 40/58/40 across true/false/true. It asserts that both calls and the wrapper's volatile aligned load remain in the transformed IR. Materialization uses the actual call result in comparisons/selections over proved source origins; it does not replace that result with the ELF initializer or remove the observation. A separate mixed-slot test changes from blanket refusal to discovery of one origin and one read for @slot; discovery alone is not a materialized load or admission.

The [full-source scan program](https://github.com/eunomia-bpf/ebpfos/blob/de0c47de6f8b6a9e8bf0e946644eb46be0414d2e/results/source-pointer-read-wrapper-20260908-v85/actual-source-check.cpp) counts exact read calls and their distinct global actuals, then invokes the production storage lowering. Its [retained complete output](https://github.com/eunomia-bpf/ebpfos/blob/de0c47de6f8b6a9e8bf0e946644eb46be0414d2e/results/source-pointer-read-wrapper-20260908-v85/actual-source.txt) reports 1,663 calls, all with global actuals, 260 unique slots and **zero** materializations. The count includes such actual globals as kmem_cache and the generated launch path/argv; matching an observation does not establish its storage domain. The scan runs no BPF load or guest. The [24-test log](https://github.com/eunomia-bpf/ebpfos/blob/de0c47de6f8b6a9e8bf0e946644eb46be0414d2e/results/source-pointer-read-wrapper-20260908-v85/tests.txt) and [report](https://github.com/eunomia-bpf/ebpfos/blob/de0c47de6f8b6a9e8bf0e946644eb46be0414d2e/results/source-pointer-read-wrapper-20260908-v85/README.md) therefore establish compiler diagnostics and unchanged remaining rejection, not 1,663 admitted operations.

## Root cause

The producer introduced a transparent wrapper that its analysis consumer did not understand; shared function identity incorrectly replaced per-call operand identity. The record states both facts. The [previous general-callee fallback and repaired source](https://github.com/eunomia-bpf/ebpfos/commit/de0c47de6f8b6a9e8bf0e946644eb46be0414d2e) differ at the observation boundary: the fallback follows a formal only when all calls pass the same slot, whereas this exact read can be recorded per actual call. Recognizing the wrapper does not remove closed-store, escape or establishing-write requirements.

## Options and trade-offs

Keeping calls opaque is conservative but loses source facts the compiler itself wrapped. Recognizing the exact body adds analysis effort and preserves each actual observation; summaries must reject extra writes or changed returns. Inlining is another possible route with code-size/optimization trade-offs. Names, initializer values or equal types cannot grant pointer lifetime or authority. Today’s C++ pipeline must preserve source identity through its own transformations under stock rules. The zero full-image gain remains explicit; no speed or workload success follows. A broader call summary could cover more bodies but must account for their effects and call-site operands. Body-only reasoning is insufficient for the refused bundled call. Keeping the actual read/call avoids changing its volatility and ordering, at the code cost of the retained call plus any emitted selection. That cost was not measured. The [historical materializer](https://github.com/eunomia-bpf/ebpfos/blob/de0c47de6f8b6a9e8bf0e946644eb46be0414d2e/tools/component-gen/source_pointer_storage.inc) also demands an establishing store on its supported predecessor chain before an observation; a recognizable reader and known initializer are not enough.

## Decision and rule location

The historical analyzer understood the exact wrapper shape; dynamic allocation/publication closure remained open. [Design P2/P3/P4](../../docs/design.md) owns complete generic source analysis; [AGENTS.md Safety invariant](../../AGENTS.md) excludes fabricated pointers.

For the 2026-10-10 LLVM case, [9a5feb6b](https://github.com/eunomia-bpf/ebpfos/commit/9a5feb6b2fb8057fe00cfadc4cb3ce8ef370ecd9)
checks original returned-view graphs before introducing caller-local argument
stores and still rechecks changed available bodies. Ignoring every store
would erase genuine Linux writes; tracking compiler-owned observations keeps
that distinction with more pass-order/dataflow work and no measured runtime
gain. Extraction, either module order and logical linking-type controls remain
host checks, separate from the 4,096 KVM value pairs. [Narrowed-index lesson](narrowed-alignment-displacement.md)
records the distinct numeric-terminal repair and unchanged Linux budget stop.

## Notice it early

Inspect wrappers introduced before analysis and follow each actual argument to its storage slot. Test two different slots through the same wrapper plus a body with an extra effect. Add a call-site operand bundle and a live read preceding its establishing store. Report discovery, materialization, host value checks and actual stock admission separately: the [fixture and zero-materialization replay](https://github.com/eunomia-bpf/ebpfos/blob/de0c47de6f8b6a9e8bf0e946644eb46be0414d2e/results/source-pointer-read-wrapper-20260908-v85/README.md) have deliberately different scopes.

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

The [October 12 expiry conversion prototype](../../experiments/proto/archive/loops/ktime-expiry-verified-steps/analysis.md)
retains the same observation-order trap in
`results/proto-ktime-expiry-20261012-01/`: source-clock observation runs after
wrapping and includes the wrapper's argument loads, then aborts with
`Unknown source global read`. No BPF object or guest is produced. The `-02`
retry observes the original body before creating argument loads. Both source
retry edges then compile and independently verify; 840 original stable calls
and 840 scheduled compiled comparisons pass with unchanged limits. The
wrapper loads are kept as wrapper operations rather than treated as clock
reads or suppressed. Scheduled readers still establish no live memory or
concurrent-writer authority.
