# Syscall costs with their actual entry calls retained

Four syscall functions that previously had zero entry calls now have matched
native/compiled body samples and request timings. Eight separate KVM boots
pass264 workload windows and retain7,824 samples, with zero observer recursion
losses, unmatched returns, migrations or read failures. The four originals
compile, admit, link and restore against this image. [Source outcomes](source-outcomes.csv),
[entry counts](scale-counter-totals.csv), [workload checks](workload-checks.csv).

The previous native dispatcher inlined these wrappers and called their helpers
directly. LLVM18's standard `forceattrs` pass now keeps these four definitions
out of line before ordinary native LTO. Four complete native-object comparisons
preserve their instructions; the new dispatcher jumps to all four named
entries. The image inherits RT's L1 revision `ed435a7497c9` and its71-call
catalog, extended by the four original callees selected from the compiled
objects' imports. Original C and verifier rules/budgets are unchanged.
This is a **separate native build**, not a causal comparison with the earlier
catalog image or a new compiler admission rule. Both forms use this same build.
Source annotations added: **0**; native compiler `noinline` attributes added:
**4**. [Selected entries](native-selection.csv).

| Function | First repeat, native→compiled body ns | Second repeat, native→compiled body ns | Root instructions; generated reads |
|---|---:|---:|---|
| `__x64_sys_dup3` |30→40|30→40|9→47; three guarded frame reads.|
| `__x64_sys_mseal` |30→30|30→30|9→47; three guarded frame reads.|
| `__x64_sys_munmap` |3120→3360|2961→3530|8→37; two guarded frame reads.|
| `__x64_sys_unshare` |40→40|40→40|6→24; one guarded frame read.|

Every generated root also has one explicit NULL check and one native-operation
call. Native and generated wrappers call the same original operations; both
return their results through the ordinary calling convention. All32 actual native/JIT root records and16 generated
copies are decoded. There are no generated loop checks or loop-state slots.
The stock JIT surrounds each frame-word load with an address-range check and
its failure path, even though there are zero IR checked-read helper calls.
These machine guards account for conditional branches beyond the explicit
NULL check. Static counts include failure paths, not dynamic instruction
frequencies or a separate timing price per guard.
[Code counts](scale-code-counts.csv), [actual calls](scale-code-edges.csv),
[decoded read guards](frame-read-guards.csv).

The unmap summary weights sparse successful cleanup classes equally with
frequent invalid requests. Its valid mappings and mutable address-space state
are not equated by matching argument words. In the dedicated unaligned-address
fixture, body medians are50→50ns in both repeats. Other fixture body medians
are duplication30→40/30→40, sealing30→30/30→30 and unshare30→40/40→40ns.
Rounded equality is not zero ordinary overhead. [All repeat classes](scale-function-repeats.csv),
[fixture-specific body samples](scale-syscall-fixture-body.csv).

Each main boot checks3,840 timed requests plus192 warmups per selected
function: invalid duplication descriptor, invalid sealing flags, unaligned
unmap and zero-flags unshare. Across eight boots that is122,880 timed results
and6,144 warmups for the selected functions. Observed native **and** compiled
entry counts cover every requested call and warmup in each window. Successful
BusyBox/file/pipe/process work and other syscall fixtures remain checked;
inactive syscall names get no compiled price. The fixed user-page bytes and
cleanup checks pass. The observer reads five actual syscall words from this
image's argument frame; these four interfaces use at most three semantic
arguments. Request joins additionally compare all six supplied words, results
and errno. [Request and entry receipts](workload-checks.csv).

Probe-free request medians, using256-call windows, are:

| Function | First repeat ns, native→compiled | Second repeat ns, native→compiled |
|---|---:|---:|
| duplication, invalid descriptor |56.49→62.85|56.53→59.87|
| sealing, invalid flags |51.09→57.11|51.06→54.57|
| unmap, unaligned address |71.66→74.67|71.68→73.48|
| unshare, zero flags |59.92→63.42|59.92→62.78|

The separately retained64-call windows agree in direction. Across both batch
sizes and repeats, median request differences range1.72–6.37ns/call. These
intervals include syscall entry/exit, argument moves, result recording and the
client loop; empty-loop times stay separate and are never subtracted into a
binding-only price. Both forms use one monotonic clock with actual TSC checks.
[Both batch sizes, repeats and probe modes](scale-syscall-costs.csv).

Probe-free whole-workload ratios by repeat are BusyBox0.955/1.121,
files1.216/1.330, pipes1.197/1.164, processes0.877/1.715 and the whole syscall
fixture job1.119/1.617. Shared-host scheduling, allocation histories and the
three windows per job/repeat limit causal attribution of these larger
intervals. This replaces four entries; it is not a completed compiled-OS cost.
[Whole workloads](scale-workload-ratios.csv), [probe disturbance](scale-observer-cost.csv).

The four-boot pilot passes44 windows/1,304 samples and is excluded from main
prices; one focused guest supplies admission evidence. Raw:
`results/u-overhead-kept-entries-20261019/{image,source,pilot,primary}/`.
`native-derived-inputs.zip` retains the modified four-object cut and registry;
`native-link-source.tar.gz` retains native tools. `derived-inputs.zip` retains
original/prepared graphs and field authority. Main/pilot `inputs.zip` and
`source.tar.gz` retain actual binaries and observers. `comparison-inputs.zip`
freezes report readers, assembly and consumed tables. Host report review normalized relative object paths for the attribute count
and corrected the prose to match the decoded native calls; no timings changed.
The derived native image stays in its build directory; no canonical IR, BTF or image is copied. No
whole-image eBPF batch runs. [Byte replay and archive checks](readback.csv).

Coverage becomes **229/279 body comparisons,233 sampled/235 active**;
231 have any matched span. Fifty body prices remain missing:44 inactive,
two active/unobserved and four without common non-suspended classes,
including two suspended-only comparisons. Main comparisons/helper diagnostics
total234 KVM boots/5,464 passing windows; original266-name reports remain
frozen. RQ2 remains incomplete. [Current coverage](../../../../../experiments/eval/overhead/scale-current-coverage.csv).
