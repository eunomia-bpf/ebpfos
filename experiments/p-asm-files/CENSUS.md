# Configured-image functions without IR bodies

Read-only C++ rerun, 2026-10-20, canonical BusyBox `20261006-2d3e88d9f`,
Linux `2d3e88d9f`, LLVM 18.1.3. **497 missing IR bodies; 13,767 original IR
functions reach at least one.** These are structural dependencies, not
admission or execution results. Overlapping per-body counts cannot be added.

The [497-row ranked CSV](census-20261020.csv) records every name, source
candidate, size, direct C signature/calling convention, original inline caller
constraints, alternatives/exception/jump records and MC opcode histogram.
Full blocked-root lists and caller observations are in
`results/p-asm-refresh-20261020/census.json.gz`; commands, compiler logs,
object/source list and the graph-recovery control are in the same directory.
No guest ran for this census. The control passes and compares recovered and
saved graphs, including a call through an IR alias and a separate inline call.
Its initial test incorrectly used a relocatable object as the linked image;
the corrected linked ELF fixture passes.

The old raw M2 graph archive is absent. `asm_file_census.cpp --from-ir`
reconstructs M2's direct graph from the unchanged canonical IR: calls through
pointer casts/IR aliases resolve to their definitions; intrinsics and inline
assembly do not become ordinary call edges. Image membership joins the
retained missing-name catalog to definitions with exact saved linker-map
extents. This reproduces 21,462 image names, 20,965 definitions and the original
13,767-root union. The original MC dependency decoder records named inline
transfers and constraints separately, retaining partial-parse/template flags.
Neither an assembly label nor an unbound constraint supplies a guessed ABI.

Code bytes come from the original compressed `image.bzImage`, streamed to the
C++ reader without copying the image. The mutable canonical `vmlinux` is not
used. All 496 sized extents decode completely; `ftrace_ops_list_func` has no
sized extent. The 29 retained assembled objects confirm 66 source functions
by exact extent and every non-relocation byte. Module-assembly reconstruction
previously supplied three more matches; those temporary objects are absent,
so this rerun keeps those sources unconfirmed. It still recognizes 47 weak
aliases with matching image extents and two explicit IR aliases. None earns
an admission from this census.

The 374 `__SCT__*` names stay in the denominator and CSV. The design compiles
them as typed mutable bindings, so their trampoline bytes do not belong to
the assembly implementation worklist. The following ranks the largest other
bodies. All opcode counts describe pre-boot image extents, including padding;
configured alternatives are selected by the lifter, not this histogram.

| Function | Closures blocked | Bytes | Source | Section requirements |
| --- | ---: | ---: | --- | --- |
| `copy_mc_enhanced_fast_string` | 8,643 | 15 | `arch/x86/lib/copy_mc_64.S` | Exception table, full count-register input |
| `__switch_to_asm` | 8,639 | 70 | `arch/x86/entry/entry_64.S` | Alternatives, P7 task/stack context |
| `blake2s_compress_avx512` | 355 | 368 | `lib/crypto/x86/blake2s-core.S` | Ordinary computation |
| `blake2s_compress_ssse3` | 355 | 576 | `lib/crypto/x86/blake2s-core.S` | Ordinary computation |
| `asm_load_gs_index` | 81 | 28 | `arch/x86/entry/entry_64.S` | Alternatives, exception recovery, segment state |
| `ibt_selftest` | 9 | 9 | `arch/x86/kernel/ibt_selftest.S` | Code address/indirect transfer |
| `int3_selftest_asm` | 6 | 6 | Module assembly, source unconfirmed here | Typed breakpoint context |
| `copy_to_nontemporal` | 3 | 327 | `arch/x86/lib/copy_user_uncached_64.S` | Exception table, streaming stores/fence |
| `csum_partial_copy_generic` | 3 | 467 | `arch/x86/lib/csum-copy_64.S` | Exception table, prefetch |
| `rdmsr_safe_regs`, `wrmsr_safe_regs` | 2 each | 78 each | `arch/x86/lib/msr-reg.S` | Exception table, MSR KOperations |

The configured jump table is empty. Section fields use Linux's packed
14-byte alternatives, 12-byte exception entries and 16-byte jump entries,
with addresses relative to each field. Source candidates that disagree remain
explicit in the CSV. Entry, interrupt, user-return and context-switch code
retain their P7/P8 context obligations; this census invents no replacement
entry protocol or new KOperation.

Earlier attribution and measurements remain in the
[technical record](../../archive/history/2026-10-10-p-asm-files-rounds.md#census).
Current whole-image admission belongs to WK; its later native-boundary loads
are not measurements of all-eBPF source closure.
