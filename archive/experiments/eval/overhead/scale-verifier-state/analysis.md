# Original verifier register-state helpers

Eight separate native/compiled KVM boots pass **264 workload windows** in both
orders, retaining **1,920 call samples** with zero observer recursion losses.
Both original helpers load, execute at their native entries and restore.
The admission command submits the same 416 public BPF-load requests per window;
all 24 such windows agree on **5,376 accepts and 4,608 refusals**, including
bounds and released-pointer controls. Submitted programs are never attached
or executed. All ordinary BusyBox, file, pipe, process and other workload
checks pass. [Windows](scale-workloads.csv), [admission checks and actual entries](admission-workload.csv).

| Original function | Repeat 0 native→compiled ns | Repeat 1 native→compiled ns | Actual native→compiled root |
|---|---:|---:|---|
| __mark_reg_unknown | 40→85 | 80→70 | 27→84 instructions;123→374 bytes |
| mark_reg_invalid | 30→35 | 30→30 | 32→99 instructions;141→443 bytes |

Each repeat has three common classes, one per admission window. The first
helper retains 96 native and 96 compiled samples per repeat; the second has
384 of each. Sampling period one is recorded in both arms. The input join
matches job/window/CPU, suspension state and argument NULL states; it does not
equate the verifier environment/register contents. The fixed public request
sequence and checked decisions supply additional bounded input/output
control, not equality of every internal object. First-helper differences
reverse sign between repeats despite identical instruction counts. Rounded
30→30 ns is not a zero-cost proof. [Actual repeats](scale-function-repeats.csv),
[all input joins](scale-matched-classes-00.csv).

Both roots have two explicit NULL checks, additional machine branches and
ordinary field-sized initialization stores. Native code can combine adjacent
initialization bytes more widely. Neither compiled root calls a native helper,
contains a saved loop context or uses a loop-check site. This identifies
inserted checks and code expansion without assigning a causal timing charge
per check or store. These observed spans include probe work and exclude the
entry binding jump. [Actual decoded copies](scale-code-counts.csv).

Probe-free admission-command ratios reverse **1.020→0.888**, while BusyBox is
0.926→0.969, files0.925→1.066, pipes1.030→1.045 and processes0.920→0.962.
The broad jobs run with these two helpers replaced; they are not a complete
compiled-kernel workload price. All copies and observation disturbance remain
visible; no faster run is chosen or probe cost subtracted.
[Workload costs](scale-workload-ratios.csv), [observer disturbance](scale-observer-cost.csv).

Fresh original C initially refuses its leading bulk initializer. The
[generic field-width repair](../typed-bulk-initializers/analysis.md) obtains
matched0/2→2/2 focused body admissions and a four-boot44-window differential
pilot. Its first entry attempt is a zero-active FENTRY load-context diagnostic,
not compiled execution. The corrected REPLACE pilot and main run use identical
replacement object/table bytes; main uses a frozen corrected controller source
snapshot and denser sampling. Pilots, the separate three-root diagnostic and
six body-admission guests remain outside main timing totals.
[Corrected pilot](pilot-summary.csv), [refused-context pilot](refused-context-pilot-summary.csv).

The current frozen278-name scope now has **213 body comparisons,218 sampled
and224 active**; two additional names have suspended wall spans. All65 missing
body prices retain recorded outcomes. Across main comparisons/diagnostics,
totals become **164 KVM boots/3,252 passing windows**. This remains incomplete
RQ2 coverage across separate images/replacement sets, not joint residence of
all278 or a completed compiled OS. [Coverage](../../../../../experiments/eval/overhead/scale-current-coverage.csv).

Raw: `results/u-overhead-new-witnesses-20261019/primary/`, with selected original,
terminal/prepared inputs in `derived-inputs.zip`, exact compiler/source evidence
in `bulk-width-source.tar.gz`/`bulk-width-inputs.zip`, and report/code inputs in
`comparison-inputs.zip`. Consumed inputs, every command, compressed raw sample,
actual entry/JIT exports and all failed attempts remain retained. No canonical
whole IR/BTF/image was copied and no whole-image batch ran. LLVM18.1.3/BPF and
inherited L1 Linux7.1.8 retain the actual approved generic verifier rules and
unchanged2,048-subprogram/one-million-instruction limits. All14 report tables,
16 native/JIT root copies and aggregate readers replay;22 distinct report
controls pass. Containing WK acceptance of the new compiler rule is pending.
Source annotations added: **0**.
