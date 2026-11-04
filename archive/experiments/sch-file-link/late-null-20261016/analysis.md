# Check nullable uses after final native binding

**core.c74/331 linked in place (+7); scheduler151/827;192 active together.**
The new originals are `wake_up_process`, `wake_up_state`,
`__set_cpus_allowed_ptr`, `resched_curr`, `resched_curr_lazy`,
`__trace_set_need_resched` and `call_trace_sched_update_nr_running`.
[Every source file](files.csv), [all827 originals](functions.csv),
[paired20-function results](checks.csv). Fair13/87, rt3/42 and deadline11/76
remain unchanged. No file is complete.

Raw: `results/sch-core-20261016-03/`; paired baseline:
`results/sch-core-20261016-02/`. The compiler, execution image, native catalog,
source units and RT publication mechanism stay the same. No whole-image batch,
kernel rebuild, new native interface, verifier change or budget increase.

Late native rebinding introduces checked native pointer consumers after the
source unit's original NULL-use pass. `component.py --null-pass PLUGIN` now
reruns V's existing C++ `ebpfos-checked-null-uses` after imports, C export and
publication contracts, before closure/ABI auditing and emission.
`ondemand_prepare.py` forwards the same option for every selected root. This
adds explicit comparisons and the existing checked terminal failure path;
it supplies no type, trust, lifetime, extent, write permission or assumed
nonnull fact. On this actual image the pass uses its existing terminal UD2,
not stock bpf_throw. An initial compiler control incorrectly expected a stock
exception and is retained under `null-controls/`; the correctly configured16
controls pass under `null-controls-terminal/`, including zero insertions on
repetition. All20 source owner tables remain byte-identical. Fifteen checks
are added across the complete20-candidate set, nine in the seven new links.
Source-level error-path equivalence is not established by admission.

Three owned four-vCPU/2GB KVM arms use separate native Linux, positive
activation and forced workload failure. Both compiled arms independently
load/link192 entries and restore192, with12 load refusals, zero controller
errors and zero cold-link failures. [Arms](arms.csv),
[every entry-byte check](entry-bytes.csv). Native has2 complete workload
blocks; positive24 (2 at the final cohort); forced failure22 plus25 partial
bytes. Every complete body matches the native oracle; the partial tail
gets no complete-block credit. [Workload](workload.csv). Individual source
execution hits, return/state differentials and per-call timing are unmeasured.
Calls retain RT's existing direct entry JMP. The unchanged borrowed image's
historical2,048 subprogram cap is not upstream256-budget image evidence.

Two more NULL failures advance to their actual next type/trust failures.
Twelve roots still refuse; their exact verifier tails remain in functions.csv.
U/V retain pointer-store authority, lifetime, nominal objects and list/cpumask
bounds. P/SC retain missing bindings and actual dispatch target membership.
The7 new ELF/owner-table/final-IR triples are retained in `artifacts/`, and
`current-functions.json.gz` combines them with the185 baseline entries for RT.

Publication repair49b0e6bef removes duplicate option/pass insertions from the
committed scripts. A concurrent RT publication had already included the new
NULL-pass lines before SCH constructed its selected change. The live tested
copy retained a single insertion, while86f5ff778 duplicated the committed
copy. [Exact committed counts](publication-repair.csv); both repaired CLIs
pass --help. This repair adds no execution credit. Raw Git readback is under
`results/sch-fair-20261016-01/publication-repair.json.gz`.

After the analysis/extract pushes, all3 completed SCH core build roots are
removed. [Retirement](retirement.csv). The earlier1,689,919,488-byte description
summed file blocks while following aliases; it overcounts unique storage and
is not a measurement of reclaimed space. The extract labels that limitation.
The234 typed inputs remain in core02/inputs.zip;20 paired final products and
pre/post-check IR remain in core03/paired-inputs.zip. Current192 handoff
artifacts remain outside the retired builds; borrowed RT/compiler/image
inputs are preserved.
