# Costs for newly witnessed originals

Eight longer native/compiled KVM boots in both run orders pass all **264 checked
windows**, retaining 1,621 call samples with zero recursive observer misses.
Both bindings activate and restore. Each function has six common non-suspended
classes across the two repeats. The latest committed ledger still has 274
witnessed names: **198 have body comparisons, 202 have compiled samples and 209
have active bindings** across separate protocols. Two further names have
matched suspended wall spans; 76 lack a body price. RQ2 remains incomplete.
[Functions](scale-functions.csv), [repeats](scale-function-repeats.csv),
[current coverage](../../../../../experiments/eval/overhead/scale-current-coverage.csv), [counts](../../../../../experiments/eval/overhead/scale-current-coverage-summary.csv).

All 1,536 group-sort requests, 768 ramfs cycles and 768 palette writes/readbacks
pass in these longer runs, alongside the ordinary jobs. gid_cmp observes 11,736
actual entries in each observed boot; the sampling period and 128-record
per-window reservoir retain 384. Each observed palette boot sees all 96 entries,
retaining 18–25. There are no unpaired, migrated or failed-read samples. These
are sampled distributions, not a record of every completed call.
[Counters](scale-counter-totals.csv), [all windows](scale-workloads.csv).

gid_cmp has rounded native/compiled medians of 30/30 ns in both repeats. Its
actual JIT root grows from eight native instructions/22 bytes to 27/74, with two
compiled checked-read calls. The palette root grows from 39/121 to 75/275,
with four checked reads, four explicit NULL guards and ten native boundary
sites: five port writes and five I/O delays. Native code has inline port writes
and five delay calls. Neither compiled root has loop state, an outlined loop
frame or a JIT loop-check call. These are static instruction/site counts, not
dynamic event counts. Palette body medians are 2,044,534/2,108,925 ns and
2,141,185/2,144,884.5 ns. The large hardware work and repeat spread prevent
assigning those gaps to a nanosecond cost per check or call.
[Code counts](scale-code-counts.csv), [decoded edges](scale-code-edges.csv).

Probe-free compiled/native whole-job ratios are 0.986–1.001 for BusyBox,
1.098–1.115 for files, 1.070–1.121 for pipes, 0.981–1.004 for process creation
and 1.005–1.039 for the new combined job. These measure this pair of replacements
with all other functions native, not the total cost of an eBPF kernel. Observed
and ordinary windows stay separate; no tracing cost is subtracted. The latest
main comparisons and helper diagnostics now total **116 KVM boots/1,956 checked
windows**, excluding pilots, admissions and refusals.
[Workload ratios](scale-workload-ratios.csv), [observer disturbance](scale-observer-cost.csv).

Fourteen report tables replay byte for byte, 16 native/JIT roots are decoded,
18 distinct existing report controls pass and four input archives pass CRC.
The old 266-name coverage tables replay unchanged; the 274-name union is a
separate table with a separate witnesses price column. Actual bodies, prepared
IR and writer tables are retained in the selected derived archive. The main
`primary/` raw directory includes consumed inputs, sources and compressed KVM
output; `report-inputs.zip` freezes the report modules and decoded text.
[Readback](readback.csv). Source annotations added: **0**.

## Pilot and source attempts

The four-boot pilot reaches two of the eight names added to the linked-function
ledger: gid_cmp and vga_set_palette. Both compiled bindings activate and restore;
all 44 workload windows pass against separately booted native Linux. The pilot
retains 283 call samples, with one common class per function. These pilot prices
are separate from the longer comparison. [Pilot counts](pilot-summary.csv),
[actual functions](pilot-functions.csv), [repeat prices](pilot-function-repeats.csv).

The new C++ workload sorts sixteen supplementary group IDs through 64 setgroups
requests in a child and checks every returned ID. It performs 32 ramfs
mount/write/read/unmount cycles with exact eight-byte values, and 32 unchanged
48-byte console-palette writes with full readback. Every pilot boot performs all
32 palette writes. BusyBox scripts, file and pipe transfers, process creation
and the other existing jobs remain in the comparison. Output hashes agree.
Both forms use the same monotonic clock with TSC clocksource readbacks, four
CPUs and 4 GiB. [All windows](pilot-workloads.csv).

Six candidates have retained lowered source; four emit. Two other candidates
compile from configured Linux C but fail to load because their real callees
mutex_unlock and rcu_qs are unregistered on this image. This is a real dependency
failure, with no verifier instructions checked. Of the four emitted candidates,
copy_from_kernel_nofault_allowed fails on an opaque pointer argument whose size
the verifier cannot determine; umount_check fails the running image's result
type check. Neither receives compiled execution or timing credit. The two other
retained candidates stop at source layout or an unmet argument contract. A
second retained P source for the BPF load-check helper still fails logical
argument layout. [Every attempt](source-outcomes.csv),
[actual pilot load results](pilot-admissions-00.csv).

Tracing the refused no-fault predicate in the native pilot causes 2,294 recursive
observer misses. They are recorded rather than treated as completed samples;
the active pair has zero such misses. The longer run offers timing only for the
two admitted bodies and keeps explicit failure rows for the other six. It does
not trace the refused predicate, whose observer can trigger its own native
no-fault read. [Observer losses](pilot-observer-loss.csv),
[sampling counters](pilot-counter-totals.csv).

Pointer joins equate NULL state, not the values stored in kernel objects. The
group input arrays and console request bytes are fixed and checked by the
client, but individual internal comparison pairs and console state are not
joined byte for byte. Pilot spans therefore describe these workload cohorts;
they do not establish a causal cost for identical mutable pointees. Equal
rounded 30/30 ns group-comparison medians are not a zero-cost proof. Console
spans include actual hardware work and are about 2 ms in this pilot. Body probes
exclude the entry binding jump and include their own tracing cost. Ordinary
workload arms have no call probes.

The new 274-name scope keeps the original 266-name reports unchanged. Recovery
and reporting accept an explicit scope file; their default is still the old
scope. The source tests reuse the landed result-width fix and checked field
identity handling. There is no new compiler rule, native registration, verifier
change or source annotation. LLVM 18.1.3 targets BPF; the inherited L1 Linux
7.1.8 image has the approved pointer-store/global-call extensions and existing
2,048-subprogram/one-million-instruction limits, rather than claiming upstream
kernel identity. These are partial-kernel comparisons; RQ2 remains incomplete.

Raw: `results/u-overhead-witnesses-20261019/`. It retains preparation commands
and compressed failures, both BPF-source attempts, configured-source results
and its one admission-test KVM boot, and `pilot/` with four separate timing
boots, consumed inputs, actual source dependencies and output. `derived-inputs.zip`
keeps only selected lowered source, prepared IR, objects and authority tables;
`field-tool-source.tar.gz` records the rebuilt tool's source dependencies. The
canonical whole IR, BTF and images are referenced in place. [Readback](pilot-readback.csv).
