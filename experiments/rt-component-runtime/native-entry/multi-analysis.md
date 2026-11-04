# Eleven original entries execute in two independently switched components

The runtime now runs the eight-entry VMA/scheduler group and the three-entry
filesystem group together. They have separate objects, registration journals
and epochs. Both compiled versions of all eleven original entries execute
from real BusyBox callers. Separate native and compiled KVM runs pass
138 checks; a fresh standalone VMA regression passes 88. This increases the
simultaneously published set from eight to eleven entries, rather than claiming
new compiler admissions for functions already measured separately.

The component choice joins two completed RT results whose originals admit in
WK's completed open-boundary BusyBox measurement, `20261014T163005Z`. The
filesystem entries are `inode_just_drop`, `pid_delete_dentry` and
`shmem_file_open`, with `generic_file_open` retained locally. This group owns
source writes to live `file.f_mode`. The eight-entry group retains its VMA
merge helper, scheduler state, stack-bound and mm accounting behavior. Shared
layouts stay unchanged. Their different complete BTF graphs stay in separate
compilation/object contexts; grouping grants neither additional authority nor
new pointer facts.

[Objects and journals](../../../archive/experiments/rt-component-runtime/native-entry/multi-data/components.csv): `component1.o/2.o` contain
the eight entries, `component3.o/4.o` the three filesystem entries, one object
per component/version. The manager instantiates the existing product
`ebpfos_tracing_set` twice. A checked cold request selects its journal; each
index stays within that set and the existing eight-member storage capacity.
The runtime's compiled C load, bind, update, recovery and inverse functions
remain the policy implementation. C++ supplies prepared programs, syscall
transport, diagnostic schedules and observations. It does not implement a
second native binding or rollback policy. Ordinary source calls read no
journal or component selector.

Both original source modules and all four per-function field tables are
[byte-identical](../../../archive/experiments/rt-component-runtime/native-entry/multi-data/source-regression.csv) to the preceding separate
runs. `build_secondary.py` invokes the retained C++ source-ABI, field-authority,
context, LLVM lowering and BPF emission tools. The filesystem adapter adds
BusyBox attribution to the existing diagnostic counters. No original Linux
body, compiler rule, kfunc registration, verifier rule or budget changes.

Final execution is `results/rt-busybox-multi-20261014-02/`. Native Linux boots
and runs separately; it keeps its original definitions throughout. The
compiled guest loads all 22 replacement programs before their publications.
Each component begins ABSENT/epoch zero and publishes through its compiled
set binder at epoch one.

Each of eight trials first switches the eight-entry component with an exec
call held in its old version. The filesystem component then switches with a
real tmpfs file-open call held in its old version. Both calls record the old
version before and after their respective switches. The two BusyBox workload
runs are sequential to preserve their shared test path names. Other published
entries remain callable while each component switches.

Before each switch, a deliberately wrong second update target returns EINVAL
after a valid first update. Compiled recovery restores that prefix and the
set's published binding graph. It preserves binding history and completed
source work; no journal or data snapshot is restored. The sixteen successful
updates and sixteen partial-update reversals all pass. The filesystem
component's eight [histories](../../../archive/experiments/rt-component-runtime/native-entry/multi-data/secondary-trials.csv) also confirm that
its update/recovery sequence leaves every byte of the primary registration
journal unchanged. This is independent compatible publication, not an atomic
transaction across the two components.

Final filesystem observations in [counts](../../../archive/experiments/rt-component-runtime/native-entry/multi-data/secondary-counts.csv):

| Original / version | Completed calls | BusyBox calls |
| --- | ---: | ---: |
| `inode_just_drop` / 1 | 4,392 | 3,840 |
| `inode_just_drop` / 2 | 4,392 | 3,840 |
| `pid_delete_dentry` / 1 | 1,876 | 1,876 |
| `pid_delete_dentry` / 2 | 1,876 | 1,876 |
| `shmem_file_open` / 1 | 2,982 | 2,696 |
| `shmem_file_open` / 2 | 2,976 | 2,696 |

