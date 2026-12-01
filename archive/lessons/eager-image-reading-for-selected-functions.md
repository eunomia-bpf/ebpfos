# Linking a few functions still read every image body

Per-function source linking can retain whole-image preparation cost if it eagerly deserializes all function bodies before choosing the members. Cache hits do not help a missed link, and smaller output does not show that preparation work was small. The [measured reader comparison](../history/wk-runs/wk-20261010T073245Z-lazy-link-input.md) found this cost without changing the compiled program.

## What happened

The [October 13 loop-inlining repair/CSV](../archive/experiments/sc-static-calls/OPEN-LOOP-REGRESSION-20261013.md)
repeats the empty-lazy-definition trap: two selected bodies are available, but
ordinary loop analysis of an unmaterialized callee crashes the diagnostic.
`FiniteLoopCalls` now retains that call until a body is available. The repaired
reader keeps other definitions lazy and checks only `msr_init`/`perf_msr_probe`;
this establishes neither whole-image source effects nor admission.

On 2026-10-10, [6dbf45b2](https://github.com/eunomia-bpf/ebpfos/commit/6dbf45b2) changed the C++ image linker to LLVM 18.1.3's lazy bitcode reader. Previously each missed closed-source link deserialized all bodies in the 135 MB prepared image. The new reader materializes selected real bodies before alias/storage discovery and cloning, while retaining eager metadata for source prototypes. Text IR and per-unit routes remain supported. [Implementation patch](https://github.com/eunomia-bpf/ebpfos/commit/6dbf45b2), [linker interface](../../tools/componentizer/component_link/README.md).

The host comparison linked actual one-, two- and five-body groups (`vdso_fault`, `initramfs_async_setup`, `vdso_setup`). Eager and lazy bitcode and call graphs matched byte for byte. Summed link times were 78.079460 and 50.545921 seconds; the final default binary also reproduced the five-body output. Six focused controls and seven existing data-alias controls passed, including imports, initialized function-pointer storage, debug prototypes, missing members and alias refusal. The initial detached build produced no usable binary, and a retry encountered its own preflight directory; both failures precede measured results and remain compressed. [Analysis and CSV](../history/wk-runs/wk-20261010T073245Z-lazy-link-input.md).

Raw is `results/wk-20261010T073245Z/lazy-link-input/`. After analysis and CSV publication, [ef1b416f](https://github.com/eunomia-bpf/ebpfos/commit/ef1b416f) retired generated comparison bitcode and the private build, retaining compressed scripts, source snapshots, logs and independent hash audits. The sole active full batch kept its frozen eager linker. This was selected host preparation with no stock load, source execution or changed-rule whole-image timing. [Scope and cleanup](../history/wk-runs/wk-20261010T073245Z-lazy-link-input.md).

The same repeated-read cost also affected WK's bounded unit extractor. The October 10 [two-shard comparison and 26,012-byte CSV](../history/wk-runs/wk-20261010T110731Z-lazy-unit-extraction.md) extracts 64 actual functions from the active 141,487,868-byte prepared image in place: summed eager/lazy clocks are 93.759/44.156 seconds, with byte-identical units/manifests and approximately half the peak process RSS in each shard. Eight host fixtures cover roots, shard IDs, preparation/inventory, both alias routes, text and prepared callee contracts; separate readback matches 198 compressed/workspace payloads, including 192 unit files. This is host extraction only, not a new KVM load or full-batch latency. The frozen watcher keeps its earlier reader until the next normal snapshot. Referenced callee bodies/debug attachments must be materialized before reading source contracts, while function-alias RAUW retains an eager fallback. Initial build failures and the separate [early-result readback race](result-manifest-before-payload-completion.md) remain in the raw control.

The [SC inlining check](../archive/experiments/sc-static-calls/PRIVATE-INLINE-SCOPE-20261011.md)
on 2026-10-11 crashed in LLVM InlineFunction/CloneAndPrune/ValueHandle while
inlining the unmaterialized `get_work_pool` definition. Materializing metadata
alone still crashed. A lazy definition is not a declaration, yet its IR body
can be empty. Refusing inlining until that body is available makes both final
29-caller queries pass module verification and retains the callee dependency.
The added unavailable-body compiler control passes. This repairs a bounded
host query; it supplies no new WK or KVM result. Raw failed and successful
queries remain in `results/sc-inline-scope-20261011.tar.gz`.

The [SC source-effect continuation and CSV](../archive/experiments/sc-static-calls/SOURCE-EFFECT-COMPLETENESS-20261011.md)
found a second consequence in ten actual core/hub bodies. A lazy definition
passed `isDeclaration()==false` with no materialized instructions, so discovery
reported ten callback sets closed after scanning only those bodies; two calls
then lowered. In particular, this incorrectly reported the clock set closed
while the rest of the image's writers remained unread. Discovery now retains
`unmaterialized_source_effects` for static and indirect bindings, reports the
unread body count and distinguishes an encoded definition from an available
body. The selected positive producers and prototype comparisons remain; the
ten partial sets stay open. An existing compiler control materializes the
remaining bodies and recovers the complete ops-table set. This is a source
completeness repair, with no WK admission or KVM execution credit. Raw:
`results/sc-core-call-contracts-20261011.tar.gz`. Fully materialized WK input
needs no additional source reading, and the sole full watcher remains WK's.

The [V core type screen/CSV](../../experiments/v-verifier/CORE-TYPE-SCREEN-20261011.md)
initially found no unsized call matches because referenced lazy callees had no
materialized debug attachments. Materializing the actual callees recovers one
stack-buffer call; its unresolved dependency still prevents admission credit.
This repeats the existing reader ordering requirement, not a new rule.

## Root cause

The eager IR reader performed work for unselected bodies before the member list took effect. LLVM's lazy reader permits body materialization to follow selection, but alias discovery and cloning still require every selected definition; declarations alone would lose actual calls or storage. Metadata must retain the source prototypes outside that selection. Those ordering requirements appear explicitly in the [C++ patch](https://github.com/eunomia-bpf/ebpfos/commit/6dbf45b2). The scoped timing establishes this reader comparison, not a general memory reduction or whole-image speedup.

## Options and trade-offs

Eager reading is simple and sees all definitions, but repeats large host work for small missed links. Lazy reading reduces the selected preparation time here at modest linker effort; forgetting to materialize selected bodies would threaten source fidelity. Keeping metadata eager costs remaining preparation work but preserves real imports and debug contracts. Per-function bitcode units are another supported route, with extraction/storage effort and the same requirement to retain actual referenced definitions. Omitting real bodies or using placeholders would invalidate Linux semantics and stock evidence. [Reader controls](../history/wk-runs/wk-20261010T073245Z-lazy-link-input.md), [design P2/P4/P9](../../docs/design.md).

No option supplies runtime speed or new admission merely by preparing faster. The busy-host clocks exclude selection, build, compression and audit; the post-fix whole-image latency remained unmeasured. Actual output equality permits downstream evidence reuse only under the separate cache rules. [Measured limits](../history/wk-runs/wk-20261010T073245Z-lazy-link-input.md).

For the later extractor, lazy body reading keeps preparation and inventory eager and materializes referenced real callees before consuming their contracts. Function-alias replacement originally retained an eager fallback, avoiding incomplete alias rewriting at the cost of whole-image work for that case. The current extractor resolves those aliases in the per-unit value mapper and keeps the source aliases alive for unread bodies; eager preparation/inventory retain their existing canonicalization. Supporting data aliases and text input costs focused compiler controls; restricting lazy input to easy roots would lose the demonstrated route coverage. Its approximately halved per-process RSS and faster 64-function extraction are measured host results, not general memory guarantees. Changed extraction recipes invalidate that preparation output, while byte-identical derived units may retain downstream content-cache evidence under the existing cache rules. [Extractor implementation, controls and CSV](../history/wk-runs/wk-20261010T110731Z-lazy-unit-extraction.md).

## Decision and rule location

The default lazy reader and explicit `--lazy-input=false` comparison live in [component_link/link.cpp](../../tools/componentizer/component_link/link.cpp). [Design Compilation and P9](../../docs/design.md) owns per-function units and faithful whole-image scale. This host optimization changes neither verifier rules/budgets nor the frozen active batch's identity.

The selected-unit reader lives in [batch_units.cpp](../../tools/componentizer/whole_kernel/batch_units.cpp). The later comparison changes only the next normal frozen snapshot; it supplies no new canonical admission headline or reason to restart the sole active watcher. [Publication and retained cleanup](../history/wk-runs/wk-20261010T110731Z-lazy-unit-extraction.md).

## Notice it early

Measure missed links with small real member sets and inspect when bodies are materialized. Compare complete output bitcode and call graphs, including initialized callback storage, aliases and source prototypes. Check host preparation, stock admission and runtime clocks separately. The cited comparison executed these focused checks; larger scale/memory and post-change whole-image timings are still separate questions.

## Related lessons

[Recursive source walks](repeated-recursive-source-closure-walks.md), [evidence-cache validity](offline-cache-validity.md), [actual retained source closure](retained-local-closure.md), [host memory kills](../../docs/dev/lessons/workspace-group-oom.md), [materializer name lookup](materializer-method-hid-body-helper.md), [result readiness](result-manifest-before-payload-completion.md).

The [October31 alias extraction follow-up](../experiments/p-compiler/lazy-function-aliases/analysis.md)
compares direct and addressed aliases, pointer-result contracts, closures and
text input against eager output. A synthetic selected-root control uses less
peak RSS without changing its unit bytes; the existing split-product KVM
control passes with an alias-bearing input module. This removes an observed
eager path, but does not attribute or prove recovery from the separate
full-rung SIGKILLs. Referenced bodies still materialize before contract analysis.
