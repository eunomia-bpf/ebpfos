# eBPFOS persistent make-tree audit

2026-11-07; Workspace yunwei356/ebpfos-dev; repository /workspaces/repository; tree /workspaces/store/trees/edit-loop-native (T below).

## Scope and evidence

Read engineering.md (especially Three minutes from edit to boot) and the latest user-instruction.md first. Requirements: preserve one make tree, never build from scratch/delete outputs to rebuild, no project-defined hashes, three minutes from kernel/toolchain edit to a booted result.

Inspection started at 80d4f04d9e and ended about 19:39 UTC at af731ea9a4, also observed as T/pipeline's revision. Findings use **committed af731ea9a4**, except explicitly marked **working-copy draft**. run.py and CMake citations use committed line numbers unless marked draft. Concurrent edits were observed in run.py, export.py, census_export.py, rung.py, toolchain/targets.cmake, LLVM BPF CMakeLists.txt and several transitive headers. Draft improvements are not treated as delivered fixes.

Confirmed = the described read/write/control flow or missing edge was read in code. This is static evidence, not a newly reproduced failure or timing measurement. Suspected = a conditional consequence not established for the current retained state. Ranking is qualitative: wrong images and whole-image invalidation first.

No Workspace/repository edits, commits, jobs, builds, tests or guests were run. No process environment, queue status or credential was read/printed. Only this requested local report was authored. No runtime performance acceptance is claimed.

## Ranked findings

### F01 — Confirmed: lowering still depends on Native image facts absent from its make prerequisites

Locations: units.mk:18-20,40-41; lower_unit.py:19-30,61-64; whole_image/run.py:474-499,604-625; btf_type_pass.cpp:1884-1917,2574-2605,2656-2661; native_set/kernel_global_storage_pass.cpp:13-23; plan/x86_ir_pass.cpp:1180-1204 (all compiler paths are under tools/componentizer).

