# F7: checked shared-state contracts

## Question

Can two versions run over one real inode or socket without either leaving
state the other cannot accept, with the decision made before publication and
no added check inside a method?

F7 is complete for the scalar contract form below. The source reader, runtime
admission hooks and Lean theorem are committed in `9fec3f75b7`. This report
finishes the real-object fixture and records its execution and limits.

## Setup

The retained L8 Linux 7.1.8 image is
`/workspaces/ptview-inputs/bzImage`, with kernel commit
`765d0570f91dbc992406fa83b8534f383e6f3583`. Its immutable `vmlinux` supplies BTF.
KVM uses four vCPUs, 2048 MiB, four-level paging, PCID disabled and the
retained non-PTI configuration. The prepared inputs are
`/workspaces/formal-inputs/f7`; one module build lives in its `build/`
directory. No kernel was rebuilt for F7. The matched L8 build supplies module
headers and tools. Clang/LLVM 18.1.3 builds the source IR and Native methods;
pahole 1.31 emits module BTF. Configuration and commands are in
[config.json](config.json) and `runtime/tests/prepare_state_contract.sh`.

A loop-mounted ext4 image supplies the live inode. Linux `sk_alloc` supplies
one live sock retained by multiple real socket handles. Original methods
use `i_generation` and `sk_priority` as indices into eight-entry successor
tables, so they require values 0..7. Initialization establishes this invariant
before the rule is published. The compatible arithmetic update writes 0..3.
The incompatible version accepts and writes 0..15: it passes its own contract,
but its possible outputs violate the original reader's array bound. These are
controlled policies over actual Linux objects, not universal Linux field bounds.

The old and selected processes use separate cgroups. L6 resolves the owner's
method table; L7 dispatches through per-handle tables; L8 changes the mapping
of the original method table while sharing object data. The old kernel's
pahole 1.25 BTF omits the `ext4_file_operations` variable. L7 therefore uses
controlled inode handles retaining the actual ext4 inode, rather than replacing
ordinary ext4 fsync. L6 and L8 operate on real ext4 file descriptors. The shared
socket protocol is also a controlled Native owner, as in L7's earlier test.

## Contract and derivation

A contract records the shared object domain, BTF representation, field
meanings, entry lock/lifetime protocol, accepted intervals and every possible
store interval. The C++ reader checks source argument and member layouts
against BTF, covers memory effects, and computes store bounds with LLVM
KnownBits. Immutable table accesses require a proved index bound. BTF boolean
representations remain zero/one. Existing source load-range assumptions cannot
be erased or weakened by a wider declaration. Analysis annotations are not
emitted as code. Fields are emitted in offset order.

Meanings, initial state, original locks, lifetime and complete writer coverage
are explicit declarations or owner obligations. BTF does not infer semantic
meanings. All supplied bodies must be covered; unknown effects require a
stronger certificate. This does not change compilation or a program's tier.

`rt_kernel_rule_link_state` checks the complete supplied families after code
loading and before publication. The component binding/update API calls the
same C comparison for `state_families`. All twelve Native program descriptors,
including the incompatible bodies, are loaded before state admission. A normal
verified rule selects the prepared versions. There is no trusted eBPF method
in this fixture and no claim that a Native method passed the BPF verifier.

`Replacement.StateContract.checked_peer_preservation` derives preservation
from the finite contract check and source-store coverage.
`checked_family_covers` supplies the common invariant certificate.
`checked_cross_scope_noninterference` and `checked_infinite_noninterference`
prove guarantee 3 for finite and infinite histories, conditional on memory
separation and source coverage. `private_memory_unobservable` gives the
relational result for foreign private memory. The running methods use the
original unmediated `execute`; no contract lookup occurs in it.

## Results

The final execution is `results/formal-f7/kvm-11/`; its command, serial stream,
exported output, verifier log and seven check CSVs remain untracked there.
Each attempt is retained in [results.csv](results.csv).

| Check | Result |
|---|---|
| Compatible versions admitted through the real rule link | Pass |
| Inode and socket incompatible versions valid alone, rejected beside old | Pass, EPROTO with peer-invariant reason |
| Rejection preserves rule epoch, program and both initial object values | Pass |
| Same live inode and sock reached from both scopes in L6/L7/L8 | Pass |
| Each scope observes the other's writes, with the exact shared update trace | Pass |
| Concurrent updates preserve both accepted-state contracts | Pass |
| Current data remains accepted after rule removal; views restore and module unloads | Pass |
| Workload state updates | 7,680, plus two retained-data rollback updates |
| Exported guest checks | 17,148 passed |
| Full `make test` | Exit 0: 1,736 host tests passed, 20 skipped; 359 compiler tests passed, 198 unsupported |
| Current source/BTF reader controls, Lean and paper builds | Pass |

The workload has 128 alternating rounds and 512 concurrent updates per scope,
per mode, on each object. These are finite stress cases, not a proof of all
schedules. The Lean statements quantify over arbitrary finite and infinite
histories under their stated premises. Timings in the lane CSV measure the
guest harness, not method performance. `workload_method_steps` excludes the
two retained-data rollback updates.

Failures remain visible. The first guest lacked the ext4 table BTF variable.
The second used a compiled module type ID without live relocation, so L6
missed its selected map. The third and fourth retries used the preceding
module after an ad-hoc build command failed; the fourth also had the new ioctl
size and returned ENOTTY. Those are not corrected-module evidence. The fixed
fixture resolves IDs with `btf_module_type_id`, includes its actual declaring
header and stops on build errors. The later passing runs progressively add
concurrency, independently valid incompatible contracts, source table bounds,
initialization before publication and exact cross-scope visibility; only run
11 is the final combined result.

The initial full test run failed on an earlier collected F7 header-compilation
control and expectations being changed by concurrent lanes. The current
focused recovery passed. The fresh full run then passed; its raw log is
`results/formal-f7/make-test-2.log`. The current source-range preservation
control separately passes in `focused-range-final.log`.

## Limits

This is a scalar interval checker. It does not prove arbitrary relational
invariants, pointer-graph compatibility, effects commuting or equivalence of
changed algorithms. The original constructor, complete writer set, meaning
annotations, original lock protocol, lifetime and the source-to-instruction
connection remain premises. This test uses Native diagnostic methods and
controlled inode/socket owners, not independently verified Linux filesystem
or protocol bodies. Whole-image admission gain is not claimed.

The C++ reader and C checker are trusted implementations of the Lean contract;
there is no extracted proof of their implementation or of the compiler/JIT.
Memory separation must follow from the actual recorded verifier guarantees,
or be assumed for Native/trusted code. The observation model excludes timing,
scheduler and termination channels. Privileged raw BPF syscalls and legacy
interfaces do not enforce honest source summaries or complete supplied
families; automatic discovery of all Linux writers is not established.

## Conclusion

For the supported contract form, checking both versions' state obligations at
link admission preserves the shared accepted state and gives guarantee 3
under the explicit source and ownership premises. Real inode and socket
execution exercises this through all three binding paths, including rejection
of a self-consistent change that the retained old reader cannot accept.
