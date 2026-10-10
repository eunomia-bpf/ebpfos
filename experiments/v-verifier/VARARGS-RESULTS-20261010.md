# Variadic calls with pointer results

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Preserve pointer results and logical source prototypes while lowering SysV integer/pointer variadic argument storage. | WK delta pending; no new Linux admission claimed. Two core callers, `nbcon_kthread_create` and `logfc`, now compile through WK's normal stages and required assembly checks; both previously failed at argument codegen. | 4,096 separate native/eBPF KVM pairs, zero differences across six output words; 4,096 distinct results. Scalar control body independently verified, 344 instructions processed. Compiled exports configure inputs and observe return nullness and scalar argument effects; returned-object reads and arbitrary pointer identity remain unproved. |

[CSV extract](VARARGS-RESULTS-20261010.csv). Raw:
`results/v-varargs-results-20261010/`, archived as
`results/v-varargs-results-20261010.tar.gz`. Only the two touched callers ran
through WK's compiler stages (`linux-final-commands.json`); no Linux load loop
or whole-image round. Three source prototypes were inspected during selection.
The completed WK table still predates the scalar regression fix; no new
V-owned regression has been measured since it.

Host checks include 1,032 pointer-result comparisons and existing integer,
pointer-slot, copy-width, lifetime, unsupported-profile and linking controls.
The first host repeat check compared serialized bitcode rather than identical
IR; the corrected check passes. The first guest loaded but requested an
incorrect BTF name and executed zero eBPF cases (`generic/`). Initial scoped
commands omitted WK's environment and failed before assembly; corrected
commands and environment are retained. LLVM 18.1.3/BPF v3, stock limits and
rules unchanged. Native canonical Linux and test-run-enabled Linux 7.1.8 #108
boot separately; image and compiler hashes are in the CSV. Pointer-provenance
and per-CPU work remain outside this change.