Reads: native.vmlinux via EBPFOS_TYPE_BTF, including BTF contracts, kfunc registrations, ELF/DWARF storage identities and static-function bindings. Make knows only the unit source, every compiler/*.so, codegen and an existing feature table. RetainTypeNames converts selected numeric metadata after lowering; it cannot undo transformations already selected from image facts.

One-file edit: changing another function's registration, contract or symbol binding can leave a caller's extracted bytes unchanged, so make retains lowering produced from different Native facts. This is distinct from the fixed serialization of type IDs.

Smallest make fix: move late binding to census; make remaining actual image-fact readers depend on stable consumed facts/provider units using depfiles. A whole native.vmlinux prerequisite is a correctness fallback but recreates full relowering, so is not the final minute-scale solution.

### F02 — Confirmed: lowering reads other functions' IR through an undeclared side channel

Locations: whole_image/run.py:481-487; native_set/stock_helper_reads.h:17-42,55-57; component_link/native_readonly_bodies.h:137-140,200-215; units.mk:40.

Reads: inputs/link.json, an image-adjacent helper object or the full retained native_ir named by that JSON; optionally EBPFOS_NATIVE_BODY_IR. None is a lower-rule prerequisite.

One-file edit: changing a helper can retain a caller's old imported/inlined helper behavior when its own unit stays byte-identical. Smallest fix: record actual imported provider units on consumer depfiles. A dependency on all linked IR for every caller would restore whole-image invalidation.

### F03 — Confirmed graph omission: Native does not explicitly depend on the plugin binaries it loads

Locations: build.py:34-53,187-189,203-226; kernel/scripts/Makefile.build:288-289; kernel/scripts/Makefile.vmlinux_o:75-76.

Reads: installed frontend/function-section plugins at stable paths in KCFLAGS, and the LTO plugin loaded by LD. The inspected Kbuild rules have no explicit prerequisites on those project binaries or LD Python code. A new binary at the same path does not change the command string.

Edit consequence: a plugin change followed by a one-file kernel edit can create mixed old/new frontend results; an unchanged Native link may not load the updated LTO plugin. Whether an individual compiler depfile happens to list a loaded plugin was not established; the project provides no such edge itself.

Smallest fix: frontend plugin prerequisites on C compilation; LTO plugin/LD implementation prerequisites on the Native link. Use normal files/depfiles, not hashes embedded in flags.

### F04 — Confirmed: pinned pipeline still reads the mutable shared kernel/SDK

Locations: pipeline_run.sh:11-21; tree.mk:18,31-37; tree.py:15-38,47-69; toolchain/__init__.py:35-37; sections/capture-features.sh:12,16-23.

Reads: T/pipeline/kernel is explicitly a symlink to /workspaces/repository/kernel, also verified with readlink. REV pins pipeline code, not this kernel. Sync copies dirty/untracked files; default toolchain and feature capture read that SDK directly. T/.lock does not lock shared-submodule editing.

One-file edit: a pinned job may compile an uncommitted/partly edited kernel or SDK, including changes after Git/stat discovery but before rsync completes. Smallest fix: select the kernel revision/source explicitly, sync it once, and point every SDK consumer at the retained T/kernel. Consume agreed committed content without recreating the build tree. The Python import pinning fix does not pin this input.

### F05 — Confirmed: most implementation changes are invisible to make and to inner reuse checks

Locations: tree.mk:45-49,61-98,104-127; units.mk:36-44; census.py:43-71; prepare_image_inputs.py:27-30.

Reads omitted from prerequisites: extraction/lowering Python; runtime/link/pipeline.py and image.py; census/pool/binding/frame/ELF helpers; feature capture code; capture binding and recipe code. A lists three Python files but not their semantic helpers. Exporter tracks runtime C/H wildcard but not its CMake/build driver or kernel SDK/archive.

Toolchain edit: a fix can be committed while targets stay current until a kernel change accidentally wakes them. Adding an outer dependency alone is insufficient: census Inputs.current and bound.json can still return old per-entry outputs.

Smallest fix: put actual implementations/tools on their consuming make edges and inner current-tests; emit data depfiles and use compiler include depfiles. Do not make every output depend on all repository code.

### F06 — Confirmed, working-copy draft: fixed backend paths leave later patches unapplied

Locations: draft llvm_bpf/CMakeLists.txt:14-16,39-48; draft toolchain/targets.cmake pahole block (committed counterpart 765-783).

Writes: hash removal changes native-BPF-<key> to native-BPF, but patch application remains entirely inside NOT EXISTS .../BPF.td. Pahole receives a fixed prefix without its patch files becoming build-step dependencies.

Toolchain edit: after the directory exists, a changed backend patch is never applied. Successful make/Ninja can use the old backend. Fixed ExternalProject stamps likewise do not express changed bytes in same-path patch files.

Smallest fix: ordinary patch/source-update targets depending on those patch files, preserving the directory and unchanged source timestamps; wire the pahole patch/update step to its real inputs. Do not delete/rekey a tree. This draft was not yet the pinned pipeline's code.

### F07 — Confirmed, working-copy draft: new A reuse misses JIT changes for trusted/native/failed objects

Locations: draft export.py:253-302, especially 272-295; draft census_export.py:84-95; tree.mk:104,113.

Reads/reuse: changed verifier archive mtimes invalidate only an old tier == verified. The supplied archives also include arch/x86/net/built-in.a (JIT). The draft omits Native/BTF/boot-engine and export.py itself from its collection identity, and can return before host collection.

One-file edit: a JIT fix can leave trusted machine code old; verifier relaxation never promotes retained trusted results; a prior native/pipeline failure can survive an engine fix. Native alias/placement changes can miss recollection.

Smallest fix: separate verification, JIT and host-collection prerequisites. Every emitted tier depends on JIT inputs; transient failed loads are unfinished targets. Collection depends on Native symbol/placement facts and its implementation. Keep per-object reuse, not the assumption that trusted means engine-independent. No executed draft regression is claimed.

### F08 — Confirmed: the make graph does not encode the advertised full stage ordering

Locations: tree.mk:28-56,83,95,105-106,125,132; tree_steps.sh:11-16.

Graph: sync/native/tools are separate phony commands. Neither all:export nor boot depends on running them. Preparation depends on compilation.json, not the phony units target whose FORCE recipe actually invokes extraction/lowering. Existing Native files have no producing rule in this graph.

One-file edit: make boot/all can use old Native/units unless the caller separately specifies the right complete target sequence. Multiple targets with -j lack dependency-enforced ordering. Smallest fix: connect actual file/check targets; use order-only prerequisites where discovery must run without propagating unchanged bytes. Keep diagnostic stage targets, but make final targets reach their real prerequisites.

### F09 — Confirmed: retained T/pahole bypasses later encoder updates

Locations: tree.mk:35-37; scripts/pahole-globals.sh:5-10; scripts/build-pahole-globals.sh:6-10; lower_unit.py:103-111.

Reads: Native forces PAHOLE_BINARY=T/pahole; wrapper rebuilds only if that executable is absent. Tools target does not install/update T/pahole, which was observed as a retained executable.

Toolchain edit: the shared toolchain can contain a corrected encoder while Native emits BTF with the old one. Smallest fix: a normal retained T/pahole target installed by tools, with encoder prerequisites, and an edge from Native's BTF-producing link. Preserve equal installed bytes' timestamp.

### F10 — Confirmed: committed A still reloads every batch after ordinary Native rebuilds

Locations: committed census_export.py:83-106; tree.mk:104-115.

Reads: every batch freshness check includes whole native.bzImage even with --verifier-inputs. New native.o also makes every batch recollect.

One-file edit: changing a non-engine kernel file updates bzImage and reloads all A batches despite unchanged BPF objects. Smaller verifier archive prerequisites do not prevent it.

Smallest fix: separate boot-image choice from complete verdict dependencies; track actual verifier/JIT/registration/config/BTF dependencies. Merely dropping bzImage while retaining an incomplete two-archive engine model risks wrong reuse. Draft per-object reuse addresses cost but has F07.

### F11 — Confirmed: one changed A object reloads its whole 2,048-entry batch

Locations: committed census_export.py:55-106,140-146,224; export.py:224-237.

Work: freshness is per batch; pending is every plan entry. Stable batch numbering prevents unrelated renumbering, but not reloading up to 2,047 unchanged neighbors and recollecting all batch objects.

Smallest fix: per-object verdict/JIT targets; execute their dirty union in the existing guest/batch machinery. Keep stable labels through insertion/removal. Draft implementation needs F07 corrected.

### F12 — Confirmed: Native/AOT overwrite the same target and delete it to force relinks

Locations: build.py:56-61,219-227,275-318,320-328.

Writes: link-mode marker records Native/AOT ownership of build/vmlinux.o. Switching back to Native deletes it. Every AOT link deletes it unconditionally; BTF rebinding can delete/relink again. LD command also changes between modes.

One-file/no-op consequence: after boot, even an otherwise unchanged loop reconstructs Native's whole link/LTO result before replacing it again for AOT. This is forced relinking, not a claim that every C file recompiles, but violates no-delete-to-rebuild and destroys Native link reuse.

Smallest fix: retain separate Native-link and AOT-replacement targets within the SAME tree. AOT consumes retained native.o plus manifest/object prerequisites. Communicate freshness through Kbuild/make edges instead of unlinking vmlinux.o. No per-lane tree is required.

### F13 — Confirmed: project-defined CMake hashes still create cold backend/pahole subtrees

Locations: committed llvm_bpf/CMakeLists.txt:15-23,46-54,61-81; toolchain/targets.cmake:765-783.

Writes: concatenated patches select native-BPF-<SHA256> and pahole-<SHA256> prefixes. These are our own naming/cache keys even though CMake calculates them.

Toolchain edit: patch changes alter backend source/include paths and Ninja commands, or pahole's entire configure/build prefix. Existing outputs are bypassed rather than updated in place.

Smallest fix: stable retained paths and real patch/source dependencies. The draft removes hashes but must also fix F06. Git/LLVM-owned hashes and compiled SHA instructions are not this defect.

### F14 — Confirmed: extraction writes all units before discovering only one changed

Locations: extract_units.py:20-38,45-67; whole_kernel/batch_units.cpp:90-115,340-348,488-528,683-692.

Work: every linked-IR change extracts every listed module into src.staging. All selected functions are cloned, serialized/reparsed and written; Python compares every file and deletes equal staging copies.

One-file edit: final unchanged timestamps are preserved, but whole-image extraction CPU/I/O has already happened. Every shard opens a complete input module.

Smallest fix: module/TU-scoped extraction prerequisites and retained outputs; publish changed unit bytes without first writing a duplicate forest. Let make retain per-unit edges. A monolithic LTO source may still need a global read, not all-unit writes. No new hash cache.

### F15 — Confirmed: one plugin edit still launches the whole lower pipeline per unit

Locations: units.mk:18,40-41; lower_unit.py:58-81; committed run.py:604-625,663-719.

Work: every result depends on every compiler/*.so, including unused plugins such as asm-files.so. Invalidated units rerun both opt groups and codegen in new scratch; no retained stage edges or multi-unit compiler process exist.

Toolchain edit: every unit reruns all stages, including stages before the changed plugin. Intermediate equality cannot stop later work until the whole unit finishes; process count remains proportional to all units.

Smallest fix: actual per-stage tool prerequisites, retained stage outputs and batching of dirty units through the existing runner. Remove irrelevant plugin dependencies; no second compiler pipeline/cache.

### F16 — Confirmed: whole Native BTF invalidates all census packages

Locations: tree.mk:61-63,83-88; census.py:43-71,126-128,185-192,266-269; census_unit.cpp:285-290.

Reads/work: raw native.btf mtime is a tool/input for every package. Each stale package starts a new compiler process and reparses that BTF; codegen follows packaging, with byte comparison only afterwards.

One-file edit: unrelated BTF additions can repackage all units. Moving serialized IDs out of lowering can move all-unit cost into census unless actual consumed IDs/contracts are tracked. Some renumberings genuinely change most packages; that is different from an unrelated append.

Smallest fix: dependencies on consumed resolved facts, compiler-emitted depfiles, and batching dirty packages with one parsed Native type index. Retain the raw BTF extraction target, not its mtime as every package's complete dependency description.
### F17 — Confirmed: any KOperation binding change re-emits every pooled object

Locations: tree.mk:90-98; prepare_image_inputs.py:24-38,49-64; bind_koperations.py:21-35.

Reads/work: every bound.json depends on whole bindings.log. Every stale entry runs codegen on load.bc; even empty bindings re-emit because a pool namespace is supplied. Each per-entry CSV contains the whole binding table.

One-file edit: changing one descriptor/registration can re-emit every entry, including bodies that never use it. Bound-object comparison happens only after the work.

Smallest fix: per-entry prerequisites containing only descriptors its retained IR uses, written only when changed. Reuse the existing bound record and compiler dependency discovery; no new content cache.

### F18 — Confirmed: fresh boot always rebuilds the AOT link and helper executable

Locations: tree.mk:131-134; tools/eval/measure.py:842-859; build.py:264-274,313-332; btf.py:13-21,32-40.

Work: new raw directory makes measure always invoke link. Link compiles btf_ids.c unconditionally, installs decoder, deletes/relinks vmlinux.o, scans every export for BTF IDs, scans the Native for layout, copies full images, then boots.

One-unit/no-op consequence: a fresh observation cannot reuse a current AOT image. Smallest fix: ordinary AOT image targets with Native, actual objects/pools, manifest, BTF and linker tools as prerequisites; boot remains phony and depends on those images. Make btf-ids a retained tool target. Fresh trial means guest work, not forced helper compilation/image rebuilding.

### F19 — Confirmed: one toolchain alternates between two kernel SDK paths

Locations: toolchain/__init__.py:33-52,67-70; build.py:188-189,231-232,273; lower_unit.py:103-111; build_export.py:13-17; toolchain/tool.cmake:24; toolchain/targets.cmake:9-22,38-41,59.

Reads/work: Native/lowering default to ROOT/kernel (shared symlink). Exporter/decoder explicitly use T/kernel. Both configure the same checkout-owned toolchain directory. Include paths, libbpf producer and decoder source paths change Ninja commands even with equal headers.

Edit consequence: alternating phases can cause avoidable rebuild/reconfigure churn and mix shared headers newer than the Native cohort. Smallest fix: consistently pass retained T/kernel to every consumer. af731ea9a4's per-checkout HOME fixes competing source roots, not these two SDK identities inside one tree.

### F20 — Confirmed: equal semantic metadata is still rewritten/touched throughout the graph

Locations: tree.mk:69-88,95-98,114-127; census.py:94-97,246-263,286,294; link.py:26-43; prepare_image_inputs.py:56-58; runtime/link/image.py:330-358,375-412; prepare.py:63-66; capture_sites.py:36-38,53.

Writes: symbol/role logs unconditional mv; callable file touched after compare; census provider maps/entries/CSV overwritten; pools rewrites entries/pools; image preparation recreates aliases and plan/functions/operations/files; export preparation rewrites JSON/TSV plans; captures rewrites manifest. Top recipes touch preparation, pools, joined export manifest and recipe even when equal.

One-file edit: Native timestamp propagation wakes aggregate census/pools/A/captures/recipe despite equal semantic data. Inner per-entry reuse helps but still scans whole directories and rewrites metadata.

Smallest fix: compare-and-replace semantic outputs, with separate checked-input stamps where needed. Downstream targets depend on actual data, not unconditional completion touches. Simply removing touch can cause endless rechecking when a target remains older (F21).

### F21 — Confirmed: equal extraction outputs can remain older than prerequisites forever

Locations: tree.mk:61-63,90-93; runtime/link/image.py:339-352; lower_unit.py:86-90; census.py:53,64-71.

Behavior: equal native.btf/bindings.log preserve old mtimes while native.vmlinux stays newer, so every later make invocation reruns their extraction. Conversely a changed object rewrites its frame table even when frame bytes match. Lower's result touch solves scheduling at the cost of timestamp churn, while collection tries to preserve semantic data.

One-file edit: repeated full BTF/KOperation extraction on subsequent commands, or equal frame tables waking A. Smallest fix: separate successful-input-check stamps from semantic outputs; preserve equal frame bytes and declare frame-reader dependencies. Ordinary make stamps/depfiles suffice.

### F22 — Confirmed: target representatives omit their multiple output files

Locations: units.mk:36-44; tree.mk:45,66,83,95,106,117-127; census.py:55-72,152-169; prepare_image_inputs.py:26-30; committed census_export.py:86-104.

Reads/existence: make represents stages with index/result/CSV/pools/manifest/stamp files. Side effects include unit BC, load/program/bound/constants objects, entries/guest plans, frames, inventory TSV and batch CSVs. bound.json checks bound.o but not recorded constants.o; census/batch reuse likewise omit some outputs. Missing inputs are filtered by wildcard or if-exists.

Edit/resume consequence: absent/newly required outputs can remain absent while the representative says current; no rule regenerates them. Smallest fix: grouped targets or generated output/dependency lists; per-entry reuse must validate outputs it returns. Do not hide required paths behind wildcard/exists filtering.

### F23 — Confirmed: a removed constant pool can retain its previous sidecar mapping

Locations: prepare_image_inputs.py:26-45; constant_pools.py:24-28,69-72.

Writes: present=false omits constant_pool from result, but merging {**entry, **result} retains a previous entry's constant_pool. Old constants.o remains and regenerated pools.json includes the obsolete field.

One-file edit: removing a constant can leave obsolete data in export/link. A complete census rewrite may mask this; a pools-only refresh can read its own previous entries.json and expose it.

Smallest fix: remove inherited constant_pool from the new entry, adding it only when currently produced. Declare sidecar absence as an output transition; do not wipe preparation.

### F24 — Confirmed dependency omission: A does not track actual pool sidecar bytes

Locations: committed census_export.py:80-104; export.py:186-195; reemit.py:23-28.

Reads/reuse: batch checks pool-mapping JSON, not the pool files in its values. Collection hard-links/copies constants.o. Atomic replacement by the producer leaves the retained old inode.

Edit consequence: same-path sidecar changes can be missed when object/frame/mapping/Native inputs stay current. Ordinary kernel edits often mask this by changing other inputs; a pool-tool-only correction need not.

Smallest fix: actual pool-file prerequisites for host collection/link; refresh pins after replacement. Host-only data changes need recollection, not necessarily guest verification. Draft A adds pool mtimes but should keep this distinction.

### F25 — Confirmed: removed batches remain in measurement's evidence inputs

Locations: census_export.py:140-146,157-182,204; tree.py:125-130; measure.py:791-795.

Reads: A joins current groups, but recipe globs all export/batch-*/objects/functions.csv, including preserved historical batches.

