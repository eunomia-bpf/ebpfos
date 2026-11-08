# Native unwind records prevented standard BPF ELF linking

RT's two separately emitted BPF input objects loaded with libbpf, but their
first standard static link failed: `relocation against STT_SECTION in
non-exec section is not supported!`. The relocation was in `.rel.eh_frame`.
Raw `results/rt-direct-link-20261012-01/` retains the objects, disassembly
and link command; no KVM run occurred in that attempt.

The original x86 frontend's `uwtable` attributes survived the LLVM target
conversion. They made the BPF backend emit native unwind descriptions.
Libbpf skips those sections when loading an individual object, so earlier
loading success did not establish suitability for static ELF linking.
These records describe neither BPF execution nor its kernel JIT frames.

The final `ebpfos-component-elf` pass removes the unwind-table attribute on
BPF targets, before ELF emission. It retains executable source instructions,
types, argument/effect annotations and debug scopes. It also pairs BTF
function names with the actual ELF symbols, as the ordinary linker requires.
No bytecode, verifier rule, source exception path or instruction budget is
rewritten. LLVM 18/C++17 lacks `std::string::starts_with`; the initial repair's
host compile failure is retained in run `-02`, then fixed with `rfind`.

[The analysis and extract](../archive/experiments/rt-component-runtime/direct-analysis.md)
record subsequent successful linking, full verifier closure admission and
16,384 state/return comparisons against Linux in separate KVM guests.
Static publication copies callee bodies into each caller program's JIT
closure. It supplies no independently loaded call target or dynamic update
mechanism; affected callers still need replacement together.

The [October 14 inode/deletion group](../archive/experiments/rt-component-runtime/dentry-group-analysis.md)
recurs with compiler-generated helpers that lack `nounwind`. Removing `uwtable`
alone leaves native `.eh_frame`/`.debug_frame` records, and ordinary static ELF
linking refuses again. BPF preparation now applies the target's no-exception
unwind contract while refusing actual personality/EH instructions. Both observed
provider/entry executable sections remain unchanged, as do five entire preceding
placement ELF objects on re-emission. Host controls reproduce the old link stop,
link after preparation and reject an actual exception path; final native/eBPF
KVM then passes the new group. Source execution, BTF contracts and budgets remain
checked; no executable bytecode is stripped or rewritten.
