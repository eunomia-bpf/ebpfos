# Shared-memory filesystem creation at its real entry

`shmem_create` now has a native/compiled comparison on the matching WK image
and registered native-call catalog. Eight separate KVM boots pass264 workload
windows and retain2,628 call samples, with zero observer recursion losses,
unmatched returns, migrations or read failures. Every retained return is zero;
both observed forms record2,100 entries. All1,536 dedicated tmpfs creations
pass content, size, mode, link-count, close, unlink and unmount checks.
[Boot checks](workload-checks.csv), [results](sampled-results.csv).

The repeated mode0600 file creations measure **310→320 ns and320→320 ns**
across the two repeats. The explicit mode0600 exclusive tmpfs creations
measure **300→320 ns and310→435 ns**, with192 retained calls in each form in
each repeat. These are medians within the same scalar/NULL input classes and
workload windows, with native Linux booted separately. Three incoming pointers
match only NULL state; inode/dentry contents and allocator histories are not
equated. [Prices by input and workload](per-input-body.csv).

The unchanged scale statistic gives equal weight to matched class medians,
including sparse calls that create the controller's output logs. It reports
1,980→3,465 ns and2,040→2,610 ns across37 common classes per repeat. This is
not the median cost of all calls. The retained non-suspended sample medians
are320→320 ns and330→340 ns; their weighting also reflects the128-sample
window reservoir. Both views remain published, rather than replacing the
larger figure with the more favorable file-only case.
[Repeat class medians](scale-function-repeats.csv),
[retained distributions](scale-retained-distributions.csv).

The root grows **5→21 machine instructions and23→63 bytes**. Native code
tail-jumps to `shmem_mknod`; generated code makes one native call, checks three
pointers for NULL and returns through the BPF call frame. There are no loop
checks, loop-state storage or generated field-read/write helpers in this root.
All eight actual native/JIT root copies are decoded.
[Code counts](scale-code-counts.csv), [actual calls](scale-code-edges.csv).

A separate four-boot, four-window diagnostic adds a probe inside the same
native helper. All256 retained parent samples contain one helper call.
Parent medians are410 ns in both forms, with320 ns inside the helper; median
observed remainders are90/100 ns. These different windows include additional
probes and cannot be subtracted from the main run to price the NULL checks,
entry binding or native-call instruction. They do show that the larger
class-weighted difference cannot be assigned entirely to a measured boundary
cost. [Nested costs](boundary-costs.csv), [diagnostic counts](boundary-summary.csv).

Probe-free workload ratios vary by repeat: BusyBox1.106/0.853, files1.216/0.634,
pipes1.284/1.033, processes1.435/0.832 and explicit tmpfs1.201/0.853. These
single-component profiles retain all results; reversals do not establish a
causal speedup or a completed compiled-OS cost. All forms use one monotonic
clock with TSC clocksource readbacks before/after every boot, the same
workloads, and reversed arm order in the second repeat.
[Workload ratios](scale-workload-ratios.csv), [probe disturbance](scale-observer-cost.csv).

The earlier four-boot pilot passes44 windows/438 samples and is excluded from
main timings. One admission boot establishes the complete object and real
entry. The existing V native-pointer forwarding audit supplies that entry;
no compiler or kernel rule is added for this price. The initial host-only
pilot launch used a copied runner with the wrong repository root and failed
to import its build helper. Reusing the frozen runner fixes it before any
guest. An auxiliary preflight then used an old report-column spelling; it
also stops before a guest. Both setup failures are distinct from compiler or
execution refusals.

Raw: `results/u-overhead-shmem-entry-20261019/{source,pilot,primary,boundary}/`.
`derived-inputs.zip` retains only this original/terminal/prepared graph, object
and field authority. Consumed binaries, sources, clocks, samples and entry
restoration receipts remain compressed. `entry-audit-source.tar.gz` freezes
the current entry audit and all28 repository dependencies. The BPF compiler
is the preceding frozen LLVM18.1.3 snapshot in
`results/u-overhead-reg-not-init-20261019/compiler-source.tar.gz`; the inherited
L1 Linux7.1.8 retains its approved checks and unchanged verifier limits.
`comparison-inputs.zip` freezes the readers, extracts and aggregate inputs.
No canonical IR, BTF or image is copied; no whole-image batch runs.
Source annotations added: **0**.

Current coverage is **219/279 body comparisons,223 sampled/229 active**;
221 have any matched span, including two suspended-only comparisons.
Sixty body prices remain missing:50 inactive, six active/unobserved and four
without common non-suspended inputs. Main comparisons and helper diagnostics
now total **208 KVM boots/4,576 passing windows**. The original266-name tables
stay frozen; this is one of the thirteen later witnessed entries. RQ2 remains
incomplete. [Current coverage](../../../../../experiments/eval/overhead/scale-current-coverage.csv),
[remaining outcomes](../../../../../experiments/eval/overhead/scale-current-stops.csv).
