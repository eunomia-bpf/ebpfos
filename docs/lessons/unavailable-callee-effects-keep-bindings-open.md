# Unavailable callee effects kept otherwise known callback bindings open

Known callback stores do not establish a closed target set if a reachable writing callee is unavailable. Treating that missing body as effect-free would convert incomplete compilation into unsupported exclusivity. Running assembly lifting earlier helps only when it supplies the actual body and effects.

## What happened

On 2026-10-10 [73e161aa](https://github.com/eunomia-bpf/ebpfos/commit/73e161aa) inspected the existing WK assembly, static-binding and field-binding reports. [Analysis and CSV](../../experiments/sc-static-calls/effect-prerequisites.md) cite `results/wk-20261010T035509Z/{assembly-report,static-bindings,field-bindings}.json.gz` and `results/sc-hub-binding-effects-20261009.tar.gz`, member `candidate-discovery.json`. No compiler, census, fixture, stock load or KVM run was performed; product code stayed unchanged.

WK already lifts assembly before target discovery, but `__switch_to_asm` remains unavailable on register 4, RSP. The report counts 8,639 blocked closures. Earlier retained discovery records the writing declaration in `__schedule`, instruction 625. Current inventories retain eight unassociated static updates and 19,377 unassociated writes; APIC has two known targets and clock read five, but both bindings remain open. The 29 lifted/44 unavailable/47 alias assembly inventory and source dependency ranks are prerequisites, not predicted admission gains. These exact scopes are in the [dated analysis](../../experiments/sc-static-calls/effect-prerequisites.md).

The subsequent [SC native-write-footprint check](../../experiments/sc-static-calls/native-write-footprint.md)
found that separating a known write address from unbound stored bits was
still insufficient: both actual scheduler arguments retained BTF source
identities 228, 54422 and 54423, while the native tail prototype selected
54422. `scoped.jsonl` in `results/sc-native-write-footprint-20261010.tar.gz`
records complete 2,368-byte domains and the refused candidate. No effects
changed; the product edits were withdrawn. This host result teaches a
separate obligation: an assembly tail's input mapping must preserve effects
on every actual source storage domain, not merely its physical pointer ABI
or one native prototype. It establishes no stock admission or execution.

## Root cause

The source-effect pass preserves an unknown writer for a writing declaration. The unbound stack-register input prevents a faithful body from entering that analysis, so known stores elsewhere cannot discharge the unknown effects. This is a P/U assembly/context prerequisite, rather than a dispatch parser error. Inference: ignoring the unavailable call could make an escaped field look closed; the report does not claim an unsafe dispatch was installed or executed.

## Options and trade-offs

Ignoring the declaration would shrink unresolved sets cheaply but lose Linux effects and the basis for a static target proof. Inventing a no-write contract or choosing the known targets alone would have the same defect. Preserving the unknown writer costs no source-semantic substitution, but blocks compilation/admission until a real body or justified source contract is available. Faithfully lifting RSP/context operations requires assembly and typed-storage work before SC can use those effects. A runtime fallback would not satisfy [Design P1–P4](../design.md). No measured runtime performance comparison exists; the immediate trade-off is compiler effort versus honest unresolved coverage under unchanged stock checks.

## Decision and rule location

The [source-effect/target report](../../experiments/sc-static-calls/STATUS.md) keeps these bindings open; the [function-pointer idiom](../idioms/function-pointer-calls.md) owns closed target/effect obligations. [Design function/type safety and mutable call bindings](../design.md) requires verified targets and source-exact writes. [Implementation](../implementation.md) assigns assembly/context and callback work to their existing owners. No new gate or native coexistence route is introduced.

## Notice it early

Check actual pass ordering and each missing body's reason before attributing every unresolved binding to target discovery. Keep unknown writing declarations in the effect graph and inspect the concrete source caller. Separate known targets, unassociated writes, unavailable bodies and closure ranks; removing one prerequisite does not prove the whole closure admitted. Read retained reports in place before starting another census or batch.

## Related lessons

[Source census authority](source-census-authority.md), [typed memory model](typed-memory-model.md), [indirect calls](indirect-callx.md), [closure dependency barriers](barrier-dependency-closure.md), [zero-gain probes](zero-gain-probes.md).
