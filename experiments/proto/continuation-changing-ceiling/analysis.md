# Entry batching does not change the measured Linux observations

Raw: `results/proto-continuation-changing-ceiling-20261012-01/`. Frozen sources,
shared cut, selected IR, objects, complete entry/read traces, commands and
verifier/guest logs remain compressed. Builds, both guests and extraction
pass on the first attempt. The inherited unused-main warning and nonfatal
libbpf token diagnostic remain raw. Scratch is archived and read back before
removal, after push. The prior object at
`results/proto-continuation-runtime-ceiling-20261012-02/1000.o.gz` is read in
place solely for executable-section comparison; no historical execution is
counted as new evidence.

The [field-ceiling prototype](../continuation-runtime-ceiling/README.md)
kept its selected ceiling fixed through each source call. This experiment
changes it between pending resumes. It reuses the compiler unchanged and
builds one dynamic object, then loads five fresh instances for different
schedules. Historical selection remains `strpbrk`, WK rank 20 with 12,263
recorded compiled callers in `wk-20261011T175901Z`. Only this named leaf is
extracted from canonical IR read in place. No whole-image batch or product
admission gain is measured.

Actual identities: Clang/LLVM 18.1.3, BPF v3, native x86-64, C++ with the
libbpf C API and canonical `libbpf-current-cc0b.a`. QEMU 8.2.2 uses KVM with
four CPUs and 1 GiB. Both fresh guests report Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, #63, GCC 13.3.0, October 3. Image SHA-256:
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This retained stock-verifier diagnostic image predates newer typed-store and
global-argument extensions. Kernel code, verifier semantics and budgets stay
unchanged.

The compiled entry loads its full 64-bit ceiling once, checks 1–128 before
narrowing, then uses a 32-bit loop counter. Each call executes the global
handoff helper: one source step, pending record copy, old-phase invalidation
and destination selection. The ceiling lives in separate source/diagnostic
storage, not either source continuation record. Before each source entry the
native controller chooses a ceiling, resets diagnostics and updates that
storage map. It does not update either record between pending resumes.

All five loads use the same object. Each complete log independently validates
handoff, step, reader and copy; step/copy arguments retain nullable 80-byte
bounds. Every load reports 2,592 processed instructions under the unchanged
1,000,000 limit, 61 total/40 peak states, 290 loaded slots and 1,473 JIT bytes.
The 1,936-byte helper text and 240-byte entry equal the previous object's
executable sections. BTF CSVs repeat the same five definitions and 36 record
field rows for each loaded instance. Records stay 80 bytes; source/diagnostic
storage stays 25,672, with total map values 25,832 excluding overhead. Stack
reports stay zero for entry/step/copy and eight bytes for handoff/reader.

The five schedules are fixed 128, alternating 1/128, alternating 128/1,
repeating 1/8/32/127/128 and deterministic varying values 1–128. The last uses
unsigned 32-bit mixing of case number and source-entry number. The report
reconstructs every selected value independently and checks the complete
binary entry trace against it. Each event contains case/instance identity,
entry number, ceiling, actual inner count, return status, accumulated
handoffs, active phase and result word. Pending events must consume exactly
the selected ceiling, retain phase 1/2 and keep `0xdeadbeef`; the final event
must use only the remaining steps plus completion and retain phase 3 with the
actual returned pointer. The analysis checks both the schedule and execution.

Fresh native execution checks original and observed Linux on 1,961 inputs.
All five schedules match 9,805 pointer results, both unchanged arrays and every
event in 2,317,850 ordered reads. Each performs 458,425 handoffs and 464,308
inner calls including completed/invalid re-entry controls. The 44,271 source
entries contain 34,466 pending returns and 30,974 ceiling changes. Pending
phases include 3,427 phase-one and 31,039 phase-two checkpoints.

The longest case, input 1832, completes 261,631 handoffs and 261,634 reads in
every schedule. Source entry counts differ: 2,044 / 4,058 / 4,057 / 4,420 /
4,075 in table order. These are real different suspension points, with equal
source observations. NULL accept is tested only with the two source-valid
empty inputs. Completed/invalid re-entry controls also pass.

All 2,311,735 executing-address comparisons, 2,321,540 selector checks,
63,881 inactive-phase checks and 34,466 last-copy comparisons pass. Total
outer entries include 19,610 completed/invalid controls beyond the source
entry trace. Intermediate records are overwritten and not individually
byte-compared; full records at equal step counts across schedules are not
compared. Exact read order, results, step totals, phases and pending sentinels
are checked. Source reads still use stock `bpf_probe_read_kernel` rather than
typed direct kernel loads. Native re-entry, CPU/context retention, typed
source authority/lifetime, faults and concurrent switching remain open.
Changing the field during an entry is not tested. The measured schedules
supply finite behavior evidence, not a proof for arbitrary schedules or
Linux loops, and no timing or cycle result.
