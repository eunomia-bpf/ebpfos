# Bind renamed native table storage

Question: can an automatically derived initialized-table holder bind its
original native storage when LLVM and the native linker retain different
symbol names, including a relocatable kernel module?

Setup: `generated_operations.bpf.c` supplies a static nested table and its
unpatchable methods. Its native property ELF uses an assembly label for the
table while preserving the C declaration. The shared component reader derives
the storage holder and matches its native name through the existing
`SourceStaticVariables` and `StaticDataIdentities` modules. It does not add
another debug reader. Source checksums and the existing DWARF 4 path fallback
receive focused host controls. The existing compiler packages the derived
holder; the actual guest module's split BTF supplies field layout and function
prototypes. Kernel, source flags and exact reusable input paths are recorded
in `config.json`.

The first KVM run fails before program loading: the older prepared encoder
omits the renamed table VAR. Building the existing shared static-storage patch
exposes a second, independently reproduced problem. DWFL relocates addresses
inside ET_REL sections, while ELF symbols retain section-relative values. The
encoder compared those coordinates directly and lost valid local allocations.
The focused baseline control retains the table for a linked ELF and loses it
for a relocatable ELF. The existing pahole patch now subtracts the relocated
section base for ET_REL before its original exact-allocation/alias checks.
There is no encoder implementation added alongside it.

The component reader now carries each resolved native table name into its
existing operations bindings. Recovery runs for discovered static tables and
supplies a name hint only. It grants no type, extent, ownership, lifetime or
verifier permission. Method compilation proceeds independently of discovery's
publication estimate. The existing loader resolves paths against provider BTF
and publishes through the existing per-view transaction. No kernel code,
ordinary call-path instructions, owner handoff or entry padding changed.

| Control | Result |
|---|---|
| Source declaration resolves renamed native table | Pass |
| DWARF 4 source-path recovery | Pass |
| Linked and relocatable native table VAR encoding | Pass |
| Exact storage aliases remain excluded | Pass |
| Encoding preserves allocated machine bytes | Pass |
| Normal verifier/JIT admits source table methods | Pass, verified eBPF |
| Selected table address remains original | Pass |
| Rule detach restores Native behavior | Pass |
| Missing and conflicting callback fields publish nothing | Pass |
| Guest module release | Pass |

The final real KVM output is under
`results/autobind-l9/renamed-table-final-kvm/`. The earlier failed guest output
is retained under `results/autobind-l9/renamed-table-kvm/`. A reader build first
used an unavailable JSON object API; that failed compilation is retained in
`native-table-reader-build.log`. It is not execution evidence. The PoC uses
the source compiler and upstream verifier/JIT; it does not substitute Native
callback bodies for the selected programs. No full `make test`, census or
coverage measurement ran.

Limits: this is a focused initialized-storage fixture. Ambiguous or unresolved
source allocations supply no new binding hint; runtime provider lookup and
compatibility still decide publication. The test kernel is the previously
prepared mapping/lease input, not every change at current kernel HEAD. Mutable
per-object decisions, complete callback reclamation and origin inheritance for
preinitialized deferred work remain open.

Conclusion: initialized storage holders now retain their actual native table
names through component discovery and module BTF. The existing per-view path
selects and rolls back the verified methods without owner cooperation. Full
L9 acceptance remains unfinished; L5 follows L9.
