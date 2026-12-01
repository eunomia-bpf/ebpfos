# F7: checked shared-state contracts

## Question

Can two versions run over one real inode or socket without either leaving
state the other cannot accept, with the decision made before publication and
no added check inside a method?

F7 is complete for the scalar contract form below. The source reader, runtime
admission hooks and Lean theorem are committed in `9fec3f75b7`. This report
records the real-object fixture and its limits. The continuation admits different
input invariants by separating mutual write preservation from initial-state
implication; equal accepted ranges are no longer required. The latest repair
checks all fragments naming one object against its first original, so separate
components cannot hide an incompatible writer in a locally valid family.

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
before the rule is published. The compatible arithmetic update accepts 0..15
and writes only 0..3; the original remains safe with its stricter 0..7 bound.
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

`rt_state_compatible` checks mutual future writes. `rt_state_admit_peer`
separately proves that the original invariant implies the peer's entry
condition. Families start with the original: every writer stays within its
envelope, which establishes every peer's accepted states. This proves peer
preservation without assuming transitivity between adjacent releases. Separate
component fragments naming the same object share the first original, even
when other object domains occur between them. Both the C rule-link checker
and V's Python binding/update admission apply this rule. A
read-only original and a narrower peer can have compatible future stores yet
fail initial-state implication; the host control rejects that admission.

`rt_kernel_rule_link_state` checks the complete supplied families after code
loading and before publication. The component binding/update API calls the
same C comparison for `state_families`. All twelve Native program descriptors,
including the incompatible bodies, are loaded before state admission. A normal
verified rule selects the prepared versions. There is no trusted eBPF method
in this fixture and no claim that a Native method passed the BPF verifier.

`Replacement.StateContract.checked_mutual_preservation` derives both
directions from the finite contract check and source-store coverage.
`checked_initial_acceptance` establishes the peer's entry condition without
reading live data.
`checked_family_covers` supplies the common invariant certificate.
`checkDomain` checks the combined members of separately supplied component
fragments. `checked_grouped_family_covers` and
`checked_grouped_cross_scope_noninterference` connect that finite check to
the combined source-user set and guarantee 3.
`checked_cross_scope_noninterference` and `checked_infinite_noninterference`
prove guarantee 3 for finite and infinite histories, preserving both the
original and every peer's invariant, conditional on memory separation and
source coverage. `private_memory_unobservable` gives the
relational result for foreign private memory. The running methods use the
original unmediated `execute`; no contract lookup occurs in it.

## Results

The final execution is `results/formal-f7-domains/kvm-1/`; its command, serial stream,
exported output, verifier log and seven check CSVs remain untracked there.
Each attempt is retained in [results.csv](results.csv).

| Check | Result |
|---|---|
| Different accepted ranges admitted through the real rule link | Original 0..7; peer 0..15 with stores 0..3; pass |
| Separate component fragments naming the same object, interleaved with another domain | Compatible inode/socket fragments admitted; incompatible singleton writers refused, EPROTO |
| Independent object with a wider accepted/write range (host) | Admitted without conflating domains |
| Compatible future stores but insufficient initial-state implication (host) | Rejected before publication |
| Inode and socket incompatible versions valid alone, rejected beside old | Pass, EPROTO with peer-invariant reason |
| Rejection preserves rule epoch, program and both initial object values | Pass |
| Same live inode and sock reached from both scopes in L6/L7/L8 | Pass |
| Each scope observes the other's writes, with the exact shared update trace | Pass |
| Concurrent updates preserve both accepted-state contracts | Pass |
| Current data remains accepted after rule removal; views restore and module unloads | Pass |
| Workload state updates | 7,680, plus two retained-data rollback updates |
| Exported guest checks | 17,153 passed |
| Full `make test` | Exit 0: 1,794 host tests passed, 33 skipped; 363 compiler tests passed, 198 unsupported |
| Current source/BTF reader controls, Lean and paper builds | Pass |

The workload has 128 alternating rounds and 512 concurrent updates per scope,
per mode, on each object. These are finite stress cases, not a proof of all
schedules. The Lean statements quantify over arbitrary finite and infinite
histories under their stated premises. Timings in the workstream CSV measure the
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
initialization before publication and exact cross-scope visibility; run
11 finishes the original common-range form. The continuation
`results/formal-f7-distinct/kvm-1` adds distinct entry ranges with the same
Native bodies and shared objects.

The initial full test run failed on an earlier collected F7 header-compilation
control and expectations being changed by concurrent workstreams. The current
focused recovery passed. The earlier fresh full run passed in `results/formal-f7/make-test-2.log`.
The continuation's full run passes in
`results/formal-f7-distinct/make-test.log`; its focused C/Python, Lean and paper
logs are in that same raw directory.

The fragment regression first failed in
`results/formal-f7-domains/before.log`: an incompatible singleton family
reached the host publication stub, despite naming the same object as the old
reader. This is a host diagnostic, not execution of unsafe kernel methods.
The corrected guest supplies four interleaved fragments for the two real
objects. Compatible fragments publish; locally valid incompatible inode and
socket writers are refused before the rule link changes. The same concurrent,
visibility and retained-data rollback workload then passes.

The first full run for this repair failed while native-entry, AOT-constant
and guest-memory tests or their source changed in the shared checkout.
Their current focused recovery passes in `results/formal-f7-domains/recovery.log`.
The next full run passed its host tests but two compiler tests read NUL bytes
in the shared kernel BTF header. The subsequent focused compiler retry passed
without an F7 code change; the current header was intact. Both failures remain
in `make-test.log` and `make-test-final.log`. The final complete command exits
zero in `results/formal-f7-domains/make-test-verified.log`. The focused F7,
Lean and paper results are respectively `focused-final.log`, `formal-final.log`
and `paper-verified.log` in that directory. The paper's first two launch
attempts used an unavailable executable name and then its directory; the
retained executable path succeeds.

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
families; automatic discovery of all Linux writers is not established. Grouping
covers the families supplied in one admission. Owners must name aliases with
the same object domain and include every retained writer.

## Conclusion

For the supported contract form, separately checking mutual writes and
initial-state implication admits distinct accepted intervals, preserves every
peer's invariant and gives guarantee 3
under the explicit source and ownership premises. Separate component
fragments share one original invariant for each object domain. Real inode and socket
execution exercises this through all three binding paths, including rejection
of a self-consistent change that the retained old reader cannot accept.
