# U: linked module C providers, 2026-10-02

Input is P's 37 x86-IR codegen objects from the exact Clang 18.1.3 Kbuild
at `results/p-planner-20261001/build/`. Kbuild selected 2,264 vmlinux
archive members and eight leaf objects across the five modules in
`modules.order`. The provider index now reads each module's `.mod` member
list as well as `vmlinux.a`; host-tool and unlinked objects remain excluded.
Strong definitions take precedence over weak fallbacks. The source cut is
each root directory, `lib/`, and `kernel/locking/`.

| Measure across 37 objects | Count |
| --- | ---: |
| Original unresolved import occurrences | 346 |
| Original occurrences defined by scoped C compile-in | 141 |
| Original occurrences remaining | 205 |
| Unbound cross-subsystem C unit-symbol edges | 799 (287 names, 91 objects, 32 components) |
| Inline assembly call sites | 5,101 (168 forms) |
| Generated operation frontier | 179 rows, 33 names |
| Linked C function frontier | 799 rows, 287 names |
| Linked C state frontier | 398 rows, 71 names |
| No linked definition | 9 rows, one linker symbol (`jiffies`) |
| Retained writable state | 445 unit-global rows, 167 names |
| Object outcome | 26 unadmitted state; 5 codegen failures; 6 BPF ELFs |

Compared with vmlinux-only membership, `fs/efivarfs/vars.o` resolves three
original imports in the `efivarfs` component (`efivar_entry_get`,
`efivar_entry_set_get_size`, `efivar_entry_size`), raising its compiled
original imports from four to seven. It remains stopped on unadmitted
`osq_node` and `qnodes` writable globals. All 799 linked C function
frontier rows equal recorded **unbound** donor edges at this cut. No
compiled export or native donor call was bound; these static edges are not
runtime `D_L`.

Raw closure tables and failures: `results/u-imports-linked-modules-37-20261002/`.
A real four-vCPU KVM guest retried all six ELFs. Four stop at missing
external BTF, one has an untyped `.text` entry, and one loads with no
recognized program. **Zero programs reached the stock verifier; no
execution or takeover occurred.** Raw guest log:
`results/u-imports-linked-modules-kvm-20261002/guest.log`. The boot image
is SHA-256 `0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`
(Linux `7.1.8-00193-g72237ebe70b9-dirty`), newer than P's IR; layout
parity was not re-established. Arena compat supplies isolation, not
verification.
