# Costs after correcting narrow native results

Eight separate native/compiled KVM boots in two reversed run orders pass all
264 workload windows. Every one of the eight affected bindings activates and
restores. Seven functions have common non-suspended classes, retaining 16,670
samples with zero observer recursion losses. kernfs_activate_one adds one new
body comparison; the union becomes 196/266 common, 200 sampled and 207 active
across separate protocols. Two more have suspended-only spans: 198 with some
matching span, 68 still without one. RQ2 remains incomplete.
[Functions](scale-functions.csv), [counts](scale-summary.csv),
[each repeat](scale-function-repeats.csv), [actual counters](scale-counter-totals.csv).

The [generic compiler repair](../native-result-width/analysis.md) preserves the
defined low bits of native bool/byte/short results. It fixes a real false-boolean
miscomparison that left new sysfs nodes inactive; two failed compiled trials
remain recorded without timing credit. This protocol replaces only the eight
affected graphs, with nine native result masks. Seven already had older price
rows, which remain historical measurements of the earlier compiler and are not
pooled with this corrected profile. [Every root's masks and callees](root-normalizations.csv).
No source annotation, verifier semantics/budget or native registration changes.
Containing whole-image WK acceptance of the compiler rule remains pending.

The existing ten BusyBox, file, pipe, process, memory, syscall, device,
performance, program-load and CPU-affinity jobs run three times per boot. A
new sysfs job disconnects/rebinds the guest's unused PS/2 mouse eight times,
checks the driver link/input name and restores its original bind mode, then
checks files, pipes and process creation. All 192 rebind cycles pass. Native
Linux boots separately with identical client inputs; checked output hashes
match for all windows. Ordinary boots have no call probes; observed spans
include them and exclude the entry binding jump. The monotonic clock has TSC
clocksource readbacks before and after every boot. Pointer arguments match only
NULL state, not mutable object contents or allocation history.
[Every window](scale-workloads.csv), [whole-job ratios](scale-workload-ratios.csv).

Ordinary compiled/native ratios are BusyBox 0.918–1.079, files 0.929–1.189,
pipes 0.997–1.063 and process creation 0.688–1.008. The sysfs-plus-checks job is
0.919–0.999. Other jobs also vary substantially across repeats. These ratios do
not establish a speedup or isolate a binding cost; all repeats stay visible.
[Probe disturbance](scale-observer-cost.csv).

need_active_balance has the largest positive body gap: repeat native/compiled
class medians 505/897.5 and 920/1,505 ns, with just two common classes per repeat.
The root grows 70→355 static instructions/275→1,405 bytes, 11→49 conditional
branches, twelve NULL guards, two result masks and seven native call sites
(two policy calls and five per-CPU/runqueue address helpers). Mutable scheduler
state and sparse classes preclude assigning its whole gap to these additions.
inode_update_time is 130/190 then 125/190 ns; its root grows 100→193 instructions,
with five NULL guards, one result mask, 22 stack-memory instructions and three
native call sites in both forms. These counts identify code growth, checks,
register pressure and boundaries without pricing each cause separately.
[Code counts](scale-code-counts.csv), [decoded edges](scale-code-edges.csv).

kernfs_activate_one has 18 common classes and rounded 30/30 ns medians; its
22→56-instruction root adds one NULL guard and the required boolean mask. Equal
traced medians are not proof of zero ordinary overhead. io_serial_in has only
six common classes and reverses 18,295.25/16,540→17,320.25/18,365.5 ns. Real port
I/O is inside that span. All seven inspected roots have zero generated loop
state and zero JIT loop-check calls. Native ELF counts are static listings,
not dynamic executed-instruction counts. Actual loop-bearing examples remain
in the earlier timer/broad profiles.

The four-boot/eight-component pilot passes 44 windows and retains 2,782 samples,
with six common functions and zero recursion losses; its prices stay separate.
[Pilot](pilot-summary.csv). Fourteen report tables and both code tables replay
exactly; 20 compiler controls, 18 distinct report controls and five archive CRC
checks pass. Earlier coverage price columns are unchanged. [Readback](readback.csv).
Main comparisons/diagnostics now total 100 KVM boots/1,668 checked windows;
pilots, admissions and refused attempts remain additional records. Seventy
functions lack non-suspended prices: 59 inactive, seven active/unobserved and
four without common classes, including the two suspended-only functions.
[Every remaining per-protocol stop](remaining-stops.csv).

Raw: `results/u-overhead-serio-20261019/{affected-pilot,primary}/`. The parent
`affected-inputs.zip` freezes actual normalized IR, objects, authority and compiler
binaries; `report-inputs.zip` freezes report modules and decoded native/JIT text.
All original inputs remain in the earlier archives cited by the repair analysis.
Canonical whole IR, BTF and images are referenced in place. These are bounded
partial-kernel measurements, not a completed eBPF-kernel cost or internal-state proof.