One-file edit: removing the last unit in a batch can leave its old verdict CSV in current B evidence despite absence from the current joined manifest. Smallest fix: derive evidence membership from the active plan/batch list, not the entire output directory. Historical directories need not be deleted.

### F26 — Confirmed: clock-dependent load failures are cached as made A outcomes

Locations: runtime/aot/image_export.c:90,148-167,235-253; committed census_export.py:86-99,160-180; tree.mk:110-115.

Reads/writes: monotonic time, process CPU and contention determine stopped-worker pipeline_bug results. Partial manifest plus failures.json qualifies as recorded despite nonzero exit; top recipe accepts an existing manifest and touches it.

Consequence: a transient stall can become a persistent native omission until another input changes. A repeated request reuses a load/clock-dependent observation rather than finishing the target.

Smallest fix: preserve partial successful objects for B, but keep orchestration failures out of date; distinguish them from reproducible compiler/verifier/JIT decisions using existing result/stamp behavior. No new retry scheduler or output deletion.

### F27 — Confirmed: Python set order can alter final section order

Locations: replace.py:184,190-207; elf.py:154-169; link.py:122,178.

Writes: selected becomes a set; iterating it determines insertion order of groups by original section. groups.items() appends new sections in that order. Sorting bodies within each group does not sort groups; ELF writer preserves indices.

