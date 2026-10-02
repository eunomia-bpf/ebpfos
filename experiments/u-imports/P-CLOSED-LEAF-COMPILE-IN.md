# U: automatic closed C leaves across the source cut, 2026-10-02

Input: P's 37 x86-IR objects and their exact Clang 18.1.3 Kbuild under
`results/p-planner-20261001/build/`. The baseline compiles each root source
directory, `lib/`, and `kernel/locking/`; other linked C functions were
previously left as unbound donor edges. The new pass compiles and slices each
out-of-cut candidate from that Kbuild. It admits the slice to compile-in only
when LLVM finds no external reference, indirect call, writable definition, or
surviving machine operation. This is a conservative C-closure selection, not a verifier
or a claim that the rejected calls require native donors.

| Measure | Before | After |
| --- | ---: | ---: |
| Original import occurrences defined by compiled C | 141 / 346 | 145 / 346 |
| Unbound cross-subsystem C edge occurrences | 799 | 769 |
| Inline asm call sites | 5,101 | 5,101 |
| Object outcomes | 26 state, 5 codegen fail, 6 ELF | 26 state, 5 codegen fail, 6 ELF |

Of 287 distinct candidate names, 12 closed C functions were compiled in;
261 slices retain external references, six indirect calls, four writable
state, and four machine operations. The 12 remove 30 static donor-edge
occurrences, including `time64_to_tm` (10), `__msecs_to_jiffies` (five),
and `pid_task` (five). Four were also original P imports. Indirect calls
through `fwnode` operation pointers remain unbound. No compiled
export or native donor was bound, so these static edge counts are not runtime
`D_L`. Raw candidate slices, statuses, and build logs:
`results/u-imports-closed-leaves-strict-20261002/`; 37-object coverage and
per-unit frontiers: `results/u-imports-closed-leaves-strict-37-20261002/`.

A real four-vCPU KVM guest retried all six emitted ELFs on Linux
`7.1.8-00193-g72237ebe70b9-dirty`, image SHA-256
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`.
Three stop on missing external BTF (`single_open`,
`__traceiter_inode_set_ctime_to_ts`, `mm_get_unmapped_area`), one has an
untyped `.text` entry, and two load maps with no recognized program. **Zero
programs reached stock verifier admission; no execution or takeover.** Raw
`results/u-imports-closed-leaves-strict-kvm-20261002/guest.log`. The guest image is
newer than P's IR build, so layout parity is unproven. Arena compat supplies
isolation, not verification.
