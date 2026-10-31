# Private inline helpers stay inside Source holders

## Question

Can the Source compiler preserve a private helper's required inline context, then publish the complete requested holders through actual C entries and table fields with rollback?

## Setup

The existing Source compiler, extractor, packager, modified upstream LLVM BPF backend, image loader and `constant_results` KVM function check are used. The guest is AOTDEMO's prepared mapping image, Linux 7.1.8+ #5 built at 19:49:20 UTC on 2026-10-31. The actual LTO module and its configured unoptimized Original/Source inputs use that guest's headers and BTF. The changed getter returns its argument plus 300, where Native returned its argument. The fixture constructor is also requested so its file-operations holder exercises real inline allocation helpers from the configured Linux headers. Holder selection and field discovery remain automatic; no method list is adopted by an owner.

The analysis ELF conversion originally localized hidden globals that were global in the actual module. Standard LLVM objcopy restores only the actual module's global bindings before discovery; private definitions remain private. This changes analysis metadata, not the loaded module or its instructions. The actual LTO module is retained, and all requested final entries have discovered text or table bindings. The earlier apparent global-entry loss does not establish a Native LTO ABI limitation.

The compiler runs the existing CPU/KOperation binding, assembly and storage passes, with ordinary LLVM O2 in the configured storage stage. The actual Source function is the program entry; there is no retained context-entry producer or added entry adapter. Commands and exact reusable tool paths are in `config.json`; raw inputs and receipts are under `results/autobind-l9/direct-holders/`.

## Change

The extractor previously changed every Source definition from `always_inline` to `noinline`. A constant-only Linux allocation helper then became an independent unconstrained body, reaching its `__compiletime_assert` declaration. The real BPF backend refused the component. Ordinary O2 did not repair the discarded Source requirement.

The existing extractor now retains `always_inline` for private members. The existing packager still uses LLVM's always-inliner, then removes unused private inline bodies whose instructions already reside in their holders. It also accepts bodies that LLVM itself deleted after inlining. Entry functions and address-observed bodies remain. Ordinary members retain their prior behavior. Logical Source membership is preserved even when the inline helper needs no emitted standalone body. No function is screened out of compilation, and no unsupported address-observed body is silently discarded.

Expanding the constructor holder exposed an execution-receipt gap: a callable published through a table field was recorded as having no publication because it lacked a text target. The existing receipt now recognizes its participation in a prepared table and records the actual transaction outcome. A load with no binding still has no publication evidence. No kernel call-path operation or new report tool is added.

## Results

| Check | Result |
|---|---|
| Previous extractor and packager, using the final configured inputs, selection and backend | Actual backend refusal, exit 8, at `__compiletime_assert_276`: unexpected size in `kmalloc_index()`. The partial update is not prepared. |
| Focused Source host controls | Pass. Private inline helper code remains in its holders; an unused standalone helper carrying a compile-time error disappears. Address-observed inline bodies and inline entries remain. Real missing Source bodies still stop a partial update. |
| Table publication receipt controls | Pass. A prepared table field reports successful publication/restoration; an unbound load does not acquire that evidence. |
| Final matching LTO KVM | Pass. Complete requested getter and constructor holders compile, load, publish and restore through code and table mappings. The Source entry programs run directly. Values are 337/49 while selected and 37/49 after rollback. Original table addresses, native entry bytes and observed mapping controls pass. Module unload succeeds. |
| Per-copy publication | Every prepared member/caller/program pair matches its actual receipt. Every requested final copy records publication and restoration, including table-only constructor/release callables. |

Normal verification rejects the allocation/release and ioctl paths for their actual incomplete memory contracts or typed accesses; they load in the trusted tier. The scalar getter verifies. Native allocation and diagnostic imports remain Native boundaries. Inlining does not establish an independent global proof for a constant-only helper; its instructions are checked or trusted in the actual holder.

Earlier failed runs are retained. They include a stale timestamp reusing the previous fixture, a KOperation ID from the older guest, old native table coordinates, analysis-ELF symbol localization, and an expected sibling-method value from a different holder selection. None is relabelled as a passing execution. The final comparison uses matching configured Source, actual module binding and execution-image BTF, and the final KVM uses the final compiler snapshot.

## Limits

This proves the generic private `always_inline` class and the supplied complete holder update, not all source inline hints or all kernel closures. Referenced inline bodies that still need a standalone entry continue to reach the real backend and JIT. The requested constructor holder is a fixture using real Linux inline allocation helpers; this is not a complete eBPF allocator translation or a claim that all imported Linux functions are compiled. No kernel coverage or performance measurement was run. Earlier real ext4/socket/scheduler/container and work-constructor experiments remain separate. Reused deferred-origin inheritance, mutable holder coherence and precise graph retirement remain open; L9 is not finished.

## Conclusion

Private always-inline functions need their real caller context, not forced standalone emission. Preserving the Source attribute and letting LLVM remove unused inline bodies makes the configured allocation holder compile. The actual requested Source holders then publish through direct entries and table fields, with rollback and no owner handoff, added padding or runtime dispatch checks.