One-file/no-op consequence: with replacements in multiple shared Native text sections, equal inputs in different Python processes can produce different section/symbol ordering and image bytes/addresses. Triggering that case in this rung was not tested.

Smallest fix: sort selected names and section groups. Do not introduce a process hash-seed build setting as a substitute.

### F28 — Confirmed: recipe inputs and recorded source state do not match the retained build contract

Locations: tree.mk:125-127; tree.py:103-139.

Reads: rung workload JSON, rung/jobs, module list, export failure receipt, globbed CSVs, ROOT/shared-kernel Git state, block-file existence. Make knows only bound-manifest and inventory stamp. No rung flag is passed, so recipe defaults to rung1.

Edit consequence: workload/rung settings can stay stale; another rung can receive rung1 recipe. Git state can describe edits made after sync rather than T/kernel actually built. Unrelated dirty state also churns source-state metadata.

Smallest fix: explicit selected workload/rung/module/active-batch/receipt prerequisites, pass rung through make, use the existing sync record for built kernel identity and pinned checkout revision for pipeline. Keep volatile status in observation metadata.

### F29 — Confirmed: old queue/measurement entrypoints still select cold per-job builds and remove outputs

Locations: tools/jobs/__init__.py:98-140; __main__.py:25-41; committed rung.py:128-148; measure.py:524-540,684-686,1058-1068; toolchain/__init__.py:14-18.

