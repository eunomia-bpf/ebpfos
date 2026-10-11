# Assembly in memory-call ABI lowering

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Allow ordinary LLVM inlining of bound wide-memory helpers containing assembly. Preserve the assembly, source scopes and original interface; normal MC lowering and incoming-state checks still apply. | Pending WK's next containing run. Scoped core `update_iter` compiles; no Linux load claimed. | 8,192 separate native/eBPF KVM pairs, zero differences across five cells and the return; three globals independently safe, 158 instructions processed. |

WK `052645Z` rejects `update_iter` at the five-pointer `ftrace_mod_get_kallsym` call. A matching frozen compiler pair reproduces that error and emits the candidate caller. All four helper assembly calls survive inlining. Twenty host controls retain source effects, write declarations, interfaces, unknown assembly, binding exclusions and recursion checks. The affected perf caller still fails the linked scalar C register ABI check; it gets no compilation or admission credit. No pointer/write contract, per-CPU rule or verifier limit changes.

The existing generic memory control includes two compiler barriers between volatile aliased-cell effects. Native Linux executes its original helper separately; the BPF path retains both barriers through preparation and the existing assembly lowering resolves them. LLVM 18.1.3, stock BPF Linux #108, four vCPUs, unchanged limits. This comparison does not execute kallsyms or measure concurrent ordering. The first diagnostic invocation omitted the binding pass's required BTF environment and failed before KVM; its logs remain.

WK remains the sole whole-image batch: its last complete run has 2,948 admissions, with the four earlier V regression repairs still admitted. Its 121 unsized `UNKNOWN` prototype notes remain unresolved; no extent is invented. Pointer-provenance work stays held.

[Key CSV](ASSEMBLY-MEMORY-ABI-20261011.csv), [paired observations](ASSEMBLY-MEMORY-ABI-20261011.cases.csv). Raw `results/v-memory-asm-abi-20261011/`, compressed as `results/v-memory-asm-abi-20261011.tar.gz`: matching compiler sources/binaries, frozen WK plugins, scoped stage logs, executed artifacts and guest/verifier output. Canonical inputs and images were read in place.
