# Serial-status and kernel-log entry costs

Eight separate native/compiled KVM boots in both run orders pass all 24 checked
windows. Both bindings activate/restore, with 3,072 retained call samples and
zero observer recursion losses. io_serial_in and prb_next_seq each have six common
non-suspended real-entry classes. Together with the broader corrected profile,
all eight components affected by the native return-width repair now have fresh
matched comparisons. [Functions](scale-functions.csv), [repeat costs](scale-function-repeats.csv),
[actual counters](scale-counter-totals.csv), [all eight refreshed names](../native-result-width/fresh-comparisons.csv).
This refresh adds no new distinct function beyond that broader profile: the
union remains 196/266 common, 200 sampled and 207 active across separate protocols,
with two more suspended-only comparisons. RQ2 remains incomplete.

The C++ client makes an initial TIOCMGET serial-status query and 128 further
queries, checking each against the initial value (16,742 in every boot). It then
performs 128 unchanged pipe-limit writes/readbacks, kernel-log end seeks and
same-mode sysfs changes. Across 24 windows all 3,096 modem queries and 3,072 of
each control request pass. Native Linux boots separately with identical requests;
checked output hashes agree. These regular ioctls and seeks reach the real
helpers, without a direct artificial helper call. The shared monotonic clock
has TSC readbacks before and after every boot. Pointer joins match NULL state,
not mutable object contents. [Every window](scale-workloads.csv).

Observed io_serial_in native/compiled body medians are 15,761/16,005.5 ns and
15,840/15,940 ns; port-I/O hardware work is inside those spans. prb_next_seq is
50/50 ns in both repeats, a rounded traced observation rather than a zero-cost
proof. Sampling observes every entry but retains at most 128 records per CPU
and window: twelve serial calls have no retained timing record across the
observed boots. The reservoir can replace an earlier record, so these are not
identified as initial or final requests. No unpaired, migrated or read-failed
record occurs.
The kernel-log helper retains all 1,536 observed calls. [Counters](scale-counter-totals.csv),
[retained distributions](scale-retained-distributions.csv).

Actual JIT versus static native ELF roots grow 9→37 instructions/27→148 bytes
for io_serial_in. The compiled root has one NULL guard, one byte-result mask and
one native port-read boundary. prb_next_seq grows 26→50 instructions/75→161 bytes,
with one NULL guard, one boolean-result mask, one real native callee boundary
and one JIT loop-check site. It has five IR loop-state mentions and zero outlined
loop-context bytes. The real callee remains _prb_read_valid in both forms.
[Code counts](scale-code-counts.csv), [decoded edges](scale-code-edges.csv).
These static sites identify added checks, boundaries, loop work and code growth;
there is no dynamic trip-count or callee-span measurement that prices each cause.
No ordinary entry-binding cost is isolated: that jump precedes the call probes.

Probe-free whole-job compiled/native ratios reverse 0.683→1.280; observed ratios
are 0.871→1.760. The mixed jobs and shared-host variation cannot support a fixed
compiler tax or speedup claim. All repeats stay visible and no probe cost is
subtracted. [Whole-job ratios](scale-workload-ratios.csv), [probe disturbance](scale-observer-cost.csv).
Earlier compiler prices and the broader eight-component profile remain separate.

Fourteen report tables and both code tables replay exactly. Twenty compiler
controls, 18 distinct report controls and four archive CRC checks pass; previous
coverage columns are unchanged. [Readback](readback.csv). The preceding four-boot
pilot passes four windows and retains 512 samples/two common classes, with its
prices kept separate. [Pilot](pilot-summary.csv). Main comparisons/diagnostics
now total 108 KVM boots/1,692 checked windows, excluding pilots, admission and
refused attempts. Source annotations: **0**. No new compiler change follows
995de65d1; containing WK acceptance remains pending. Verifier checks/budgets and
native registrations are unchanged.

Raw is `results/u-overhead-serio-20261019/{serial-pilot,serial-primary}/`, including
actual sources, binaries, authority, commands, clocks and compressed KVM output.
The parent retains `serial-controls-manifest.json.gz`, `affected-inputs.zip` and
`serial-report-inputs.zip` with exact report modules and decoded native/JIT text.
Canonical whole IR, BTF and images are referenced in place. This is a bounded
partial-kernel comparison, not a completed eBPF-kernel cost or an internal-state proof.