Writes: non-command jobs add home/job-N/work by default; measure --rung still enters that route. rung submission still defines SHA256 request/snapshot keys. prepare_ladder can call retire_build_outputs to remove configured build directories. New snapshot roots now also select new per-checkout toolchain homes.

Edit consequence: older documented commands can allocate cold build/tool directories or retire reusable output despite the persistent-tree rule. This is an alternate route, not a claim that the audited tree job used it.

Smallest fix: route those commands to the SAME configuration-owned T and make targets; retain build outputs. Per-job raw observations may remain. Remove private work defaults, retirement and project hash identities.

### F30 — Confirmed cost; suspected race: repeated whole-source CMake capture, installation outside lock

Locations: toolchain/__init__.py:33-70,73-89,97-114; targets.cmake:48-58; tool.cmake:4-8; lower_unit.py:109-111.

Work: mutable roots rerun CMake for each path/install call. Configure recursively discovers/COPYONLY-compares tools/runtime/tests sources. Lower builds many targets together, then separately installs six more; Native/final link add calls. Whole-source scans recur after one small edit.

Suspected race: individual install releases configured's build lock after path() and before copying that shared binary. Bulk CLI installation copies while locked. Another same-home build/configuration could replace it in the gap. Per-checkout HOME reduces exposure; no competing writer at that instant was observed.

Smallest fix: configure/build/install the requested target set together under the existing lock; extend lock through individual installation. Let normal dependencies refresh source captures. No new lock service/tree.

### F31 — Confirmed conditional hazard: changed copied bytes can receive an old timestamp

Locations: build.py:64-70,108-120,138-140; toolchain/__init__.py:106-114.

Behavior: _refresh treats same-size older/equal-mtime sources as equal without comparing bytes. _install compares bytes correctly but copy2 preserves producer mtime when different.

Consequence: switching REV to a different retained older binary can change installed bytes while results look newer; adopting same-size older Native files can skip a required copy. Fresh forward compilation usually masks this. The helpers are confirmed; occurrence in this tree was not tested.

Smallest fix: preserve timestamp for equal bytes; give a replaced different-byte output a fresh change timestamp. Do not use size+mtime as equality during adoption/copy.

### F32 — Confirmed: residual captures/inventory/link/measurement work still scales with the whole image

Locations: capture_sites.py:14-38; tree.py:95-100; export.py:101-107,113-215; btf.py:13-21; link.py:56-70,75-92,122-183; replace.py:455-478,484-621; measure.py:779-784,845-849.

Work: captures reparses Native and relevant JIT objects, spawning per-function compiler calls when captures are missing. Inventory splits every module. Recollection rewrites every batch JIT object. Link reads every object for IDs, some again for new functions, and again for replacement; it merges all pools/rewrites full ELF. Each boot measurement repeats whole Native/final DWARF passes.

One-unit edit: aggregate O(image) work remains even with retained bodies. The old specific global Native function scan per entry IS fixed by link.py:131-140; this finding concerns repeated passes, not that removed quadratic loop.

Smallest fix: retained per-object/module captures, placement/BTF-name metadata and inventory targets; reuse a single parsed Native index. Final layout genuinely needs a whole-image link, but repeated preparatory scans do not require a new linker/cache.

## Additional precise instances and conditional observations

A1. **Confirmed indirect-module prerequisites missing:** units.mk:36 and tree.mk:117 list linked-ir.bc and source-modules.json but not every module file named in that JSON. Non-LTO module bytes can change at stable paths while the list and LTO module remain unchanged, skipping extraction/inventory. Add the listed module files as real prerequisites. build.py's usual rewrites can mask this; the graph omission remains.

A2. **Confirmed optional-membership hole:** FEATURES uses wildcard (units.mk:20). Deleting a feature file removes its edge instead of invalidating units, although run.environment then changes behavior. Existing lowered/engine wildcards and if-exists freshness lists similarly hide missing inputs. Represent meaningful presence/absence and input membership explicitly, with ordinary generated prerequisites.

A3. **Confirmed mode-only sync hole:** tree.py:35 records file mode, but rsync at :40 is -rlc, without preservation of existing permissions. A kernel-script executable-bit-only edit can update sync state without updating the retained script mode. Preserve executable modes in the existing sync, no second layer.

A4. **Confirmed namespace replay dependency missing:** build.py:138-140 uses only the native object's mtime to reuse renamed non-LTO IR. A changed namespace-private-bodies tool is not in that test. Add it to the rename target's prerequisites; do not recompile C just to rerun namespacing.

A5. **Confirmed frame-reader dependency missing:** runtime/link/image.py:342 regenerates a table only when its object is newer. A frames.py/ELF reader fix alone keeps old frames. Add reader code/tool prerequisites; preserve equal table bytes.

A6. **Confirmed diagnostic nondeterminism, not automatically a build bug:** committed run.py:253-256 gzip.open records wall-clock gzip metadata; lower_unit.py:58 random scratch paths appear in logged argv. export.py:249-282 gzip CSV/RC metadata, report timestamps, worker PIDs and timings vary. Do not use diagnostic bytes as build prerequisites or let incidental temp paths churn semantic error tables. Actual propagation of a particular error's random text is suspected, not reproduced. Runtime object packing already fixes gzip filename/mtime (runtime/link/image.py:279-282).

A7. **Confirmed absolute paths, context-dependent cost:** tree.py:125-135 serializes absolute input/tool/image paths; lower command logs do likewise. Stable T is fine. Fresh snapshot/tree names change these identities and compilation paths. Preserve the fixed configuration tree rather than adding path-rewriting/cache machinery.

