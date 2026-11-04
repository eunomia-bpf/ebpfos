# Derive a process view while sharing the other code, 2026-10-16

RT's verified composition manager now derives an immutable view by importing
selected exports from other published views. The cold L1 service copies their
already checked bindings by native function identity and retains each program
graph. Unchanged exports keep the same graph. The result is a flat table with
no parent-file chain; an overridden graph can retire independently. No policy
call enters the service. Kernel change: `6e3d3e452`.

Two BusyBox exec process groups simultaneously use derived allowance and typed
VMA-field policies in separate native/compiled four-vCPU/2GiB KVM guests.
Each guest passes8 real split decisions,4 shared-alias checks,4 private-COW
checks and262,144 timed calls. The selected view survives exec into UID/GID1000
with no capabilities. Both groups finish each mapping's decisions before
either tears it down. Raw: `results/pp-compose-20261016-01/`.
[Outcomes](../../archive/experiments/pp-process-versions/compose-data/compose-outcomes.csv),
[decisions](../../archive/experiments/pp-process-versions/compose-data/compose-checks.csv),
[processes](../../archive/experiments/pp-process-versions/compose-data/compose-identities.csv).

The compiled base contains Linux's denial policy and one unchanged scheduler
`to_ratio` graph. Derived1 replaces denial with allowance; Derived2 replaces
Derived1's policy with the shared/aligned VMA-field policy. Both derived tables
retain exactly the base's scheduler native ID and program ID. Ordinary fdinfo
reports the member identities without exposing callback addresses.
[Tables](../../archive/experiments/pp-process-versions/compose-data/compose-tables.csv), [members](../../archive/experiments/pp-process-versions/compose-data/compose-members.csv).
The scheduler export is retained, not invoked through these private tables;
the independent shared RT bindings continue using their ordinary entries.

All source views, source program descriptors and both PP publication managers
close before either BusyBox group starts. The overridden denial graph is then
absent; allowance, field policy and the shared scheduler graph remain resident.
After both derived views and VMAs close, all four graph IDs are absent.
This also catches references leaked by failed composition preparation.
[Lifetime](../../archive/experiments/pp-process-versions/compose-data/compose-lifetime.csv). It is a bounded ownership check,
not a proof of general suspended-stack retirement.

Six refused compositions per guest cover missing/unrelated bases, a missing
source, a missing export, a duplicate export and a missing last import after
an earlier valid replacement. No result descriptor is published. Base fdinfo
remains identical and6,144 subsequent calls retain denial.
[Refusals](../../archive/experiments/pp-process-versions/compose-data/compose-refusals.csv).
Imports are ordinary view descriptors, not raw code addresses. Native and
compiled initial publication retain their existing contract checks; composition
reuses the immutable bindings already owned by those files.

| Callback plus loop | Compiled median ns/call | Native median ns/call |
|---|---:|---:|
| Allowance, all four input cells | 2.129–2.139 | 3.037–3.057 |
| Field policy, private unaligned/aligned | 2.432 /2.432 | 3.340 /3.369 |
| Field policy, shared unaligned/aligned | 2.734 /2.734 | 3.369 /3.340 |

Each cell has32 windows of1,024 calls through one loaded copy per version.
View derivation, fd lookup, VMA binding and mm locking precede the timer. These
are window averages, not syscall costs, individual-call tails or causal
speedups. Other lanes share the host. Maximum compiled/native window averages
are57.462/27.042ns per call. [Costs](../../archive/experiments/pp-process-versions/compose-data/compose-costs.csv),
[samples](../../archive/experiments/pp-process-versions/compose-data/compose-samples.csv).

The new composition manager verifies at21 processed instructions/one function
in both guests. The native arm keeps native memory policies; its compiled
manager only composes their diagnostic view files. Compiled denial, allowance,
field policy and shared scheduler graphs freshly verify at6/8/18/14 processed
instructions with two functions each. [Programs](../../archive/experiments/pp-process-versions/compose-data/compose-programs.csv).
All272 retained shared bindings, including230 scheduler functions, remain active
and restore;2,062 byte checks pass and37 complete compiled BusyBox blocks match
native. Earlier reordered-export, concurrent-update and fork cases also pass.
[Shared runtime](../../archive/experiments/pp-process-versions/compose-data/shared-runtime.csv).

The focused image build at `results/pp-compose-image-20261016-01/` changes the
cold view service and adds its prototype. All74,648 original BTF records remain
identical in the seed; the final link changes only four original DATASECs.
The12 service types produce74,676 seed /74,685 final records. The reporter
now records actual counts rather than requiring the previous service's six
types. [Image types](../../archive/experiments/pp-process-versions/compose-data/image-types.csv).
The retained272 units are re-emitted for new addresses: all272 objects and
write tables are identical,261 bitcode files are identical, and every native
site moves. Every executable section and native function BTF ID is unchanged.
The60-byte ordinary `__split_vma` caller prefix remains identical, adding zero
version-selection instructions. [Reuse](../../archive/experiments/pp-process-versions/compose-data/reuse.csv),
[per-function comparison](../../archive/experiments/pp-process-versions/compose-data/rebase.csv), [caller](../../archive/experiments/pp-process-versions/compose-data/call-path.csv).
This is scoped relinking, not a whole-image compiler batch or new Linux source
compilation. No verifier, JIT or budget changes.

Both raw runs retain sources, tools, verifier logs and image outputs.
[Attempts](../../archive/experiments/pp-process-versions/compose-data/attempts.csv). Native support uses captured headers and
the retained C++ BTF appender; no concurrent compiler edits enter that build.
Tools remain GCC13.3, Clang/LLVM18.1.3 and retained Linux7.1.8 #6 with inherited
2,048-subprogram/million-instruction limits. `compose_report.py` validates the
older workloads as well and reproduces15 key CSVs.

The view service is policy-free L1 support; the runtime manager is verified
eBPF. The VMA owner and native-policy oracle remain experimental diagnostics.
General task-entry routing, automatic object attachment, larger private
components, layout migration and arbitrary-object rollback remain open.

After evidence commit `074b8704a` was pushed, both owned build trees were
removed with no live process references:1,083,572,224 allocated regular-file
bytes (1033.4MiB). This counts unique file inodes, not net filesystem
reclamation. [Retirement](../../archive/experiments/pp-process-versions/compose-data/build-retirement.csv) records both
paths. Raw and borrowed inputs remain; all15 generated CSVs reproduce
byte-for-byte after deletion. Concurrent source edits remain untouched.
