# U: retained module assembly frontier, 2026-10-02

The P x86-IR 37-object source cut is unchanged: exact Clang 18.1.3 Kbuild
at `results/p-planner-20261001/build/`, with each root directory, `lib/`,
and `kernel/locking/` compiled in. After native registration records are
removed, Workstream U now inventories every retained LLVM module-assembly
section with executable (`x`) flags. The per-component tables and an
aggregate `module-assembly.tsv` are under
`results/u-imports-machine-ir-ref-37-20261002/`.

The aggregate has **240 machine-operation candidate sites**, 48 exact
assembly forms, across ten components. All are `.static_call.text`
sections. Of these, 73 defining symbols have a direct reference in the
remaining non-module IR; 167 have none detected. This is a conservative
reference label, not a whole-program reachability proof or permission to
delete a section. The table stores each defining symbol and its emitted
section assembly; it does not lower the forms or declare them safe
KOperations. Executable assembly remains in the BPF ELF. Inode's first
guest stop is `__traceiter_inode_set_ctime_to_ts` from a section with no
direct IR reference; it still causes a loader dependency. Directly
referenced forms are the first candidates for P's semantic analysis and
verifier-checked KOperation lowering.

The original import and codegen measurements remain 141/346 C imports
compiled in, 799 unbound cross-subsystem C edges, 26 unadmitted-state
closures, five codegen failures, and six BPF ELFs. No compiled export or
native donor was bound; the static edges are not runtime `D_L`. A fresh
four-vCPU KVM guest retried all six current ELFs: three missing external
BTF, one untyped entry, and two map-only loads with no recognized program.
**Zero programs reached the stock verifier; none executed or took over.**
Raw guest log: `results/u-imports-machine-ir-ref-kvm-20261002/guest.log`.
The guest used Linux `7.1.8-00193-g72237ebe70b9-dirty`, SHA-256 image
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`;
it is newer than P's IR snapshot, so layout parity was not re-established.
Arena compat supplies isolation, not verification.
