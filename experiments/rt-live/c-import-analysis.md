# Resolve optimizer-selected conventions at the compiled import join

**Functions linked in place:185 together (+1), kernel/sched143 plus42 across11
other modules; canonical BusyBox membership52/1,012 (+1).** The new entry is
`internal_add_timer`. These are installed bindings. Individual execution hits,
function return/state differentials and per-call median/tail costs remain
unmeasured; no new timing study runs. [Module counts](../../archive/experiments/rt-live/c-import-data/modules.csv),
[all functions/cost cells](../../archive/experiments/rt-live/c-import-data/functions.csv).

Raw: `results/rt-c-imports-20261016-01/`; extract with
`provider_review.py --phase imports --run RAW --out EXTRACTS --native VMLINUX`.
The scope is two actual ABI refusals from the previous provider step. Both
retain their original BusyBox025403 source hashes and use the existing184-entry
provider pool, image and authority. No whole-image batch, kernel rebuild,
KOperation, verifier change or budget increase occurs. The historical2,048
subprogram configuration remains; this is not upstream256-budget admission.

The previous importer refuses the actual `calc_wheel_index` declaration even
though its physical arguments, register attributes, complete records and source
prototype all match. The mismatch is the caller's Fast convention versus the
provider's C export. The generic C++ importer now resolves that case only when
both retained original signatures describe ordinary C, each signature has
exactly the physical formal count, physical types/address spaces and ABI
attributes match, and the complete source graphs match. Variadic/packet
transports refuse. Every use must be a matching direct call with unchanged
ABI attributes, without musttail or operand bundles. Address escapes refuse.
No trust, NULL, lifetime, size or write permission is inferred.

At compilation the declaration and its direct calls change convention to C.
Arguments, results, attributes and operations stay unchanged. The actual Linux
call changes only `call fastcc i32` to `call i32`, with the same three operands,
nonnull annotation, debug location and result range. [Exact call comparison](../../archive/experiments/rt-live/c-import-data/ir-join.csv).
The stock LLVM linker then joins the real provider. No runtime wrapper,
argument packet/copy, lookup or dispatch path is introduced.

`component.py --compiled-imports TOOL` applies that check before needed-provider
linking; the ordinary tool is also discovered next to `export-abi` in the
installed tool suite. `ondemand_prepare.py` forwards the global tool option.
The existing ELF-tool build already installs the importer. Neither tool contains
Linux function names or per-function setup. All ordinary closure, source-field,
native-entry and kernel admission checks still run. `can_vma_merge_right`
continues to refuse its specialized packet versus restored provider prototype.
[Candidates](../../archive/experiments/rt-live/c-import-data/candidates.csv), [selected providers](../../archive/experiments/rt-live/c-import-data/providers.csv).

Twelve compiler controls pass, including the previous-tool refusal, complete
source mismatch, missing/non-C signatures, escaping address, musttail, bundles
and extension mismatches. Native-boundary imports and existing equal Fast
imports stay unchanged. A4097-case host check compares each return and memory
update; stock BPF code generation and repeat-conversion checks also pass.
These are host compiler diagnostics, not Linux function differentials.
[Controls](../../archive/experiments/rt-live/c-import-data/controls.csv). Fresh automatic discovery reproduces
the exact ELF, final bitcode and field table used by KVM.
[Installed-path check](../../archive/experiments/rt-live/c-import-data/automatic-control.csv).

Three four-vCPU/2GB KVM guests run separate native Linux, the185-entry route
and forced workload failure. The first wave installs all184 earlier entries;
the next ready wave installs the new arrival. Both journals update and restore
in reverse order. Each compiled arm completes20 BusyBox blocks equal to both
native blocks; the positive arm has two blocks begun after final cohort/version
validation. The forced arm's219-byte partial tail gets no complete-block credit.
All2,954 entry-byte observations pass. There are zero load/cold-link refusals,
controller errors or kernel fault signatures in these guests.
[Arms](../../archive/experiments/rt-live/c-import-data/arms.csv), [workload](../../archive/experiments/rt-live/c-import-data/workload.csv),
[progress](../../archive/experiments/rt-live/c-import-data/progress.csv), [journals](../../archive/experiments/rt-live/c-import-data/journals.csv),
[entry bytes](../../archive/experiments/rt-live/c-import-data/entry-bytes.csv).

The actual JIT path is native entry→one five-byte JMP→32-instruction root→direct
E8 call to the104-instruction compiled `calc_wheel_index`, followed by a checked
native `enqueue_timer` call. Native counterparts have22/96 instructions, and
`enqueue_timer` has36. Source scratch-output storage and argument moves occur
on both paths. The JIT additionally has its entry/frame sequence, two NULL
traps, frame-based scratch addressing and a call/return to `enqueue_timer`
where native tail-jumps. These remain explicit overhead, not removed by this
ABI fix. [Counts](../../archive/experiments/rt-live/c-import-data/code-counts.csv), [instructions](../../archive/experiments/rt-live/c-import-data/instructions.csv),
[resolved calls](../../archive/experiments/rt-live/c-import-data/calls.csv), [JIT extents](../../archive/experiments/rt-live/c-import-data/jit-roots.csv).
The native ELF scan confirms three aligned call sites from `__mod_timer`,
`add_timer_on` and `timers_dead_cpu`; raw retains complete caller disassemblies.
[Caller edges](../../archive/experiments/rt-live/c-import-data/native-callers.csv). These are static possibilities,
not execution traces or nanosecond cost measurements. No per-call manager,
lock, atomic, version test, ticket or counter is added.

The provider's scalar output slot needs no kernel-field authority rows; source
owner rows remain with their definitions, and the root's existing authority
remains checked. [Provider fields](../../archive/experiments/rt-live/c-import-data/provider-fields.csv).
Graphs remain immutable: updating an imported provider later requires relinking
dependent graphs. Existing direct publication/quiescent completion is unchanged;
old graphs remain held for suspended frames. Entry rollback does not reverse
source effects or prove physical retirement/layout migration.

Initial host diagnostics are retained: a relative dependency containing `..`
needed normalization before reading the frozen git snapshot, and a const-pointer
initializer needed correction before the tool built. An automatic-path attempt
incorrectly reused an existing preparation directory and stopped at its input
symlink before component emission. Its stale output-byte comparison receives
no control credit (`automatic-stale-output-check.json.gz`); only the fresh
successful preparation above counts. A native-call audit first used the old
output-directory spelling; its corrected run supplies the three edges. None
of these host diagnostics receives KVM execution credit.

After publication, retire **171,157,397 logical bytes** across8,451 completed
guest/preparation/diagnostic files and preceding published provider bulk raw.
[Retirement](../../archive/experiments/rt-live/c-import-data/retirement.csv). Keep all185 current ELF/field pairs
in `imports/current-functions.json`, current KVM/code evidence,
`compiler-source.zip` and `inspected-inputs.zip`. The prior provider run retains
its source/forwarding-refusal archives and small poison/native caller handoff
at their existing paths. Only two RT build roots remain, including the shared
SDK/provider and native images; no active guest uses the removed files.

The following [200-entry arrival step](utility-analysis.md) supersedes this
185-entry runtime snapshot and retains internal_add_timer's artifact in the
merged cohort. After both analyses/CSV extracts were pushed, this run's
remaining raw tree was retired; its entries/diagnostics remain represented by
the committed C-import tables and product controls. The new step retains its
current KVM/native oracle, code dumps and source/refusal archives.
