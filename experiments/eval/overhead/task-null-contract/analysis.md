# A legal NULL call must not become a compiler trap

RQ2's task-context extension found a real counterexample before accepting its
timings. The separate native KVM arm completes `settimeofday(NULL, NULL)` with
return zero. The compiled arm faults at an inserted UD2 in
`__x64_sys_settimeofday`. It receives no timing or successful-workload credit.
The controller records selection restoration, but that does not make a kernel
Oops a correct execution. Raw: `results/u-overhead-task-20261019/pilot/`.

The source passes two optional pointers to `do_sys_settimeofday64`, one through
a PHI and one through a select. Linux accepts NULL there; this image's native
boundary does not declare nullable arguments. The old compiler's conflict
handling recognized only a literal NULL actual and inserted trapping checks
on both joined values. That changes a live, legal source call into a fault.

The generic compiler rule now follows explicit NULL arms through selects and
reachable PHI inputs, including cycles. It leaves the call or store and its
value intact for ordinary contract checking. It grants no pointer type,
nullability, lifetime or field authority. Proven non-NULL paths still reuse
their source proof, unknown inputs retain their previous treatment, and a
constant-dead NULL select arm does not create a conflict.

Two matched 22-function admission KVM runs use freshly built baseline and
candidate NULL passes with the other compiler tools unchanged. Baseline
admits 22; candidate retains 21 and refuses this wrapper with `Possibly NULL
pointer passed to trusted arg1`, after 62 processed instructions against the
unchanged 1,000,000 limit. All 22 original sources and authority tables match;
the other 21 emitted ELFs are byte identical. [Every function](functions.csv).
The first fault used the older frozen compiler; its actual bytes are retained
separately and are not substituted for this matched compiler comparison.

Host controls pass 26 ordinary cases, five scope cases, eight iterator cases,
six undefined-input refusals, two unobserved-input cases and three explicit
select/cyclic-PHI cases. Repetition inserts no further guards. These are
compiler controls, not kernel execution. The exact tools, selected IR, objects,
authority, test outputs and relative compiler dependencies pass archive
readback in `results/u-overhead-task-20261019/null-contract-inputs.zip`.

Four corrected task-view KVM pilot arms pass 20 checked workload windows and
observe all 21 compiled functions. The refused wrapper remains native and the
NULL control completes correctly. Its timings are uncredited. Raw:
`results/u-overhead-task-20261019/pilot-fixed-v2/`; the following task timing
analysis records those prices. An earlier harness attempt mishandled a refused
manifest row and stopped before a workload; `pilot-fixed/` retains it.

No kernel or verifier change, budget increase, native registration or source
contract annotation is added. Annotation count: **0**. This is a conservative
refusal repair; compiling the real optional callee closure remains open.
Containing WK acceptance remains pending; no whole-image batch was run.
