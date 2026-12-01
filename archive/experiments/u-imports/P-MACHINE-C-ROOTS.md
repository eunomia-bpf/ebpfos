# U: C targets of executable module assembly, 2026-10-02

The Clang 18.1.3 x86-IR input for P's 37 codegen objects retains executable
`.static_call.text` sections. LLVM global DCE does not follow their textual
relocations to C definitions. Workstream U now finds exact C definition names in
those executable sections and keeps them as closure roots through provider
slicing and P lowering. Native registration and annotation sections remain
outside this rule; the executable assembly itself is retained for P's
KOperation work.

At the existing root-directory + `lib/` + `kernel/locking/` cut, the rule
finds **240 C-root occurrences, 48 distinct names, across ten components**.
These are executable-section references, not proof that a component route
calls them; a later KOperation lowering may change the retained set.
Original compiled imports stay **145/346** and unbound cross-subsystem C
edges stay **769**. Object outcomes change from 26 unadmitted state, five
codegen failures, six BPF ELFs to **27 state, five failures, five ELFs**.
The lost ELF is inode: retaining four same-source `__traceiter_*` functions
exposes eight writable static-call and tracepoint globals. Previously the
emitted inode ELF failed libbpf on missing external BTF for
`__traceiter_inode_set_ctime_to_ts`; the C definition had been dropped while
its executable assembly reference remained. Raw 37-object coverage and
per-component roots: `results/u-imports-machine-c-37-20261002/`.

Two focused C expansions show the next boundary. Adding same-build
`fs/seq_file.c` resolves debugfs's `single_open` import but stops on
`seq_file_cache` state (`results/u-imports-loader-c-debugfs-20261002/`).
Adding `mm/mmap.c` resolves ramfs's `mm_get_unmapped_area` import. Without
the new root rule, that trial emits an ELF whose first KVM loader failure
moves to `__traceiter_vm_unmapped_area` (raw
`results/u-imports-loader-c-ramfs-kvm-20261002/guest.log`). With the rule,
two traceiter C functions stay in the closure and expose four writable
static-call/tracepoint globals; codegen stops on unadmitted state (raw
`results/u-imports-machine-c-ramfs-linked-20261002/`). These are counted
state boundaries, not native donor bindings or measured runtime `D_L`.

A real four-vCPU KVM guest on Linux
`7.1.8-00193-g72237ebe70b9-dirty`, image SHA-256
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`,
retried all five current ELFs. Two stop on missing external BTF
(`single_open`, `mm_get_unmapped_area`), one has an untyped `.text` entry,
and two load only maps with no recognized program. **Zero reached stock
verifier admission; no execution or takeover.** Raw:
`results/u-imports-machine-c-kvm-20261002/guest.log`. The guest image is
newer than P's IR snapshot, so layout parity is unproven. Arena compat
supplies isolation, not verification.
