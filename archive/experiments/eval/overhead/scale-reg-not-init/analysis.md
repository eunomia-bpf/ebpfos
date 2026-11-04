# A further witnessed verifier register initializer

The newly committed bpf_mark_reg_not_init witness adds one real-entry price:
**eight KVM boots, 264 passing workload windows, 1,536 retained samples and zero
observer recursion losses**. Native Linux boots separately; both forms use the
same monotonic clock and checked TSC clocksource. Both orders activate and
restore the original compiled C function. The observed compiled arms record
**27,648 entries** across their six admission windows.
[Actual entries and decisions](admission-workload.csv), [function](scale-functions.csv).

Both repeats have three common classes and 384 native/384 compiled samples.
Class medians round to **30→30 ns** in each repeat. These observed spans include
tracing and exclude the entry binding jump; they cannot resolve a small
per-call overhead. Argument words retain their NULL states, not the complete
verifier objects or cache state. The public request sequence and checked
admission decisions provide additional bounded control.
[Repeat costs](scale-function-repeats.csv), [every class](scale-matched-classes-00.csv).

The root grows **29→86 instructions and 130→384 bytes**, with two explicit NULL
checks and five conditional machine branches. Neither root contains native
boundary calls, saved loop state or loop-check sites. Static code growth and
checks are visible despite rounded timing equality. They are not executed
frequencies or an isolated nanosecond charge per check.
[Every decoded copy](scale-code-counts.csv).

All 24 admission windows agree on **5,376 accepts/4,608 refusals** across 9,984
submitted BPF programs, including bounds and released-pointer controls. None
is executed or attached. Ordinary BusyBox, file, pipe, process and other checks
also pass. Probe-free ratios are 0.863→0.842 for BusyBox,0.860→0.845 for files,
1.045→1.054 for pipes,0.890→0.775 for processes and0.794→0.885 for the admission
command. The large whole-command differences are not explained by these
unresolved 30 ns body spans; no causal speedup is attributed to the compiler.
All copies and probe disturbance remain visible.
[Workloads](scale-workload-ratios.csv), [observer disturbance](scale-observer-cost.csv).

The scoped source refresh compiles, admits and prepares three original functions
in one admission KVM. It uses the committed scalar-fill and field-copy rules.
The two preceding verifier-state controls retain their BPF instruction bytes
and authority tables exactly:432/472 text bytes, zero authority differences.
Only the new witness is offered in the main timing study. No new compiler or
kernel rule, registration or annotation is added for this measurement.
[Source outcomes](source-outcomes.csv), [controls](control-comparison.csv).

The frozen current scope grows 278→279 from the committed WK entry ledger;
it now has **214 body comparisons, 219 sampled and 225 active functions** across
separate profiles. Two further names have suspended wall spans, leaving 65
missing body prices. Main comparisons/diagnostics total **172 KVM boots and
3,516 checked windows**. These are partial-kernel measurements, not279 functions
resident together or a completed compiled-OS price. RQ2 remains incomplete.
[Current coverage](../../../../../experiments/eval/overhead/scale-current-coverage.csv), [all missing outcomes](../../../../../experiments/eval/overhead/scale-current-stops.csv).

Raw: `results/u-overhead-reg-not-init-20261019/{source-replay, primary}/`.
`compiler-source.tar.gz` retains the isolated current pass source/dependencies
and binary;`derived-inputs.zip` retains only these three source/terminal/prepared
artifacts. `comparison-inputs.zip` freezes readers, actual decoded copies,
scope/coverage and their source tables. Actual consumed inputs, clock readbacks,
commands, entry/JIT exports and samples remain compressed. No canonical whole
IR, BTF or image was copied;no whole-image batch ran. LLVM18.1.3/BPF and inherited
L1 Linux7.1.8 keep their actual generic verifier checks and unchanged 2,048-
subprogram/one-million-instruction limits. [Readback](readback.csv) replays all
14 main report tables, eight decoded roots and aggregate joins. The 22 distinct
report controls from the preceding unchanged-reader study remain applicable;
no extra KVM or duplicate control run is needed for extraction. Source
annotations added: **0**. Containing WK acceptance of the preceding generic
compiler changes remains pending.

The first host finalizer hits the existing `types.so`/Python standard-library
basename collision before extraction. Running it with `python3 -P` excludes
that unsafe script-directory import and replays the unchanged results. This
is a host import refusal, not another guest or verifier failure.
[Setup refusal](setup-refusals.csv); raw `report-import-refusal.json.gz`.
