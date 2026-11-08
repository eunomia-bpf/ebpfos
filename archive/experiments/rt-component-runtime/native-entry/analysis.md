# Three filesystem callbacks replaced during real BusyBox execution

The runtime now replaces a group of three real Linux filesystem entries under
a BusyBox workload. Eight two-version publications start with an old compiled
file-open callback in flight; each held call finishes in its original version.
Eight partial publication failures restore earlier entry bindings. Separate
native and compiled KVM guests match all 256 explicit file cases and eight
BusyBox outputs. All 48 extracted checks pass, along with the earlier 130-check
rseq switch/removal regression on the new image.

## Selection and source

[Selection](data/selection.csv) uses WK's completed `125904Z` per-function table:
`inode_just_drop` (13452), `pid_delete_dentry` (14510) and `shmem_file_open`
(11364) each admit their own body and have complete closure in that run. They
are small operations-table callbacks reached by ordinary tmpfs/proc activity.
The drop callback returns one, proc deletion reads live inode/pid links, and
shmem open changes `file.f_mode` and calls `generic_file_open`. This exercises
actual state reads and writes and zero/nonzero native return conventions.
The helper is closure, with no fourth BusyBox execution credit.

An initially considered VMA group requires live native global bindings for
`protection_map`, `__supported_pte_mask` and `noop_backing_dev_info`. Copying
initial values would not preserve their live meaning; that group was not run.
Filesystem callbacks provide a smaller closed group without those imports.
No new native kfunc registration or KOperation is needed. Other workload paths
remain native under the declared current-stage/open-boundary plan.

The first configured-source check found canonical/WK `struct file` at168
bytes versus160 in this execution image (CONFIG_EPOLL differs). Logical import
matching correctly refused the mismatch. The final run reads original native
LTO units from the actual retained image inputs, selecting only these four
unchanged bodies with LLVM extraction/linking. `source-selection.json.gz`
records those units. Generated C/BTF views come from the matching image;
there is no per-call object copy. WK cohort membership selects candidates;
this configured execution is not a new uniform WK census or a causal admission
gain, and supplies no claim of reaching80%.

Each version is one multi-entry BPF ELF. Version two applies ordinary O3 to
the same source, retaining symbol names in its separate object. Shmem/helper
code and calls lower together, preserving the compiler's scalar argument
profile. Source writers are static subprograms checked in their actual typed
entry context; read helpers retain their independently checked global
interfaces. The constant drop body folds into its adapter: its ten-slot
program has one function, so it is not independently checked as a global in
this execution. Proc and shmem entries have four and seven functions.
Direct calls bind within each immutable object; ordinary calls perform no
symbol/version lookup. Both versions use the same BTF types and unchanged
data layouts; this does not test an incompatible interface version.

## Typed L1 entry and compiled runtime

The earlier fmod_ret interface refuses inode policy and treats a zero result
as continuing the native body. It cannot implement these callbacks. Kernel
commit `afcb9745d94aecc2c106f8908342d2ff27172d3b` adds a distinct generic
`BPF_TRACE_REPLACE` attachment. The existing fmod_ret policy remains unchanged.
The new attachment requires a privileged component, a real native BTF function,
a non-sleepable context, x86-64 and a scalar integer (up to eight bytes) or
void result. Pointer and aggregate results require separate contracts and
refuse. Existing noreturn/target restrictions remain in force.

The attachment is exclusive with other callbacks/extensions and IPMODIFY
sharing at that target. It uses existing x86 trampoline return-entry-result
and skip-frame flags, without calling the native body. Zero is an ordinary
return. Normal kernel-stack entry/exit protects non-sleepable execution; it
does not use tracing's recursion-skip zero result, which would change nested
body calls. Existing tracing kinds keep their original recursion behavior.
There is no new JIT emitter, verifier analysis, private stack or budget.
Necessary attachment/context/return-kind checks change; this is the L1 kernel
with generic typed-entry support, not an unmodified stock-kernel experiment.
Memory/type/write-authority checks are preserved without blanket trusted
pointer promotion or selected-symbol exceptions.

`load.c` now passes generated field declarations to BPF_PROG_LOAD through the
existing syscall-program helper. The shmem source retains its exact
per-function four-byte write permission (image BTF45086, offset4). Missing
permission or assigning it to the adapter instead refuses EACCES. Separate
observation maps preserve exclusive component ownership; only the owning
program writes them. Eight worker TIDs are initialized before program load;
no external writer mutates an owned observation map during execution.

New compiled `tracing_set.c` owns a bounded publication journal. One serialized
cold owner retains all descriptors. It checks the expected set epoch, binding
states and epoch capacity, records old descriptors, and synchronously updates
members in order. A failed member reverses already changed members in reverse
order. Complete reversal leaves the set epoch unchanged and IDLE; individual
binding epochs advance through apply/reverse and are not rolled back. Recovery
failure retains the applied cursor and blocks another publication until retry.
That recovery-failure branch is implemented, but allocation/patch/reverse
failures are not injected here. Each root has a closed immutable call graph
and compatible shared state. This is per-root publication, not one atomic
view across all roots for an enclosing native caller or a layout transaction.

L1 reuses the existing synchronous update/detach sequence: publication under
the trampoline mutex followed by Tasks RCU, ordinary RCU and Tasks RCU grace
periods. Compiled policy commits its set epoch only after all member updates
return. Final registration inverses stop entries and drain callbacks before
descriptor cleanup. This is the runtime's actual registration ledger; source
callback/timer/work discovery and migration of those registrations remain open.
There is no journal lookup or switching counter in ordinary Linux calls.

## KVM evidence and cost

