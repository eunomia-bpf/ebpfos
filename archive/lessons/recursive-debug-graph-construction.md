# Recursive native types were imported before their nodes were complete

Building recursive LLVM debug types requires preserving each native record's identity while its members and callback prototypes are still under construction. Reusing incomplete nodes can merge distinct records or replace a recursive callback with a void pointer.

## What happened

On 2026-10-05 [aa84791d](https://github.com/eunomia-bpf/ebpfos/commit/aa84791d) and the [whole native-graph record](https://github.com/eunomia-bpf/ebpfos/blob/aa84791d/experiments/v-verifier/BTF-GRAPH-RECOVERY.md) report two importer failures: initially empty debug records merged before their differing members were populated; a callback cycle became `void *` without a temporary prototype node. The repair allocated distinct record nodes, cached temporary callback prototypes before recursing, and propagated unsupported members through cached nodes. Tests inspected actual emitted BTF, including two same-name recursive records and a typedef/callback cycle. The earlier 22-prototype variant failed repeat stability and was replaced, with its logs retained.

The final captured 100-module replay restored 33 import prototypes across 17 modules and changed BTF in 13 objects. All executable sections stayed identical; three real four-vCPU KVM batches admitted zero, with failure classes 21/37/42 unchanged. Raw: `results/v-btf-pointees-20261005.tar.gz`. These metadata repairs supplied no pointer authority or composed execution.

## Root cause

The record identifies partial construction and cycle handling as the causes. Inference: structural uniquing saw incomplete shapes before the importer had established their native identities; recursive descent lacked a reusable in-progress prototype.

## Options and trade-offs

Treating a cycle as void is cheap but loses Linux's actual callable type. Merging empty records saves nodes and can conflate incompatible layouts. Distinct temporary nodes followed by faithful completion require careful LLVM API work and preserve recursion. Unsupported annotations must remain unsupported through caches. Correct BTF helps the stock loader compare contracts but grants no lifetime, bounds, trust or write permission. This fits [Design types/layouts and C++ compilation](../../docs/design.md), with no measured runtime speed effect.

## Decision and rule location

The importer completed distinct native records and recursive prototypes through LLVM metadata APIs. [Design Compilation](../../docs/design.md) owns type retention; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged verifier semantics and honest failures. The construction bugs were repaired in the tested graphs; general pointer safety remains **open**.

## Notice it early

Import two initially empty records with different eventual members, and a callback referring back to its containing type. Inspect final BTF and repeat the pass; verify cached unsupported members cannot become supported by being visited again.

The [October26 scope-interface regression and CSVs](../experiments/compiler/p-verifier-scope-20261026/current-source/prototype-repair/analysis.md) repeat a context-sensitive cache failure: a prototype first visited inside an owner record retained forward-declared pointer arguments when reused as an outer native interface. Native DWARF and BPF BTF then disagreed on record kinds. Import each outer argument at its own level. The old executable fails the two-field host control; the repaired one passes, and all 21 comparable KVM import failures advance without creating a body admission. Nominal nested declarations are not permission to discard an outer interface.
