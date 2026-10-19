# Costs for newly witnessed originals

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