All 54 filesystem snapshots conserve entered/completed/result totals, have no
local errors and account for eight completed held opens. Subsequent ordinary
work leaves each retired version's counters unchanged. The primary component
retains its own post-removal count conservation checks.

After the switches, compiled removal synchronously detaches/closes all three
filesystem registrations. Its journal reaches ABSENT/epoch ten while the
primary journal remains unchanged at active epoch nine. A file opened before
removal retains its identity and accepts new writes; reading it back preserves
that completed data. Another BusyBox workload completes without advancing any
retired filesystem observation. This absence diagnostic uses the restored
original Linux definitions and receives no compiled filesystem execution
credit. The eight-entry component remains published during it and is removed
through its own eight compiled inverses afterward.

All seventeen 32-line BusyBox outputs match native Linux. Existing comparisons
also match 256 file cases, 256 type cases, 256 exec results and 256 real mapping
split/merge cases, including preserved page contents and EINVAL behavior.
Both compiled load calculations match 512 native scalar observations each.
The 138 current checks comprise 88 existing primary checks, six additional
filesystem verifier-limit checks and 44 independent-component checks. Saved
119 filesystem lifecycle and 130 rseq checks are separately re-extracted;
they are not fresh execution in this step.

[Timings](../../../archive/experiments/rt-component-runtime/native-entry/multi-data/timings.csv) include diagnostics, held calls and L1 grace
periods, with eight samples per switch/refusal and one removal sample:

| Operation | Median |
| --- | ---: |
| Eight-entry switch | 3,659.690 ms |
| Three-entry filesystem switch | 1,360.887 ms |
| Eight-entry refused update/reversal | 852.235 ms |
| Filesystem refused update/reversal | 909.769 ms |
| Three-entry removal, one sample | 721.894 ms |

Small fork/exec/wait medians are 1.432 ms native and 1.657 ms compiled, with
48 samples each. mmap/touch/munmap medians are 69.797/71.898 us, with wide
spread. These timings include observation costs and do not isolate switching
overhead or establish zero overhead. The two-journal manager verifies in
4,086 processed instructions. Filesystem bodies process 23, 99 and 352/362;
every recorded limit stays 1,000,000. Real program IDs, target BTF IDs,
BPF lengths, function counts and JIT lengths are retained in the program tables.

`results/rt-multi-vma-regression-20261014-01/` freshly runs the standalone
eight-entry group with the final common manager/adapter/controller sources.
All [88 checks](../../../archive/experiments/rt-component-runtime/native-entry/multi-data/fresh-vma-checks.csv) pass, and its source and field
tables remain unchanged. This also exercises the old request ABI, where the
second-journal selector is absent.

The earlier `results/rt-busybox-multi-20261014-01/` stops at the host controller
build: C++ requires `struct rt_native_state` where the exported variable hides
the bare tag name. It receives no KVM credit. The first extraction of run02
also stops because reused source skips selection and has no `calls.tsv`
sidecar. The report now reads the captured LLVM source when that sidecar is
absent, retaining external-versus-local direct-edge reporting. This is a
reporting repair; it changes neither compiled input nor admission. Both the
normal sidecar path and the reused-source path remain covered by completed
runs. The raw extraction failure is retained with run02.

All fresh guests use four vCPUs, 1 GiB, KVM and the retained image at
`.build/rt-native-entry-20261014-01/image-final`, source commit
`afcb9745d94aecc2c106f8908342d2ff27172d3b`, bzImage SHA256
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`.
LLVM 18.1.3 and separate retained component/runtime bundles are unchanged.
This is the existing generic L1 substrate and approved verifier extensions,
not an unmodified stock kernel. Executed C/C++/header/runner snapshots match
the final files; fresh consoles show no warning, oops or stall. No new
KOperation, kernel change or whole-image batch runs. Failed work is compressed
after analysis and CSV push; canonical IR/BTF/images stay in place.

General source-effect tracking, complete compiled ELF/BTF preparation,
incompatible all-user layout migration and reclamation remain open. Finite
compatible switching tests do not establish the frozen full composition proof.