A8. **Suspected conditional nondeterminism:** runtime/link/image.py:296,300,377-379 collects authority files in a set and chooses next(iter(...)). Current census normally supplies one authority; no current corruption is claimed. A mixed transaction can choose differing authorities nondeterministically. Carry the actual owning authority in the existing plan, not an arbitrary set member.

A9. **Suspected frozen configuration reuse hole:** toolchain/__init__.py:62-69 skips configure for a frozen root/build.ninja/equal archive, without comparing requested compiler, LLVM/BPF source and other options. Per-checkout HOME limits cross-root mixing. Same-root option changes still need ordinary CMake/make configuration prerequisites, not hash keys.

A10. **Confirmed queue-parent import caveat:** jobs/__init__.py:98-99 and submit :82-85 import tools.jobs.run from submission cwd before the child enters its pinned pipeline. Bare command submission stays mutable unless --commit or the command pins itself. Pinning the child does not pin already imported parent code. Invoke the existing wrapper from stable committed code; do not add a second runner.

A11. **Confirmed remaining own hashes outside persistent lowering's hot path:** committed run.py:83-85,215-250,319-350 contains digest/key/cache machinery; lower_unit.runner sets CACHE=None, so those cache branches are not used by this tree. tools/toolchain/source_keys.py:39-60,95 implements SHA256 token keys; rung.py:144-148 hashes requests/patches. Dirty copies were removing these. Existence is not evidence of a hot-path cache hit, but older entrypoints remain until committed removal/routing completes.
## Input/prerequisite ledger for every stage

