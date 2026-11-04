# An array element lost its enclosing callback object

A source pointer recovered from a record array can identify its enclosing object without proving the array's allocation capacity. Skipping arrays loses real callback producers; treating a flexible tail as a bounded allocation would invent memory authority. The compiler must recover the storage relationship and keep the extent obligation separate. [Analysis](../../tools/componentizer/static_calls/pass.cpp).

## What happened

On 2026-10-10 commit `6cf944a1e804923aaf30cecdec757821eda34a3f` found the tracepoint registration writer recovering a `tp_probes` header from its first flexible-array element, then storing `rcu_free_old_probes` in its RCU callback. The existing struct/union walk skipped record-array members. Following native array elements recovered two `callback_head.func` producers with compatible BTF prototypes; eight other stores stayed unchanged. `results/sc-hub-source-20261010.tar.gz` retains paired store rows, `delta.json`, compiler-control output, summary and frozen sources. [Controls](../../tools/componentizer/static_calls/test_object_types.cpp).

APIC and clock target sets remained open; no immediate admission gain or KVM differential was claimed. These are source-analysis results, not execution evidence. [SC record](../history/2026-10-10-sc-static-calls-rounds.md), `6cf944a1`.

## Root cause

The enclosing-record analysis represented struct and union members but omitted arrays of those records. The source's first-element relationship therefore disappeared before producer classification. Fixed elements must fit the declared count; a flexible tail supplies only its first-element relationship. This diagnosis follows the source/control delta in `6cf944a1`; allocation capacity cannot be inferred from it. [Implementation](../../tools/componentizer/static_calls/pass.cpp).

## Options and trade-offs

Refusing arrays is conservative and cheap but misses real Linux stores needed to close callback targets. Following exact native element identity and offsets costs BTF analysis and negative controls, while retaining source accesses and stock checking. Inferring arbitrary flexible-tail capacity would simplify later bounds work but violate source memory authority. The selected recovery fits design P2/P3/P5 and grants neither pointer trust nor lifetime; it establishes no runtime speed or closure gain. [Design](../../docs/design.md#required-properties), [controls](../../tools/componentizer/static_calls/test_object_types.cpp).

## Decision and rule location

The `embeddedRecord` analysis in [pass.cpp](../../tools/componentizer/static_calls/pass.cpp) now follows supported record arrays. [Controls](../../tools/componentizer/static_calls/test_object_types.cpp) reject wrong identities, offsets, out-of-count fixed elements and unsupported zero-length arrays. The design still owns complete target closure and typed memory; `6cf944a1` supplies descriptive recovery only.

## Notice it early

When a callback store loses its object type, trace the complete enclosing-storage path, including arrays. Test fixed-count boundaries separately from the first flexible-tail element and confirm that ordinary field lookup still refuses unknown flexible capacity. Compare producer rows before claiming an admission gain. [Observed control](../../tools/componentizer/static_calls/test_object_types.cpp).

## Related lessons

[Union embedding](union-embedding-type-walk.md), [member bounds versus allocation](array-member-bounds-versus-allocation.md), [source census authority](source-census-authority.md), [static-call bindings](static-call-bindings.md).
