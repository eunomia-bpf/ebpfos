# A call-free component was required to advertise kfunc calls

A request reader required a nonzero kfunc relocation count even when the selected component's reachable code called no kfunc. A related generator required a whole-image bounded-memory call inside every independent unit. Both confused an optional dependency of the selected code with a mandatory property of every component.

## What happened

On 2026-09-21 [0aa47762](https://github.com/eunomia-bpf/ebpfos/commit/0aa477627f35ab015b8231290a69aea22f668d8e) records a coherent independent unit refused at `request-abi`, before the verifier: the aggregate's `bpf_rdonly_cast` relocation sites were outside that unit's closure. The C reader replaced the unconditional nonzero requirement with agreement between relocation count and the associated BTF fields. It also rejected a zero-relocation request still carrying this format's unresolved `PSEUDO_CALL`/-1 marker as `kfunc-relocation-absent`.

The [committed host fixture](https://github.com/eunomia-bpf/ebpfos/blob/0aa477627f35ab015b8231290a69aea22f668d8e/tests/target-upstream-jit-request/test_upstream_repro_kfunc_btf_identity.py) builds the actual C reader and exercises absent, inconsistent and unresolved-call cases. Its call-free input passes the request-ABI check and then fails for missing arenas; the test's name says “admits,” but it proves neither stock admission nor guest execution. Other cases can skip when historical artifacts or UAPI are absent. This workstream inspected the source and executed no fixture or KVM run.

On 2026-09-22 [8d579a78](https://github.com/eunomia-bpf/ebpfos/commit/8d579a78929827ef090e87330734c6241256b6fc) removed the generator's refusal when a selected unit lacked the aggregate's bounded-memory call. It emitted zero optional fields for absence and remapped the call/count when present, with scoped host fixtures. [bf806850](https://github.com/eunomia-bpf/ebpfos/commit/bf806850284858c023381b29b41be1f29cff0d18) then corrected the manifest to report that scoped record rather than the aggregate record. No passing independent-unit KVM result is named by these patches.

September 23 [e0e3fa38](https://github.com/eunomia-bpf/ebpfos/commit/e0e3fa38f824ec13fdedd29999bb6dea44035398) fixes the remaining genuinely absent bounded-memory record: the projection helper now returns None before dereferencing it, and terminal-operation validation receives an empty call-index list. Its added host fixture asserts that absence returns None. Inference from the replaced subscripting: callers that actually supplied no record would previously stop during preparation; the patch provides no retained traceback, failing request or KVM rerun. This is another consumer of the existing optional-dependency contract, not a new mandatory operation or permission to leave a required call unresolved.

## Root cause

The optional operation's count and metadata were inherited from a broader artifact or made unconditional. The selected unit's actual call closure was the relevant dependency. Removing the nonzero clause alone would still leave inconsistent metadata or unresolved placeholders. [Reader repair](https://github.com/eunomia-bpf/ebpfos/commit/0aa477627f35ab015b8231290a69aea22f668d8e), [unit scoping repair](https://github.com/eunomia-bpf/ebpfos/commit/8d579a78929827ef090e87330734c6241256b6fc).

## Options and trade-offs

Requiring or inserting a dummy call is simple but adds an unnecessary dependency and can change source effects or execution cost. Dropping every relocation check saves work but can hand an unresolved or wrongly described call to the loader. Deriving optional fields from real retained calls costs extraction/linking effort and preserves the selected Linux closure; absent calls need no advertised provider. The host checks measure request handling, with no program speedup or stock-admission gain. [Historical count and marker controls](https://github.com/eunomia-bpf/ebpfos/commit/0aa477627f35ab015b8231290a69aea22f668d8e).

Today's [Compilation/P2/P4 design](../../docs/design.md) requires complete compiled callees and typed interfaces. Ordinary ELF/libbpf relocation handling must describe the real emitted calls. Reinstating the retired arena request format, bounded-memory service or its identity gate is unnecessary; this evidence supports honest optional dependency handling, without changing stock verifier semantics.

## Decision and rule location

The old reader and generator allowed genuinely absent optional calls while preserving their real relocation obligations. The old compiler-service/arena path is retired. [Design Compilation and KOperations](../../docs/design.md) owns current closure and operation contracts; [CONTRIBUTING.md](../../CONTRIBUTING.md) excludes redundant gates. **Open:** compiling and admitting the full real component closure; passing this host request stage did not establish it.

## Notice it early

Compare the selected unit's emitted calls with its relocation records and diagnostic manifest. Include a closure with no optional call, a closure with the call and an unresolved placeholder; report the exact stage reached. Keep absence separate from a missing required dependency or a stale target ID. [Scoped controls](https://github.com/eunomia-bpf/ebpfos/commit/8d579a78929827ef090e87330734c6241256b6fc).

## Related lessons

[Image-local BTF IDs](descriptor-id-drift.md), [loaded subprogram boundaries](loaded-subprogram-partition.md), [complete retained closure](retained-local-closure.md).
