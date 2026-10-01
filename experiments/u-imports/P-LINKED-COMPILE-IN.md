# U: linked-object provider selection, 2026-10-01

Input: P's 37 x86-IR codegen objects from the Clang 18.1.3 Kbuild in
`results/p-planner-20261001/build/`. C provider lookup now uses the 2,264
objects in that build's `vmlinux.a` instead of all 2,349 leaf C objects;
the sole strong definition wins over a weak fallback. This selects the
linked `lib/vsprintf.o` for `snprintf`, and excludes three EFI definitions
whose object was built but absent from the vmlinux link. The source boundary
is still each root directory, `lib/`, and `kernel/locking/`.

| Measure across 37 objects | Count |
| --- | ---: |
| Original unresolved import occurrences | 346 |
| Original occurrences defined by scoped C compile-in | 138 |
| Original occurrences remaining | 208 |
| Unbound cross-subsystem C unit-symbol edges | 794 (282 names, 89 objects, 32 components) |
| Inline assembly call sites | 5,101 (168 forms) |
| Generated operation frontier | 179 rows, 33 names |
| Linked C function frontier | 794 rows, 282 names |
| Linked C state frontier | 398 rows, 71 names |
| No linked definition | 12 rows, 4 names (three EFI symbols and `jiffies`) |
| Retained writable state | 445 unit-global rows, 167 names |
| Object outcome | 26 unadmitted state; 5 codegen failures; 6 BPF ELFs |

The previous all-leaf scan counted 139 compiled imports and seven ELFs.
`snprintf` now compiles in for two objects, exposing more state and assembly;
one former ELF stops on unadmitted state. Excluding the three unlinked EFI
definitions reduces the original resolved count by three. Every linked C
function left at this cut is outside its chosen source boundary. These 794
edges are **unbound** donor candidates, not native calls or measured `D_L`.
No compiled export was bound.

Raw tables and failures: `results/u-imports-linked-rootdir-37-20261001/`.
A real four-vCPU KVM guest retried the six ELFs: four stop at missing
external BTF, one has an untyped `.text` entry, and one loads with no
recognized program. **Zero programs reached the stock verifier; no
execution or takeover occurred.** Raw guest log:
`results/u-imports-linked-rootdir-kvm-20261001/guest.log`. The boot image
is SHA-256 `0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`
(Linux `7.1.8-00193-g72237ebe70b9-dirty`), newer than P's IR; layout
parity was not re-established. Arena compat provides isolation, not
verification.
