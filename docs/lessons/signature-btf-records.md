# A signature was judged by unrelated same-tag BTF records

Two C translation units can legitimately define different records with the same tag. An interface check must follow the actual type IDs referenced by its function signature; searching every record with that name can falsely refuse a good interface or accept the wrong one.

## What happened

On 2026-10-05 [f4cac25b](https://github.com/eunomia-bpf/ebpfos/commit/f4cac25b) corrected the linker after real separate-unit export/import controls reproduced false unknown-version refusals caused by unrelated same-tag records. Changed referenced layouts still refused even when a matching record existed elsewhere. The complete [LK status](../history/toolchain-before-end-state/lk-native-routes/STATUS.md#check-the-signatures-actual-btf-records-2026-10-05) records the real `cut:_raw_read_lock` object: three `file_system_type` records with two hashes. Its actual `get_fs_type` layout still differed from the image and remained refused. A positive-contract fixture separately failed stock verification at an unguarded global pointer dereference, `R1 invalid mem access 'mem_or_null'`: zero programs loaded, no execution. Raw: `results/lk-export-layout-20261005.tar.gz`.

## Root cause

The report identifies name-wide version aggregation where signature-specific traversal was needed. Inference: a nominal C tag was mistaken for a unique linked type identity.

## Options and trade-offs

Rejecting all duplicate tags is conservative but blocks valid separately compiled Linux units. Choosing whichever record matches an expected hash could conceal a genuinely stale caller. Following the signature's actual binary BTF IDs requires graph traversal but preserves the emitted contract; several conflicting versions within that signature still need refusal. Exact layouts do not supply nullability, lifetime or write authority, and do not imply stock admission. This fits today's function/type safety units and type-version epochs; performance and migration remain separate obligations.

## Decision and rule location

The linker adopted referenced-record checks without deleting or renaming BTF records. [Design Types and layouts and Loading and linking](../design.md) own actual callable/type contracts; [AGENTS.md](../../AGENTS.md) forbids hiding raw failures. The historical native image check is evidence of this compiler distinction, not current native-call support.

## Notice it early

Compile two units with the same tag and different layouts, retain both records, and inspect the signature's actual references. Change the referenced layout while leaving an unrelated correct record present; that combination must not appear compatible.

## A core pointer merge retains two actual record identities

The scoped [SC source-contract check](../../experiments/sc-static-calls/CORE-TYPE-FLOW-20261010.md)
on 2026-10-10 follows the canonical `fwnode_full_name_string` parameter to BTF
41803 and its `fwnode_get_nth_parent` return to 41804. Both describe
`fwnode_handle`; `ImageTypes::sameStorage` matches their complete graphs.
The PHI nevertheless has no single nominal identity, and all three ops calls
lose their source fields. `ktime_get_with_offset` retains `clocksource.read`
in the same query. Raw `results/sc-guarded-objects-20261010.tar.gz` includes
both query versions, binary-BTF member/prototype observations and their checks;
the adjacent CSV retains all four sites.

This distinguishes lost field discovery from an unavailable clock field.
Choosing either merge input by its name or equal storage would bypass the
separate prototype and producer-set obligations. A repair must retain every
actual input's fields and verify the callable contract independently. No
identity-merging rule, stock admission gain or differential execution is
claimed; APIC/clock's unknown effects remain blockers.
