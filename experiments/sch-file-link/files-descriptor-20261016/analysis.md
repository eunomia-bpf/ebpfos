# Replay the remaining scheduler files

**scheduler212/827 linked in place (+12);254 bindings active together.**
Core85/331, fair16/87, rt5/42 and deadline15/76.
[Every source file](files.csv), [all827 originals](functions.csv).
No file is complete; the retained compiler checkpoint remains778/827.

Raw: `results/sch-files-descriptor-20261016-01/`. After core's committed
descriptor replay, prepare fair, RT, deadline and the other19 files in that
order through the same existing compiler/linker. All364 preparations are
recorded:109 emit, including one already resident sched_balance_trigger;
108 distinct new candidates are offered. File preparation counts and offered
prefixes are in [preparations.csv](preparations.csv). The current-source
per-CPU NULL experiment started later and is not used by these objects.

Three owned four-vCPU/2GB KVM boots run the separate native oracle, positive
activation and forced workload failure. Both compiled arms bind254, retain
all242 residents, refuse96 candidates and restore254, with zero controller
or cold-link errors. All9,878 entry-byte observations match.
[Arms](arms.csv), [byte counts](entry-bytes.csv). All44 positive and38 forced
complete workload blocks equal native's2; the320-byte forced tail receives
no complete-block credit. [Workload](workload.csv). Individual function hits,
return/state comparisons and per-call costs remain unmeasured. Calls retain
one direct entry JMP. The image's historical2,048-subprogram cap is unchanged.

The new originals are __finish_swait, __prepare_to_swait, finish_swait,
prepare_to_swait_event, prepare_to_swait_exclusive, do_wait_intr,
do_wait_intr_irq, finish_wait, prepare_to_wait_exclusive, bit_wait, bit_wait_io
and sched_getaffinity. Swait is7/10, wait8/26, wait_bit3/17 and syscalls8/39.
Fair, RT and deadline advance preparation but gain no links in this replay.
No unsupported result ABI, missing target set, source/image layout mismatch,
typed-store permission or native argument contract is bypassed.
[Exact remaining stops](preparation-causes.csv).

RT can consume `current-functions.json.gz`: all254 object/owner-table triples
remain available. `inputs.zip` retains all364 inputs and109 emitted products.
Core's already pushed build has been removed after checking all242 handoff
entries and archiving its filtered preparation inputs;
[cleanup receipt](core-retirement.csv). The current shared build remains
only for the active NULL-check comparison, then will retire after publication.
P/SC retain native exports, layout and dispatch work; U/V retain memory,
reference, nullability and bounds obligations. No whole-image batch, kernel
change, verifier change or budget change was made.
