# A separated shift pair becomes one ordinary MOV32

One additional pair in the composed cputime body can fold after allocation
without changing its frame. The new C++ scan crosses an independent shift on
another register. This is a compiler code-generation result, with no new
per-call timing study or whole-set speed ranking.

Raw: `results/proto-sched-separated-word-moves-20261016-01/`.
Both names remain own-admitted and closure incomplete in WK's latest completed
032528Z scheduler table: 562 compiled/209 own-admitted/75 closure-complete of
827. The 051102Z refresh is pending at readback. RT's retained source cohort
is older and prepared independently; no whole-scheduler batch is repeated.
[Inputs](identities.csv), [cohort](cohort.csv).

| Body/form | JIT instructions | Bytes | Spill slots | Stack accesses |
|---|---:|---:|---:|---:|
| cputime, allocated control |362|1167|9|20|
| cputime, adjacent selection |358|1143|9|20|
| cputime, separated selection |357|1138|9|20|
| vruntime, allocated control |189|707|2|4|
| vruntime, either selection |185|686|2|4|

The extra source sequence is r7 left shift by 32, r2 left shift by 32, then
r7 logical right shift by 32. Keep r2's instruction in order, delete the r7
left shift and replace the r7 right shift with w7=w7, defining zero-extended
r7. This low-word extraction is on the small-divisor arithmetic path.
[Exact machine window](crossed-window.csv). All other machine opcode counts,
embedded source IR, calls and memory operations stay equal. The JIT loses two
shifts and gains one MOV32 relative to adjacent selection; every other counted
instruction category stays equal. Vruntimes normalized JIT code is unchanged.

Five cputime pairs fold versus four adjacent, four vruntime pairs stay four,
and the complete quotient/remainder scalar fixture gains a second fold.
The final cputime body still has 357 static instructions versus native 61;
vruntime has 185 versus native 32. Source checked reads/NULL failures, two
native lock calls, expanded arithmetic and the old divider fallback remain.
No new saved state or call-path instrumentation is added. Syntactic returning
two-divide path bounds change 163–266→162–266: they exclude fallback cycles
and native callee bodies and ignore scalar correlations. This is no measured
instruction trace or cost in ns. [Path counts](paths.csv).

A remaining r7 pair spans machine blocks bb.20→bb.36. The right-shift block
has four predecessors. This pass stays within one block; it establishes no
all-path reaching-definition/non-interference fact for that join. Its complete
retained machine window is extracted beside the report. Removing it requires
a separate compiler rule, not deleting a source condition or assuming a path.
[Remaining shape](remaining-shape.csv), [window](remaining-window.csv).

The 17 legal controls run against both rules: 34 checks pass. They cover
independent writes/COPY/load, intermediate full/partial reads and writes,
a call preserving the projected register, assembly, wrong/signed shifts and
disabled ISA support. These are LLVM machine controls, not admitted synthetic
kernel bodies. An initial expectation that an independent MOV_rr would be
crossed fails: its LLVM 18 descriptor reports unmodeled side effects. Keep that
barrier, correct the expectation and add a distinct generic COPY positive.
The initial assertion, compiler diagnostics and repair note remain raw; no
compiler rule is relaxed to satisfy that test.

Six KVM guests finish: source dumps, separate native arithmetic, three compiled
arithmetic forms and the BusyBox switch. Six source loads/four switch copies
admit, two functions each. All three scalar forms retain nonzero BTF and match
every full quotient/remainder field of 65,536 native DIV records each:
9,908 zero-high/4,942 small-divisor/50,686 normalized, all 32 shifts. Three
invalid fixture controls preserve their rejection and untouched output words.
This validates the scalar divider/projection composition, not full scheduler
state or a newly measured combined product/divider Linux call.

Both transformed objects bind together at activation, update and restoration,
with one journal, zero errors, BusyBox CPU-hotplug/RR work and six actual
matching entry-byte checks. Eighteen unchanged direct incoming edges from
12 complete native callers reach the entry and one patched JMP into JIT.
All native/JIT/caller/callee instructions and ordered edits are retained.
Conditional native lock/preemption slow paths are shared source work and are
not priced here. This two-member subset adds no active member or source-hit
coverage to RT's reported 139. Publication synchronization does not establish
whole-call quiescence or safe retirement of suspended frames.

The normal/early restart is exact; the after-allocation restart has only the
previously observed bijective aligned eight-byte spill-offset permutation.
It is loaded as the unchanged paired control. Source IR comparison ignores
only ModuleID/predecessor comments, and all source memory/call/loop counts stay
equal. No product/kernel/verifier/JIT change occurs. The inherited 2048 cap
remains diagnostic pending upstream-256 replay; the few-ns target remains open.

[Finished raw output retired after push](cleanup.md); canonical inputs remain,
and PX2 retains zero owned `.build` trees.
