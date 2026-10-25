# Closing compiled entries while existing Linux calls drain

The next product runtime part couples admission closure to execution-record
production in `runtime/link/compiled/execution.c`. `begin_bound` selects the binding's
code version and reserves a pending segment under the same inventory writer.
`close` uses that writer to exclude subsequent entries. Existing segments can
still activate, suspend, resume or complete while admission is closed. The
abort operation `reopen` checks the expected binding and releases admission
without copying an earlier inventory or restoring component state. It cannot
publish a replacement version.

The first target remains Linux's windowed min/max tracker, selected from WK's
closure-complete function table in [the selection analysis](selection-analysis.md).
This measurement exercises the original `minmax_running_min` and its private
helper, with two calls sharing each object's live samples. Linux networking
callers remain outside the canonical NET-disabled configuration. Source bodies
are reused unchanged from the earlier small selected IR; no networking or
whole-kernel execution is claimed.

A closed-entry fast check returns `-EAGAIN` without changing the slot or
inventory generation. This prevents arriving work from repeatedly invalidating
a completed drain inspection. The check repeats after claiming the writer,
covering closure between the first read and reservation. A successful entry
retains its selected version in its pending record before acquiring affected
objects or entering source code. Binding and inventory lifetime/membership
are supplied by their owner; every entry into this protected domain must use
this protocol. The unbound primitive requires an independent entry permission.
Writer attempts remain non-sleeping and can refuse for retry outside the
component; nested contexts must not spin while preventing their writer from
resuming. Ordinary source calls acquire no admission checks or record updates.

Final raw is `results/rt-admission-closure-20261012-06/`, untracked and compressed.
[Key CSV](admission.csv), [complete observations](admission-cases.csv) and
[timing samples](admission-timings.csv) are below one megabyte each. They include
failed attempts and the two regression runs:
`results/rt-admission-boundary-regression-20261012-01/` and
`results/rt-admission-drain-regression-20261012-01/`.
`extract_admission.py` checks the complete native/compiled observations and
extracts the actual verdicts, identities, admissions and timings.

## Actual entry schedule and separate native comparison

Each of eight trials starts three actors on CPUs 1, 2 and 3, with the observer
on CPU 0. Two actors reserve execution slots, run the first original Linux
call, then hold before their second source call. The third actor remains in
an actual entry prelude before reservation. That prelude holds only stable
request scalars; it has selected no code binding or component object.
Stock `bpf_loop` runs the compiled test-delay callback. It supplies no native
pause or product admission policy. Native mode uses a bounded C callback loop.
Timeouts fail the test rather than completing truncated source work.

The compiled control entry closes admission and its scanner still sees two
blockers. Releasing the third prelude causes reservation to refuse `-EAGAIN`,
without changing its slot, source state or inventory generation. The test
retains that request for retry. Thirty-two further entry attempts refuse,
with the complete runtime and source data unchanged. A wrong-version abort
refuses `-ESTALE` and preserves closure. The two already admitted actors finish
their second direct Linux calls while admission stays closed; joining them
reduces blockers two→one→zero. Thirty-two more attempts refuse without changing
the zero snapshot. Abort reopens the original binding and preserves all
post-drain source state. Retrying the retained request then runs its two source
calls exactly once. There is no compiled scheduler queue in this fixture:
`-EAGAIN` hands the stable request back to the test harness for retention/retry.

Every supplied entry context deliberately carries an obsolete version hint.
The compiled reservation ignores that hint and selects the live binding under
the writer. The resident min export's real program/BTF/function description is
the compiled version label; the owning libbpf object remains open. Native mode
uses a symbolic label. Complete CSVs normalize only whether each record's label
matches its actual binding; raw compiled IDs are retained. No label is an
executable capability, and no old code is retired here.

Separate native and compiled KVM guests both produce 240 complete observations,
48 original Linux calls, 520 denied entries and eight stale-abort refusals,
with zero assertion failures or differences. Inventory generations finish at
192 and each slot's reuse identity reaches eight. Checked locals survive the
held segments. Inspection remains an observation, not permission to patch or
free code. Reopening does not undo source calls completed during the drain.

## Counterexamples and admission evidence

Attempt `-01` stops on the host: the original WK run/archive and earlier RT
source directory have been removed. An earlier RT work archive retains the
same frozen compiler tools and recipe, and the final earlier boundary run
retains the selected min/max IR. The orchestration now restores only compiler
members from that compressed work archive. Canonical IR, BTF and kernel images
are read in place; no whole-image batch runs.

