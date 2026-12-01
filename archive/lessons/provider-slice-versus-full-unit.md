# A closed provider slice replaced a full source translation unit

A small slice selected for one imported function cannot replace a full translation unit already needed by another component. Doing so silently removes sibling callbacks and makes provider selection depend on discovery order.

## What happened

On 2026-10-02 [e75b87b8](https://github.com/eunomia-bpf/ebpfos/commit/e75b87b8) reconciled U's 37-object replay after a closed `__seq_puts` slice replaced full `fs/seq_file.o` IR for the in-cut `proc_mounts_operations` object and hid six sibling callbacks. Selecting full IR for in-cut units restored 15 resolved imports, 55 remaining call edges and the prior state table. [743af860](https://github.com/eunomia-bpf/ebpfos/commit/743af860) then emitted one multi-root bundle for `__seq_puts`, `seq_putc`, `seq_write` and their `strlen` dependency, removing iteration-order selection. The [whole recursive-leaf record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/P-RECURSIVE-LEAF.md) distinguishes the corrected aggregate table from a fresh complete run. Raw: `results/u-imports-recursive-leaves-20261002/{baseline-trial,new-trial,coverage-corrected.tsv}` and `results/u-imports-multi-root-20261002/`. No new guest run accompanied these repairs; retained writable state still stopped the affected components.

## Root cause

The record identifies one translation-unit identity shared by a full in-cut provider and a narrower out-of-cut slice. Inference: the cache or selection key omitted the requested root set and source boundary.

## Options and trade-offs

One small slice per discovered helper saves work but can erase other required functions. Keeping the full in-cut unit preserves those bodies at higher initial IR size; ordinary reachability analysis can later remove genuinely unused code. A multi-root bundle preserves every selected callback and shared dependency without arbitrary iteration order, at graph and bundle-building effort. Copying definitions separately risks duplicate state and private-symbol collisions. Today's compiled linker must preserve actual source closure and data identity, then obtain stock admission for the final programs. Removing apparent call edges without those bodies proves neither Linux fidelity nor runtime performance; these host repairs admitted no new program.

## Decision and rule location

The trial retained full IR for in-cut translation units and bundled the selected out-of-cut roots together. [Design Compilation and Loading and linking](../../docs/design.md) owns complete source bodies; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest result scope. General closure-complete compilation remains open.

## Notice it early

Request two sibling callbacks from one provider unit in both discovery orders. Compare the final definitions, shared globals and call graph with the actual requested roots before counting removed dependencies.
