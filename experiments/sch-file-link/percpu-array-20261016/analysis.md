# Link a checked per-CPU array update

**cputime.c9/12 linked (+1); scheduler213/827;255 bindings active together.**
Core85/331, fair16/87, rt5/42 and deadline15/76.
[Every file](files.csv), [all827 originals](functions.csv).
No file is complete. This SCH continuation adds24 scheduler bindings:
11 core,12 waits/syscalls and this counter update.

Raw: `results/sch-percpu-array-20261016-01/`. Port PX2's measured constant
instruction-offset form into the C++ product compiler. Scan all778 retained
compiled scheduler units: one match, account_system_index_time, with an actual
ten-element integer array in the image's per-CPU layout.
[Complete scan](class-scan.csv). A switch selects ten existing instruction
displacements, keeping the original template, amount, operation, register
constraints, flags, memory clobber and ordering. Source task-time stores remain
before the update. Indices wider than32 bits, a32-bit pointer index layout,
observed tied outputs and separate symbolic offset witnesses stay out. This
avoids treating wrapped addresses as out-of-range logical indices.
[Soundness and limits](../../../docs/idioms/per-cpu-pointers.md#checked-fixed-array-instruction-displacements).

Normal entry preparation emits the original. The existing source-write
compiler derives ten eight-byte per-CPU rows plus its unchanged task-time row
before loading. [Authority](authority.tsv). Seven structural/exclusion controls,
exact repeat stability, nine WK pipeline tests and two optimizer-cache tests
pass. [Controls](controls.csv). These host checks are not execution evidence.
The body grows15 to76 ELF BPF slots; this is static size, not a timing estimate.
[Code](code.csv). WK's L1 recipe now builds/runs the generic pass after native
reconciliation/global bounds; RT accepts the same optional pass before late
NULL checks. Frozen recipes remain frozen. No per-function product case is used.

Four owned four-vCPU/2GB KVM boots run a separate native oracle, positive
activation, forced workload failure and a missing-permission control. Both
switch arms admit/link255, retain all254 residents and restore255 with zero
controller/cold-link errors or new candidate load failures. The new original
verifies after141 processed instructions. All5,478 entry-byte observations
match. [Arms](arms.csv), [bytes](entry-bytes.csv). All31 positive and25 forced
complete workload blocks equal native's2; the362-byte forced tail has no
complete-block credit. [Workload](workload.csv).

The negative guest loads identical ELF bytes with the older owner table,
omitting the ten derived rows. It refuses at the149416-byte per-CPU store
after29 processed instructions, links only the254 residents, and restores254.
[Missing-permission control](negative.csv). No authority is disabled or added
after verification. Individual source hits, return/state differentials and
per-call costs remain unmeasured. The entry path remains a direct five-byte
JMP; the source body now has an explicit index dispatch. The image retains its
historical2,048-subprogram cap; no kernel/verifier/budget change was made.

RT can consume `current-functions.json.gz`; all255 artifact triples are retained.
`inputs.zip` preserves the exact input and emitted product, and `compiler.zip`
preserves the product/inspector sources, binaries and original/transformed IR.
P/RT still need the matching native per-CPU runqueues export: its declaration
is present but the execution image has no definition;83 unresolved preparations
stop there. [Affected files](missing-runqueues.csv). P/SC retain other ABI,
layout and dispatch obligations; U/V retain typed memory/reference obligations.
After the feature push in `d10d4ab49`, the final SCH build tree was removed.
Zero SCH `.build` trees remain and all255 handoff entries still resolve to
retained artifacts. [Retirement](retirement.csv). The measured compiler is
LLVM18.1.3/BPFv4; the verifier image is Linux7.1.8, build6, Clang/LLD18.1.3.
[Actual toolchain strings](toolchain.csv). These identities do not turn the
historical2,048-subprogram configuration into pristine upstream-budget evidence.