Attempts `-02`, `-03` and `-04` each execute a native KVM guest and report nine
failed assertions. The scanner refuses the third, never-used slot because its
kind is still zero. Its tuple is version 0 / holders 0 / kind 0; the old scanner
returns `-EOPNOTSUPP` with one record remaining, including after both active
calls finish. Byte-level diagnostics establish that denied entries have not
changed state. The failure is the missing empty-slot representation, not an
arrival mutating the snapshot. The product scanner now accepts only the
all-zero unused record. An unused kind with any version or holder, unknown
kinds and unsupported holder bits still refuse. The existing 69-case drain
regression verifies those refusals and complete/incomplete/changed inventories;
all 352 observations and 138 original source calls match in separate guests.
The existing boundary regression also passes all 117 observations and 48
source calls, including stale completion while a reused slot is active.

Attempt `-05` passes the corrected native schedule, then the compiled worker
load returns `-28` (`ENOSPC`); no compiled source workload runs. Its rotating
level-two log contains exactly 8,388,607 bytes, ending at 283,261 processed
instructions with the unchanged 1,000,000 limit. The complete controller log
shows 624 processed instructions. This is a failed load, despite named
successes in the worker's surviving tail. Attempt `-06` changes only observer
logging to level one. The emitted BPF object is byte-identical to `-05`.
Both entries load successfully; the worker's complete compact log is 188 bytes
and the controller's is 180 bytes. No verifier rule, bytecode or proof budget
is changed to recover admission.

The final runs use LLVM 18.1.3 and WK `20261011T235356Z`'s retained passes,
restored from `results/rt-boundary-records-20261012-01/work.tar.gz`. All source
units in the known test closure are assembled before lowering. General
separate-object logical/actual ABI packaging remains open as recorded in
[the boundary analysis](boundary-analysis.md); no typed import check is bypassed.
Both modes boot the same retained L1 image separately, with four vCPUs and
one gigabyte of guest memory. The image SHA256 remains
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
The native oracle executes the original Linux source compiled for x86;
the new runtime C is also compiled for x86 in that guest. C++ provides only
bootstrap, test scheduling, invocation and observation via libbpf's C API.

Worker admission processes 283,261 instructions, maximum 40 states per
instruction, 24,889 total states and 21,047 peak states. Controller admission
processes 624 instructions, maximum one state per instruction, 55 total/peak.
Both retain the million-instruction limit. The loaded worker has 1,678 BPF
instructions, 7,095 JIT bytes and eight JIT functions. Its min export is
subprogram index 5, function BTF ID 10, BTF 13, program 5. These are this run's
actual descriptions, not reusable authority or a code-lifetime proof.

## Boundary timing and remaining publication work

Eight samples per separate guest, in nanoseconds:

| Operation | Guest | Minimum | Median | Maximum |
|---|---|---:|---:|---:|
| Close entry | Native | 90 | 260 | 290 |
| Close entry | Compiled | 17680 | 18175 | 24580 |
| Release, two joins and inspections | Native | 126767 | 245077 | 1273637 |
| Release, two joins and inspections | Compiled | 152040 | 206835 | 286380 |
| Reopen after abort | Native | 60 | 75 | 240 |
| Reopen after abort | Compiled | 17330 | 18545 | 42380 |

The compiled samples include `BPF_PROG_TEST_RUN` system-call overhead; native
close/reopen invoke the C routine directly. Drain samples include different
test holds, thread scheduling/joins, observation and scans. They measure this
entry/control schedule, not ordinary-call cost or switch latency. Source calls
remain direct and contain no added bookkeeping, but a timing comparison of
ordinary calls is still unmeasured.

This supplies compiled admission exclusion and post-drain abort around real
in-flight calls in this complete test inventory. It does not discover Linux's
complete task, saved-return, IRQ/NMI or device inventory, integrate hardware
and scheduling entries, retain arbitrary queued arrivals, acquire executable
references, publish a second compiled version, patch a caller graph or retire
old text. Those are required before this becomes a safe component switch.
The selected min/max component performs no source registrations; the test-loop
callback is not evidence for a component effect ledger. Registration inverses,
BTF-generated layout migration and publication failure rollback remain open.
