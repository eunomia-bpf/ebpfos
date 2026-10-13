# Scheduler priority-list loop, 2026-10-13

Completed WK `20261013T140427Z` selects `pick_next_pushable_task` as a
compiled but rejected loop on 841 overlapping BusyBox paths. Its exact
original admission gain remains zero. Existing prototype READMEs were read
before selection; the deadline scheduler's tree search is a different source
algorithm. This experiment asks only whether the existing generic loop cut
preserves this priority-list walk and its post-selection checks.

One function is extracted from canonical LLVM 18.1.3 IR in place. The
preparation uses WK's existing `184705Z` linker, then the prototype C++ tool
reports source layouts and removes unused declarations/debug records. No
canonical IR, BTF or kernel image is copied. `results/proto-rt-pushable-20261013-preflight/`
retains the compressed selected leaf, layout report and extraction member/graph.
The extraction command uses `--members` containing only
`pick_next_pushable_task` and `--entry pick_next_pushable_task`. Its host
terminal output/session was not retained; the actual produced leaf and
selection are retained, without claiming a complete extraction receipt.

The existing C++ cut from `integer-parser-verified-steps/shape.cpp` saves
cross-block source values and replaces the taken back edge with a pending
return. It adds no source retry count or completion cap. One-step and
sixteen-step entries call the same independently checked primitive. After a
nonzero `on_cpu` read, the predecessor stores the skipped node into the loop
PHI slot before returning. Resumption goes to the original header, which
loads that node's next link, compares it with the original sentinel, and
only then reads the next task's running state. Final CPU, current-task,
allowed-CPU count, queue state and priority checks remain after selection.

The private reader records each original memory access. BPF pointers are
encoded offsets into a checked fixture map; native pointers address the
corresponding private byte storage. Native output records both the unmodified
original function body and an observed clone. The original retains all five
UD2 trap paths. The observed clone and BPF diagnostic retain their conditions,
but terminal paths record a trap and return a sentinel. This deliberately
limits equality to valid nontrapping calls; it is neither a compilation of
UD2 semantics nor a proposed trap implementation. Every measured call records
zero traps. Skipped running tasks have wrong CPU, insufficient allowed CPUs,
nonqueued state and invalid RT priority; any early final validation would
fail the comparison. All five branches remain in the admitted diagnostic.

Separate four-vCPU/1-GiB KVM guests boot the existing GCC 13.3.0-built Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63 image, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
BPF code uses LLVM 18.1.3/BPF v3 and the stock verifier/JIT on that diagnostic
image, limits unchanged. This is a different image from the selected WK run;
it is not an unmodified-upstream-image claim. Raw output, actual QEMU commands,
compiler versions, source/object snapshots and full verifier logs are
compressed under `results/proto-rt-pushable-20261013-03/`.

The original-loop diagnostic rejects at instruction 27 after 132 processed
instructions. The single-step and group admit at 318/360 with 25/31 total
states; the processed limit is 1,000,000. The objects have 188/251 instruction
slots and 996/1,281 reported entry JIT bytes. Their fixture maps are 502,496
bytes; that size includes test objects and trace storage. Named logs establish
independent step and sixteen-call group checks. The unchanged generic record
has 112 bytes and eight saved source cells; this is a static setup cost,
not a timing measurement or a state-encoding refinement.

The 384 native calls cover 0/1/2/7/16/31/63/127 tasks, eight running-state
patterns, CPUs 0/63 and forward/reverse/rotated physical list placement. Both
admitted forms match every completed result, all 25,656 ordered reads and
all input bytes in 768 comparisons. Every pending prefix is checked against
the native access history, and the result stays unwritten until completion.
The single-step form exposes 5,214 back edges, up to 127 in one call. The
group exposes 234 pending returns. Done and invalid-phase re-entry are also
checked for exact state preservation. `extract.py` independently reconstructs
the source traversal from each trace and checks the executed edge counts.
The adjacent measurement, edge, case, native and priority CSVs each stay
below 1 MB.

Attempt `-01/` completes native execution but both offered objects fail
libbpf relocation with missing `.BTF.ext` information for `observed_trap`,
before instruction analysis. The generic source-debug cleanup mistakenly
included that newly added fixture helper. Preserving its existing debug
record repairs the actual LLVM output. Attempt `-02/` accidentally started
with the same obsolete snapshot while that repair was being applied; it
completes native execution and is deliberately interrupted during the
compiled guest. The owned transport reclaims the guest, but that attempt
retains no completed compiled verdict. `attempts.csv` and its compressed
interruption note keep these separate from successful `-03/`. They are
setup outcomes, not original-loop rejections.

This result identifies the exact compiler boundary for U. Admission of the
original WK body, typed live task/list objects, locks, lifetime, same-context
compiled re-entry and faithful terminal machine instructions remain open.
No product or kernel source, verifier rule, budget, native-set entry or
KOperation is changed. Existing scheduler, timekeeping, allocator and
tree/list measurements are linked from the core handoff; the existing RT
8/32/128-entry cost measurement is reused without another run.
