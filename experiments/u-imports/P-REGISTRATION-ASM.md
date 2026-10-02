# U: native registration assembly cut, 2026-10-02

Input is P's 37 x86-IR codegen objects from the Clang 18.1.3 Kbuild at
`results/p-planner-20261001/build/`. The generated BPF closure now omits
native Linux registration records in `.export_symbol`, `.initcall*`,
`__tracepoints_ptrs`, and standalone `.discard.*` module-assembly sections.
It retains executable and unknown module assembly. In particular,
`.static_call.text` remains a machine-operation/KOperation boundary.
This changes no C function body, inline-assembly call, verifier rule, or
verifier budget.

The root-directory + `lib/` + `kernel/locking/` cut still compiles in
141/346 original import occurrences. Its static frontier remains 799
unbound cross-subsystem C edges (287 names), 179 generated-operation rows,
5,101 inline-assembly call sites, 398 linked C-state rows, and nine
`jiffies` linker-symbol rows. Outcomes remain 26 unadmitted writable-state
closures, five codegen failures, and six BPF ELFs. No compiled export or
native donor was bound; static edges are not measured runtime `D_L`.
Raw tables: `results/u-imports-registration-37-20261002/`.

The observed defect was loader-facing: native registration relocations
became false external-BTF imports. In the emitted inode ELF, undefined
symbols fell from 79 to four. The four left are `__traceiter_*` targets of
retained executable `.static_call.text` assembly; its first guest stop is
now `__traceiter_inode_set_ctime_to_ts`. The tracefs ELF went from two
undefined registration symbols (`tracefs_create_file`, `tracefs_init`) to
zero.

A real four-vCPU KVM guest retried all six ELFs. Three stop at missing
external BTF (`single_open`, `__traceiter_inode_set_ctime_to_ts`, and
`mm_get_unmapped_area`); one has an untyped `.text` entry; two load only
their arena map with no recognized program. **Zero programs reached the
stock verifier; none executed or took over.** Raw guest log:
`results/u-imports-registration-kvm-20261002/guest.log`. The boot image
is SHA-256 `0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`
(Linux `7.1.8-00193-g72237ebe70b9-dirty`), newer than P's IR; layout
parity was not re-established. Arena compat supplies isolation, not
verification.
