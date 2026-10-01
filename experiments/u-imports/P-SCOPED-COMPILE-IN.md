# U: source-directory compile-in cut, 2026-10-01

Input is P's 37 x86-IR codegen objects from the exact Clang 18.1.3 Kbuild
at `results/p-planner-20261001/build/`. This trial compiles reachable C
from each root source directory, `lib/`, and `kernel/locking/`. Calls to C
outside those source subtrees are recorded as **unbound** donor-dependent
edges. The cut is by source directory, never by hand-selected import name.
The `__SCT__` static-call trampoline family is classified as generated
machine operations. Provider IR uses LLVM global DCE from each imported
function root, retaining its reachable global definitions and internal
helpers. Raw per-object tables and failures are under
`results/u-imports-rootdir-staticcall-37-20261001/`.

| Measure across 37 objects | Count |
| --- | ---: |
| Original unresolved import occurrences | 346 |
| Original occurrences defined by scoped C compile-in | 139 |
| Original occurrences not defined in this cut | 207 |
| Further per-component provider-unit additions | 360 |
| Unbound cross-subsystem C unit-symbol edges | 754 (285 names, 89 provider objects, 32 components) |
| Inline-assembly call sites | 5,050 (168 forms) |
| Generated-operation frontier | 178 unit-symbol rows, 33 names |
| Other C function frontier | 787 rows, 294 names |
| C state frontier | 373 rows, 71 names |
| Linker-symbol frontier | 9 rows, one name |
| Retained writable state | 430 unit-global rows, 167 names |
| Object outcome | 24 unadmitted state; 6 codegen failures; 7 BPF ELFs |

The donor count is a static count of **unbound** import edges at this
chosen boundary. No native wrapper was bound or called, no compiled export
was available, and no runtime `D_L` value was measured. The unrestricted
first pass defines 324/346 original occurrences, but its 3,727 pending C
function rows have no subsystem cut; these two counts answer different
questions. The unrestricted AIO diagnostic was interrupted after 308
provider-unit additions, without a closed component result. Its partial
raw records are at `results/u-imports-closure-aio-20261001/`.

A real four-vCPU KVM guest tried the seven ELFs. Five stopped at external
BTF lookup, one lacked a typed program entry, and one loaded an object
with no recognized program. **Zero programs reached the stock verifier;
none executed or took over.** Raw guest log:
`results/u-imports-rootdir-final-kvm-20261001/guest.log`. The booted image
was snapshotted before QEMU (SHA-256
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`,
Linux `7.1.8-00193-g72237ebe70b9-dirty`). It is newer than P's IR
snapshot; layout parity was not re-established. Arena compat supplies
isolation, not verification.