Path notation: unless qualified, tree.mk, units.mk, tree.py, build.py, extract_units.py, lower_unit.py, census.py, prepare_image_inputs.py, census_export.py, export.py, capture_sites.py, ld.py, link.py, replace.py, bind_koperations.py and their aot helpers are under **tools/aot/**. run.py is **tools/eval/whole_image/run.py**; measure.py is **tools/eval/measure.py**; compiler headers/CPP paths above are under **tools/componentizer/**; toolchain and jobs are under **tools/**; pipeline_run.sh/tree_steps.sh are under **experiments/edit-loop/**. Longer explicit paths take precedence. This resolves every abbreviated file citation above.

Each subprocess also reads the executable selected by PATH and its loaded libraries. The following names come from source, not from printing any runtime environment. Clocks used only for observations are distinguished from semantic build inputs.

| Stage | Files, Native/image facts, checkout and tools actually read | Environment/clock/other inputs | What make knows; discrepancy |
|---|---|---|---|
| sync: tree.py:15-71 | Selected kernel checkout HEAD/diff/dirty/untracked files; previous sync.json; lstat mode/size/mtime/ctime; live content at copy time; git/rsync. | Filesystem timestamps; cwd/source path; PATH. | Phony only; mutable shared kernel is not pinned. Mode-only copy and race: F04/A3. |
| native: build.py:177-249, ld.py:22-60 | T/kernel and config; retained .config/.cmd/archives/object/IR/remarks; init-sections/source-declarations/LTO plugins; namespace tool; pahole wrapper and T/pahole; Kbuild, clang/LLVM, linker, objtool. link.json and link-mode marker. | Inherits build environment; PAHOLE_BINARY; AOTLINK_CONFIG; EBPFOS_NATIVE_SOURCE_TREE/BUILD_TREE. Code fixes SOURCE_DATE_EPOCH, KBUILD_BUILD_TIMESTAMP/USER/HOST/VERSION, so those clock/identity fields are stable. | Kbuild tracks ordinary C/header/command inputs. Outer target phony; plugin/LD Python/encoder edges missing, forced link-mode deletion: F03/F09/F12. |
| native source retention: build.py:73-167,230-246 | Every vmlinux.a member and producer .cmd; preopt bitcode/remarks; non-LTO source replay command/namespace tool; module paths/order. | Original recorded command/environment, filesystem times. | Runs inside every Native invocation, walking all producers. Non-LTO reuse checks object mtime, not namespace tool: A4. |
| features: tree.mk:45-49; sections/capture-features.sh | Native bzImage/vmlinux BTF; shared kernel bpftool/libbpf/UAPI; guest_features.c and .bpf.c; BusyBox/libs; gcc/clang/bpftool; QEMU/KVM; host CPU and actual guest feature state. | nproc, PATH; host CPU model; filesystem order/mtimes and gzip/cpio staging. | Stamp knows only two Native files. Capture code/tools/SDK/host CPU are not edges. A changed node/CPU with current artifacts does not trigger capture. Final TSV now has a stable header and is compared. Guest helpers are still compiled each capture (A12 below). |
| tools: lower tools + CMake/Ninja | Pipeline sources and transitive includes; tool.cmake/targets/CMakeLists; kernel UAPI/libbpf/decoder source; installed LLVM SDK; backend/pahole patches; compiler/BPF source options. | PATH; CMAKE_BUILD_PARALLEL_LEVEL; LLVM_BPF_SOURCE CLI default; compiler include/library settings; explicit ccache settings. | Ninja owns most C++ includes. Phony installation/configuration is broad; hashes and patch-update draft remain. SDK identity switches: F06/F13/F19/F30. |
| extract: units.mk:36-38; extract_units.py | ALL module paths in source-modules.json; units tool; previous ids.json and module order; source debug/type metadata. | os.cpu_count() shard count, PATH; runner.environment passed to extractor. Owned-types/field-range BTF analyses are gated by --prepare and are not used by this invocation. | Knows linked-ir.bc, listing JSON, units executable only. Non-LTO module bytes not standalone prerequisites: A1. All-unit staging: F14. |
| lower: lower_unit.py + run + passes | Unit .bc, opt-18, actual plugin set, bpf-codegen; Native BTF/ELF/DWARF/registrations; features; link.json and imported helper IR; optional Native-body override; Python implementations. | EBPFOS_TYPE_BTF; EBPFOS_NATIVE_IMAGE/BODY_IR if inherited; U_SECTION_FEATURES/EARLY; native source/build root mappings; other inherited pass settings; scratch path. | Only own source, wildcard .so, codegen and existing feature table. Missing image/helper/code/env/tool edges; coarse per-unit pipeline: F01/F02/F05/F15. |
| census: census.py + census_unit | compilation.json; root lowered/source units; actual provider closure and maps; Native ELF functions/private sections; native-callable symbols; native.btf (fallback native.o); optional field-authority.tsv; compiler/codegen/llvm-nm/objcopy and Python readers. | TMPDIR and inherited PATH/compiler settings. | Aggregate lists existing lowered files, Native/BTF/callable/compiler/codegen. Inner check tracks units/bindings/global BTF, not implementation/all outputs. Original source and authority changes are not standalone outer edges; other Native changes often mask them. F05/F16/F22. |
| pools: prepare_image_inputs + bind_koperations/constant_pools | entries.json; each load.bc and object; bindings.log; codegen/flags; pool extraction, frames and ELF helpers; namespace from unit folder; optional authority/native.json via image preparation. | TMPDIR/PATH/inherited compiler settings. | Knows preparation.csv, bindings.log, constant-names and codegen. With explicit codegen, names-tool is not used for the main preparation. Actual Python helpers/entry/IR/object data are missing outer edges. Inner record uses whole bindings: F17/F22/F23. |
| A plans: census_export | files.json/image.tsv and every mapped object/frame/authority file; pools mapping and actual sidecars; Native function/address index; batch settings; semantic helper code. | Resource availability/cgroup memory; CPU/batch/load/timeout options. | Outer target knows pools.json, exporter, two existing verifier/JIT archives, native.o, export/census_export/jit.py. Inner batch check is a second dependency system, missing sidecar content and filtering absent inputs. F10/F11/F24. |
| A guest and collection: export + image_export | Planned guest files; actual boot image; exporter/shared loader; guest BTF/registrations/verifier/JIT/helpers; Native symbol/placement index; config; pool sidecars; QEMU/BusyBox/transport; sections/diagnostics/ELF helpers. | TMPDIR; cgroup/host memory; actual CPUs; monotonic/CPU clocks, contention and worker progress. | Committed reuse depends on whole bzImage, while draft under-specifies engine dependencies. Transient clock-dependent faults can be cached. F07/F10/F26. |
| captures: capture_sites.py | Native runtime patch metadata; A manifest and all named JIT objects; preparation.csv and corresponding source.bc; census compiler; runtime_sites/ELF implementation. | PATH; no direct semantic clock read found. | Knows manifest, native.o and compiler only. Prepared-source/JIT/helper changes at same paths are not independent prerequisites; upstream touches currently mask some omissions. F05/F20/F22/F32. |
| inventory: tree.py:95-100 | Every source module and split tool. | PATH/module order. | Stamp lists listing JSON/linked-ir/split, omitting non-LTO modules and actual generated TSV outputs. A1/F22. |
| recipe: tree.py:103-139 | Rung workload JSON; selected rung/jobs; module list; actual active batch CSVs/failure receipt; Git state; block-file existence and absolute input paths. | Git/cwd; no direct timestamp generation here, but dirty status is volatile. | Knows bound-manifest and inventory stamp. Rung defaults to 1, workload/settings absent, glob includes retired batches, provenance can follow unsynced shared kernel. F25/F28. |
| link: measure/build/ld/link/replace | native.o; all manifest JIT/data objects; Native/final BTF; config; retained Kbuild .cmd/.lds/archives; btf-ids/decoder; linker/objtool/pahole; Python BTF/ELF/relocation/native-section helpers. | AOTLINK_CONFIG; PAHOLE_BINARY optional; retained KCFLAGS file; fixed build metadata; PATH/inherited settings. | No ordinary top AOT image target. Fresh measure forces link and deletes vmlinux.o. -o deliberately suppresses retained Kbuild inputs, so the supplied graph needs explicit edges. F12/F18. |
| boot/measure | Both images; workloads/commands/files/virtio disk; QEMU/KVM/BusyBox; boot config; inventory/compiler/verdict CSVs; full DWARF; docs/implementation.md; receipt/reporting code. | Wall/monotonic clocks; KVM_EXPORT_TRANSPORT; optional EBPFOS_FUNCTION_EVENTS. | Boot is correctly a fresh observation but coupled to forced linking/global DWARF scans. Resume compares command equality, not changed in-place inputs; it must not substitute for make image currency. F18/F32. |
| jobs/pinning | JSON request/command/cwd/REV; snapshot metadata or shared wrapper implementation; memory/disk availability; retained tree lock; pinned child script. | Inherited process environment, TMPDIR scratch, resource readings, time-based request/raw names. | Child pinning protects pipeline code only. Parent wrapper imports before pin; default per-job work/old retirement routes remain. F04/F29/A10. |

### Behavior-affecting pass variables and side reads

The source/include-closure scan read 306 files for extraction/census/main lowering/codegen seeds, and 304 for all run.PLUGINS seeds (sets overlap). This was source inspection, not compiler execution or an environment dump. Important consumers were opened at the cited lines; an include containing an unused function is not automatically claimed as an executed dependency.

- run.environment explicitly sets EBPFOS_TYPE_BTF; derives EBPFOS_NATIVE_SOURCE_TREE/BUILD_TREE from link.json; chooses EBPFOS_ASM_FILES_FEATURES if present. It clears Native-set/inline/registry and static-call/P_X86_TABLE settings on the tree path, but inherits most other variables.
- U_SECTION_FEATURES and U_SECTION_EARLY are actually consumed by sections/pass.cpp:160-177,410-415. They are not the same variable as EBPFOS_ASM_FILES_FEATURES consumed by plan/x86_ir_pass.cpp:1158-1161. Changing a same-path auxiliary table or inherited switch is invisible to current make rules. Pass the intended feature facts consistently as ordinary configuration/file prerequisites.
- EBPFOS_NATIVE_IMAGE changes storage binding (native_set/kernel_global_storage_pass.cpp:18-23); EBPFOS_NATIVE_BODY_IR changes helper import (component_link/native_readonly_bodies.h:208-214). Both survive the generic environment-copy path.
- P_X86_ROOTS affects lowering selection (plan/x86_ir_pass.cpp:274). P_X86_KOP_<operation>_BTF_ID is a standalone-diagnostic fallback when no module descriptor table exists (plan/koperation_binding.h:23-28), not a claim that it overrides a present authoritative table.
- P_X86_KOP_DATA_OUT, P_X86_KOP_CANDIDATES, P_X86_RECORD, P_X86_READY_RECORD, P_X86_BUG_RECORD, P_X86_INLINE_MC_REPORT and EBPFOS_KOP_OUTPUT provide diagnostic/side-output paths in the called compiler code. Do not add all diagnostic destinations to semantic rebuild inputs; do ensure no live shared output path contaminates another run.
- EBPFOS_NATIVE_SET/INLINE_IR/REGISTRY/SOURCE_ELF are relevant to optional Native-set paths; normal tree runner sets NATIVE_SET=None and clears several inherited Native-set variables. Their presence in headers is not evidence all those paths execute here.
- owned_types.h:45-50 and field_ranges.h:310-313 can read EBPFOS_TYPE_BTF when analysis runs; batch_units invokes those analyses only under --prepare (:350-353). This audit does not falsely assign those reads to normal extraction.
- debug_linkage.h:18-46 maps /ebpfos/source and /ebpfos/build with Native source/build variables. Its consumers can resolve files/identities through those roots. Absolute path movement is avoided by stable T, not by a new project key.

A12. **Confirmed avoidable feature-helper work:** sections/capture-features.sh:14-23 dumps vmlinux.h and recompiles guest BPF and userspace helper on every capture, even when helper/source/header bytes are unchanged; :79-81 deletes generated header/rootfs/initramfs staging. Ephemeral guest staging can be disposable, but retained compiled helpers should have normal make prerequisites. Preserve a compare-written BTF-derived header and helper targets depending on actual source/SDK inputs. The required new capture is an observation and need not imply rebuilding unchanged helper binaries.

## Existing fixes and evidence that should not be mistaken for new defects

- Feature TSV header is now stable (sections/capture-features.sh:73-77); its image hash is gone, and tree publication compares table bytes.
- Extraction stabilizes metadata serialization and retains equal final unit files. Lowering retains equal lowered/object bytes. F14/F15 concern work performed before those cutoffs.
- btf/type_names.h:88-127 and census_unit.cpp:122,163 convert/rebind selected pointee/access numbers. F01/F02 concern other actual image/provider reads, not absence of that fix.
- Bound/pool objects are compared before replacement. Frames avoid regeneration if their object is unchanged. F20/F21/A5 identify narrower remaining propagation/implementation issues.
- Stable module_number object names and numbered batches prevent insertion of one unit from renumbering all later tree batches (runtime/link/image.py:313-320; census_export.py:140-146).
- link.py:131-140 builds its Native section index once; replace.py builds Native symbol indexes once. The old specific whole-Native scan per entry has been removed. F32 is residual repeated full passes.
- pipeline_run pins child Python/shell code under the existing tree lock; af731ea9a4 separates toolchain homes by checkout. Remaining shared-kernel/parent-wrapper reads are scoped in F04/A10.
- Runtime C export joins worker CSV fragments in object-index order (runtime/aot/image_export.c:275-278). Parallel completion alone is not a nondeterministic plan defect.
- No new own hash was found in inspected runtime/link/image.py or the current feature-table publication. Committed CMake/old runner/source-key/rung paths still have the specific own hashes listed above. Kernel SHA instruction implementations and LLVM/Git-owned identities are outside that prohibition.

## Repair priorities; no repair executed

1. Close wrong-image inputs and pending-draft hazards first: F01-F09, then explicit side outputs/data/evidence membership in F22-F25/F28.
2. Preserve Native link reuse and separate image currency from fresh boot observations (F12/F18); connect the final make target to the real stage graph (F08).
3. Finish safe per-object A reuse (F10/F11), narrow consumed BTF/binding facts (F16/F17), and eliminate all-unit extraction staging and coarse process-per-unit work (F14/F15).
4. Use byte-preserving semantic outputs plus checked-input stamps, consistent retained SDK paths, deterministic ordering, and normal depfiles. Route old commands into the same tree, not another builder/cache.

Static audit cannot establish that all of these costs fit three minutes after repair. Later acceptance needs an actual one-file kernel edit and toolchain edit through the preserved tree with the real changed image booted. A dry-run, running process or current-looking receipt is not that evidence.

## 中文摘要

最严重的剩余问题是实际输入与 make 图仍不一致：lowering 还读 Native BTF、ELF 和其他函数 IR，却缺少相应依赖；固定路径的 Native 插件和 pahole 更新也可能不生效。流水线代码虽然固定，kernel/SDK 仍能读共享工作区。

性能方面，已提交的 A 仍因整个 bzImage 更新而全批重载，一个对象变化也会重载所在的 2,048 项批次。Native/AOT 反复覆盖、删除同一个 vmlinux.o，提取仍先写出全部单元，BTF/KOperation 总表变化仍能触发全量 census/重发射，boot 还绑定强制重链。

正在修改的草稿尤其要防止两类倒退：去掉哈希目录后补丁只在目录不存在时应用，会留下旧工具；新的 A 复用对 trusted 等结果忽略 JIT/引擎变化，可能保留错误机器码。本次只读定位，未改代码、未提交、未构建、未启动任务或来宾。
