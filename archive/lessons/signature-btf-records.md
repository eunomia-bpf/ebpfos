# A signature was judged by unrelated same-tag BTF records

Two C translation units can legitimately define different records with the same tag. An interface check must follow the actual type IDs referenced by its function signature; searching every record with that name can falsely refuse a good interface or accept the wrong one.

## What happened

On 2026-10-05 [f4cac25b](https://github.com/eunomia-bpf/ebpfos/commit/f4cac25b) corrected the linker after real separate-unit export/import controls reproduced false unknown-version refusals caused by unrelated same-tag records. Changed referenced layouts still refused even when a matching record existed elsewhere. The complete [LK status](../history/toolchain-before-end-state/lk-native-routes/STATUS.md#check-the-signatures-actual-btf-records-2026-10-05) records the real `cut:_raw_read_lock` object: three `file_system_type` records with two hashes. Its actual `get_fs_type` layout still differed from the image and remained refused. A positive-contract fixture separately failed stock verification at an unguarded global pointer dereference, `R1 invalid mem access 'mem_or_null'`: zero programs loaded, no execution. Raw: `results/lk-export-layout-20261005.tar.gz`.

The [retained-archive review](../history/data/lk-export-layout-20261005.tar.gz.md) resolves the headerless `test-returns.tsv` schema from the [historical fixture writer](https://github.com/eunomia-bpf/ebpfos/blob/f4cac25b4/tools/componentizer/component_link/test-interface-records.py). Its [expected returns](../history/data/lk-export-layout-20261005.tar.gz.expected-returns.csv) name an expected `root` return, not an executed comparison. The [stock observations](../history/data/lk-export-layout-20261005.tar.gz.stock-observations.csv) retain load rejection and a successful diagnostic-runner exit separately. Correct BTF interface checks do not provide the missing nonnull global pointer contract. Resolving this data schema does not turn the historical native coexistence route into current architecture or add a new guest result.

The [whole 162-line separate-unit fixture](https://github.com/eunomia-bpf/ebpfos/blob/f4cac25b41f67596d82857a3ae633288614c7023/tools/componentizer/component_link/test-interface-records.py) checks both actual exports and represented extern imports. It keeps a reachable helper using the other same-tag layout, then swaps the referenced export/import layout while a compatible unrelated record remains. The positive host check leaves the linked object and cached bitcode unchanged. Its `root 16` input supplies the sum expected if execution occurs; writing that table is not an observed result. The [interface plans](../history/data/lk-export-layout-20261005.tar.gz.interface-plans.csv) describe represented dependency order and stub-first SCC preparation, with no runtime binding. The [host observations](../history/data/lk-export-layout-20261005.tar.gz.host-observations.csv) retain the separate missing/static export, width and referenced-layout refusals; these cannot be counted as stock rejections or admitted components.

The separate stock fixture uses four-vCPU KVM, Linux 7.1.8-00303-g48cdc9785170 #108, GCC 13.3.0/GNU ld 2.42, libbpf v1.8 and loader flags zero. The [literal stock observations](../history/data/lk-export-layout-20261005.tar.gz.stock-observations.csv) retain ten processed instructions followed by `R1 invalid mem access 'mem_or_null'`, load rc −13, zero programs loaded and `execution=not_run comparisons=0`. The later diagnostic completion token and guest exit zero do not override that rejection. The [scope outcomes](../history/data/lk-export-layout-20261005.tar.gz.scope-outcomes.csv) keep verification and whole-load timings separate from unmeasured intra-/cross-component call cost. Neither the expected 16 nor planned member copies is an executed source comparison or performance gain.

## Root cause

The report identifies name-wide version aggregation where signature-specific traversal was needed. Inference: a nominal C tag was mistaken for a unique linked type identity.

## Options and trade-offs

Rejecting all duplicate tags is conservative but blocks valid separately compiled Linux units. Choosing whichever record matches an expected hash could conceal a genuinely stale caller. Following the signature's actual binary BTF IDs requires graph traversal but preserves the emitted contract; several conflicting versions within that signature still need refusal. Exact layouts do not supply nullability, lifetime or write authority, and do not imply stock admission. This fits today's function/type safety units and type-version epochs; performance and migration remain separate obligations.

Preserving real caller-proven nonnull facts at a private callee can retain more verifier context, with compiler/call-boundary work; a globally callable export still requires its own accurate pointer contract. Type-layout compatibility cannot create that contract, allocation lifetime or field authority. Rejecting the fixture honestly preserves the unresolved compilation obligation, while choosing a matching unrelated record or assuming nonnull from its layout merely conceals it. These are qualitative alternatives, not measured repairs of this run. [Caller-context distinction](btf-global-caller-range-loss.md), [actual rejected fixture](../history/data/lk-export-layout-20261005.tar.gz.stock-observations.csv), [current Design Compilation and Verification](../../docs/design.md).

## Decision and rule location

The linker adopted referenced-record checks without deleting or renaming BTF records. [Design Types and layouts and Loading and linking](../../docs/design.md) own actual callable/type contracts; [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids hiding raw failures. The historical native image check is evidence of this compiler distinction, not current native-call support. The host false refusal is repaired; the retained global-pointer fixture remains rejected, and complete compiled Linux closure and eBPF BusyBox boot remain open. [Recovered scope](../history/data/lk-export-layout-20261005.tar.gz.md).

## Notice it early

Compile two units with the same tag and different layouts, retain both records, and inspect the signature's actual references. Change the referenced layout while leaving an unrelated correct record present; that combination must not appear compatible. Then check the actual stock load independently: retain expected inputs, admission verdict and executed comparisons as separate observations. A matching signature and successful diagnostic exit do not establish a source return. [Fixture inputs and verdicts](../history/data/lk-export-layout-20261005.tar.gz.md).

## Related lessons

The separate [equal-storage pointer-merge lesson](equal-storage-graphs-do-not-close-callback-merge.md)
owns the 2026-10-10 firmware callback-field loss and its open producer/prototype
obligations. Its [source-contract report and CSV](../archive/experiments/sc-static-calls/CORE-TYPE-FLOW-20261010.md)
retain all four host query sites with no product rule, stock gain or execution.
[Canonical global ambiguity](canonical-global-btf-ambiguity.md) concerns a
different independently checked boundary.

## Equivalent storage declarations in linked runtime units, 2026-10-13

The [independently loaded runtime handover](../archive/experiments/rt-component-runtime/entry-set-runtime-analysis.md)
adds explicitly supplied exported storage to the entry's BTF type-version
contract. Its first host attempt calls the model's strict `oneLayout` for
`pcpu_block_md`, but the real linked manager has equivalent definitions from
its fixture and generated migration C. The command aborts before any guest;
raw `results/rt-entry-set-runtime-20261013-01/` retains the failure.

The existing function-interface collector already merges identical layout
versions. The new storage collector now uses that same distinction: one
unique canonical version succeeds, missing or conflicting versions refuse.
No type authority, alias discovery or verifier fact comes from the supplied
names. A host same-size reordered global retains its callable prototype while
changing the storage version; a missing name refuses. Actual runtime metadata,
allocator layouts and diagnostic hold storage enter the real replacement
contract. This fixes record multiplicity and closes an observed preparation
failure without treating incompatible definitions as equivalent.


The [October18 native parameter composition/CSVs](../experiments/p-asm-files/sibling-parameter-contracts-20261018/analysis.md) finds the same scope error within one signature:an annotation on another formal suppressed this formal's checked object requirement. Inspect the actual FUNC and FUNC_PROTO component indices independently. Keep same-argument,unknown function-wide,value and malformed tags conservative;do not erase any native call check. In WK runtime358 the affected native interfaces are the two APIC mask calls,`__mod_zone_page_state` and `_prb_read_valid`. All44 direct callers are included;35 saved units exist. Four ring-buffer forwarders advance,two admit,none lose admission;their source instructions and BPF executable text remain identical. Native caller-held context is still unproved and grants no entry authority.
