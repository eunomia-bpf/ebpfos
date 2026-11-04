# Equal storage layouts concealed different pointer tags

Two pointer fields with equal offsets and widths can have different access contracts. A type version that drops BTF pointer tags can incorrectly treat a contract change as an unchanged type during linking or migration.

## What happened

On 2026-10-05 the [M3 C++ port record, Pointer tag contracts](../history/toolchain-before-end-state/retired-takeover/experiments/m3-components/CPP-PORT.md) found `user` and `rcu` tags colliding for scalar pointers. Named struct pointees retained tags, but scalar, void and anonymous pointees lost the tag name. [b9d071a5](https://github.com/eunomia-bpf/ebpfos/commit/b9d071a5) included TYPE_TAG names in field shapes and callable prototypes. Regeneration corrected 142 named type versions and 1,088 field rows without changing selected owners or membership. Real Clang BTF controls distinguished tags and rejected implicit user-to-RCU migration. The four-vCPU migration control covered 16 pipe buffers, normal rollback and a fault after eight entries; original pipe methods stayed native. Raw: `results/m3-tag-contract-20261005/`. No composed BusyBox gain followed.

## Root cause

The shared BTF model omitted tags for some pointee categories. Inference: physical representation was being used as the whole interface contract. Equal bytes did not supply equal pointer meaning.

## Options and trade-offs

Hashing only size/offsets is cheap and misses the observed contract change. Including tags and recursive type meaning adds compiler analysis and regeneration work, with no per-access runtime cost. Treating a tag change as migration-compatible would require an explicit semantic argument; copying the same address bytes cannot supply it. This fits [Design P3/P4/P5 and type-version linking](../../docs/design.md). Correct metadata alone still grants neither lifetime nor stock pointer authority.

## Decision and rule location

The generic BTF model was corrected; current compatibility rules live in [Design Components, data and versions](../../docs/design.md). The metadata collision was repaired. Safe admission and migration for arbitrary changed pointer contracts remain open.

## Notice it early

Use real compiler-emitted BTF with tagged scalar, void, anonymous and named pointees. Test equal-size contract changes separately from field additions and inspect rebuilt consumers of the shared BTF model.

## Related lessons

[Stale pointee layouts](stale-pointee-layouts.md), [function and type safety units](function-type-safety-units.md), [pointer round-trip origin](pointer-roundtrip-origin.md).

The October18 [unused native suffix class/CSVs](../../experiments/p-asm-files/unused-tail-20261018/analysis.md) catches a host/L1 mismatch: libbpf btf_is_mod includes TYPE_TAG,while the native register classifier must preserve that contract. The compiler now enumerates only typedef,const,volatile and restrict;actual TYPE_TAG input remains rejected. The failed mode6 assertion and corrected compiler/kernel controls remain under `results/p-unused-tail-20261018/`.