Final raw output is `results/rt-native-entry-20261014-14/`. Each separate guest
uses four vCPUs and1 GiB. BusyBox runs16 iterations of tmpfs write/copy/compare/
read/unlink and proc reads per trial. The explicit differential writes, reads
and unlinks32 live files per trial. Eight precreated workers each enter one
old shmem callback; a bounded diagnostic loop delays it while publication
starts. First/last version markers agree after all eight whole calls. Fixture
counters/TID checks and the deliberate hold are instrumentation, not runtime
policy or source changes.

Each refused trial applies member zero then supplies its program as the
incompatible member-one target. The kernel refuses EINVAL; compiled reversal
restores all three program descriptors, IDLE state, zero applied cursor and
unchanged set epoch. Correct trials then publish epochs2 through9. Subsequent
ordinary opens leave all retired-version observation structures unchanged.
This verifies these code-only histories, not arbitrary reader/reference
reclamation or atomic all-root publication.

[Counts](data/counts.csv) finish at904 drops,388 proc decisions and1,872
shmem opens in each version:6,328 completed entries total, all conserved.
Observed proc returns are zero; observed drops are one and shmem opens zero.
The unobserved nonzero proc/error-open paths receive no coverage claim.
Every shmem callback reads back the live `FMODE_CAN_ODIRECT` bit after the
original writes it; all bad counters stay zero. This is real in-place file
state, not an independent proof of complete filesystem ownership/lifetime.

[Nineteen controls](data/controls.csv) cover missing component permission,
sleepable/non-function/pointer-return targets, the old inode fmod_ret policy,
missing/wrong-function field authority, duplicate exclusive binding, and eight
stale group epochs with complete journal preservation. A separate diagnostic
literal-zero rseq program temporarily changes actual -ENOSYS to0 and restores
-ENOSYS after its synchronous inverse. It distinguishes full replacement from
fmod_ret fall-through. It is explicitly not Linux translation, is removed
before the filesystem group binds, and earns no source-execution credit.

[Program readback](data/programs.csv) reports10/62/210 slots for version one's
three entries and10/62/212 for version two, with JIT bytes67/376/1,199 and
67/376/1,209. [Verifier work](data/verifier.csv) is9/71/4,028 versus9/71/4,035;
the compiled manager processes2,118. Every limit remains1,000,000. The
diagnostic zero program processes two instructions. LLVM18.1.3, separate
frozen source/runtime compiler recipes and actual objects/source snapshots
are retained in the raw work archive; restored compiler records describe
original bundle inputs, not the image used for this execution.

[Timings](data/timings.csv) distinguish full synchronous work from ordinary calls:

| Observation | Minimum | Median | Maximum |
| --- | ---: | ---: | ---: |
| Three-entry update |731.530 ms|1,361.357 ms|1,386.096 ms|
| Refusal plus partial reversal |903.556 ms|911.439 ms|919.567 ms|
| Native ordinary open/close |484.7 ns|493.4 ns|613.1 ns|
| Compiled ordinary open/close |622.7 ns|652.6 ns|833.5 ns|

Ordinary samples are eight batches of256 calls in each guest. The159.2 ns
median difference includes the real entry trampoline, source compilation and
diagnostic atomics/checks; it does not isolate switching machinery or establish
zero cost. Switch latency includes deliberate held work and three sequential
callback-draining updates. No publication-instant latency is inferred from
this synchronous return time.

The earlier full rseq switch/removal replay is
`results/rt-native-entry-rseq-regression-20261014-01/`.
[Its130 checks](data/regression-checks.csv) pass, including eight switches,
eight held removals, stale inverses, retained descriptors and native windows.
[Both original source executables](data/source-regression.csv) remain equal to
the earlier image's run. This separate regression keeps its own cases/workload
counts and contributes no extra filesystem entries.

## Image, attempts and remaining work

The executed image is `.build/rt-native-entry-20261014-01/image-final`, bzImage
SHA256 `a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`.
Image attempt01 retains the exact eight changed source files against kernel
base `db1c360d9f9d05aafb2942eb63e0d286b59e5f0c`; all eight match the committed
patch. Four native tracing objects are rebuilt and the original thin archive
is linked in place. No canonical IR, BTF or image is copied. The reused Linux
version object/date is not this source commit's identity. Checkpatch reports
zero errors and zero warnings.

[Attempts](data/attempts.csv) accounts for every raw root in this step. Image01
compiles all four objects then stops on an archive-suffix mismatch; image02
corrects the unique suffixes and completes. Preparation runs01–08 retain
unresolved module assembly, ambiguous header selection, retired input,
configured file mismatch, missing helper closure, separate-lowering profile
refusals and a C++ state-name diagnostic. Runs09/10 boot both guests but
attach no filesystem group: the standalone global writer correctly refuses
erasing typed write authority, then version-two renaming leaves its source
permission absent. Static source subprograms in the actual typed context and
separate objects with unchanged source symbols repair those boundaries.

Run11 completes the first full differential. Run12 retains the correct -13
missing-authority refusal while its diagnostic expected -22; it stops before
the filesystem group binds. Run13 corrects that expectation and completes all
controls. Run14 adds ordinary-call measurements and repeats the full test.
Raw failures and source revisions remain compressed with each attempt; none
are counted as final admissions or source execution. Expanded owned work is
compressed and removed only after this analysis and extracts are pushed.

The group advances actual BusyBox replacement from the previous stateless
rseq entry to three state-reading/writing filesystem callbacks. It does not
finish the full effect ledger, wait/interrupt handover, complete object/alias
ownership, all-user layout migration/rollback, physical code/storage freeing
or80% BusyBox coverage. The earlier generated migration machinery stays
resident and measured separately. Next runtime work must connect these live
entry registrations to complete state/user ownership before changing a live
layout, and extend verified groups as WK's open-boundary cohort grows.
