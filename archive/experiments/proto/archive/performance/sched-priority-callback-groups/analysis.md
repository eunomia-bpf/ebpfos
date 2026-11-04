# Exact callback groups on a scheduler loop

The compiler question is whether callback entry and repeated saved-state work
can be reduced without inventing a smaller Linux loop bound. The target is
`cpupri_find`, whose actual source bucket index starts at zero and advances
until the converted task priority or a successful match. Its source loop is
already cut at the bucket back edge after incrementing that index. The phase
and index in a72-byte stack record resume the next bucket. This is synchronous
saved state inside one call, not an externally suspended continuation.

Raw evidence is `results/proto-sched-priority-callback-groups-20261015-01/`.
All execution claims below refer to its KVM guests. Host compiler diagnostics,
negative controls, LLVM/MIR and disassembly are code-shape evidence.

## Compiler forms

`step` is the preceding prototype's measured source-step inlining form. It
retains checked readers. `clean` applies ordinary InstCombine, SimplifyCFG,
EarlyCSE, GVN and dead-store elimination to the leaf callback. `pair`, `quad`
and `oct` apply the same cleanup after composing two, four or eight calls to
that callback, with a nonzero return immediately ending the composition.
The helper's original constant count N becomes N/G. Its callback number is
unused except for debug information; the Linux bucket index remains in the
saved record. The count must divide exactly by G. No remainder is dropped.

For this object, only `cpupri_find.bounded.group1` matches. Its normal
`bpf_loop` helper181 count changes 8388608→4194304/2097152/1048576. The outer
8388608 and root262144 counts remain. The 72-byte record, its phase/result,
CPU-priority address, output-null flag, converted task priority, next bucket,
task pointer, output pointer and saved-argument pointer remain. Every original
read helper, source barrier, exit and write remains subject to ordinary
optimization and verification. No kernel, checker or bytecode rewrite changes.

The equivalence is a short-circuit composition: N/G groups of at most G
original callback visits execute exactly the same ordered prefix as N visits,
including the first nonzero return. This requires the unused helper result,
unused callback number, zero flags, valid constant count and unshared callback.
The recognizer refuses violations;[eleven host controls](controls.csv) include
non-divisible counts, changed flags, shared callbacks and nested drivers.
This preserves the existing driver's allowance; it does not establish a new
general bound on Linux source work.

## Measurement

The exact derived measurement image, static controller and layouts are recovered
from the preceding pushed prototype's archive; no original kernel image, BTF
or canonical IR is copied. [Artifact identities](artifacts.csv) and compressed
source dependencies remain. Native executable prefixes and all original BTF
bytes were retained by that image's original build and readback; this study
does not relink or rewrite native functions. Python only orchestrates/reports;
[shape.cpp](shape.cpp) performs the LLVM transformation.

Four CPUs, 2 GiB, CPU0 affinity and TSC are unchanged. BPF runtime statistics are
disabled. Separate native/step/cleanup/two/four/eight-step guests each measure
three copies of all three prior fixture bodies over 16 inputs. One final guest
alternates all five compiled forms over three resident copies of `cpupri_find`.
Each input has 63 single-call and 31 32-call windows per path and copy. Fixed
direct bindings are resolved outside the timing window. No lookup, lock,
activation counter or publication operation runs between its TSC reads.

Each timed call uses one of 32 independently initialized real native-layout
objects. Before timing, the native oracle runs on those exact objects; their
initial bytes are then restored. Every timed return and the complete object
array are compared after timing. `balance_stop` and atomic `sched_get_rd` are
unchanged-body controls in the separate guests. Real `nr_cpu_ids` and active
CPU mask reads still resolve to Linux storage, never private global maps.
The tested fixture domain includes empty scans, early matches,9/21/24/49 and
99/100-bucket scans, plus NULL/non-NULL output masks. There is no concurrent
source mutation, source-fault test or assertion about all scheduler workloads.
Native-versus-compiled absolute costs use separate guests; the paired guest
also measures the native source outside the compiled call on every window.

Nine guests include the earlier diagnostic described below;35 complete-object
admissions succeed, with zero verifier refusals. All 207,552 timing windows /
2,329,440 timed source calls match native returns and complete bytes. Three
loader refusals occur before verification, with zero grouped source calls.
[Counts](counts.csv), [per-guest checks](checks.csv), [all tails](latency.csv).

For100 buckets, separate-guest medians are native 133.44 ns, previous step-inline
939.39 ns, cleanup 906.89 ns, two-step 794.70 ns, four-step 696.27 ns and
eight-step 667.83 ns. Four remains about 5.2× native. Empty scans remain about
25 ns versus5.63 ns native: grouping does not remove initial proof setup.
The unchanged controls cost about 7.97–8.28 ns for `balance_stop` versus5.00
native, and 6.88–7.19 ns for atomic `sched_get_rd` versus6.56 native across
the step/four-step arms' input medians. [Comparisons](comparison.csv).

The paired run gives four-step savings258.76 ns at 99 buckets and 265.94 ns
at 100; individual-copy medians are214–280 ns positive. Two saves149–153 ns,
eight 273–278 ns. However, four minus eight at 100 ranges−35.63/+11.25/+69.69
ns across the three copies. Its extra benefit is not consistent. Prefer
four here, rather than using eight's best separate-guest median as a general
winner. Ordinary cleanup versus step also reverses on long scans: at 100,
step minus clean has a median24.38 ns across copies but one copy loses30.31 ns.
Do not claim a universal cleanup speedup. [Paired differences](paired-summary.csv),
[four/eight differences](quad-oct-differences.csv).

These medians do not establish a uniform tail improvement. At100, separate
bulk p99 medians are step 1657 ns, cleanup 1779 ns, four 1379 ns and eight 790 ns;
at 99, four 967 ns versus eight 1459 ns reverses that tail ordering. With only 31
bulk samples per copy, p99 is the observed maximum. Single-call samples and
min/max/spread are retained, not discarded. This experiment ranks body costs,
not BusyBox-weighted scheduler traffic.

## Admission and observed failures

RT native-entry context checks use P's unchanged image with SHA256
`b9ba9ecd07741973925fb246e171e46b6e3fcb3e6a83a666d002679be8caa31c`.
All four generated forms admit with the same841 live writer declarations from
the unchanged842-row authority table. Counts are17052/17795/19586/23260
processed instructions for clean/pair/quad/oct; the limit remains 1000000.
The missing live row belongs to the already unused generated source step,
not a source function or permission. [Admission receipts](admissions.csv).

An earlier KVM context run checks `clean` but stops the three grouped forms
in libbpf before verification: `missing .BTF.ext function info`. LLVM18
`deleteBody()` clears function metadata as well as instructions and changes
linkage. Saving/restoring all metadata and the original linkage fixes the
prototype. The failed objects and raw logs remain; no grouped source calls
ran in that attempt. [Diagnostics](diagnostics.csv). Initial host scaffolding
also needed the LLVM18 dead-store-elimination/header definitions and the
preceding audit module's import path; these failures establish no admission
or execution result. The initial compiler/header logs remain compressed.

## Attribution and handoff limits

Grouping reduces helper callback entries and lets ordinary optimization share
saved-state work across visits. Code generation and spill placement change
with it; this experiment does not separately price each instruction or load.
There are no source calls through the native boundary inside the selected
priority loop. Original roots remain byte-identical after resolving function
addresses; helper count and callback bodies change.[Root readback](source-roots.csv).

The callback JIT grows 650→665→1056→1860→3460 bytes for
step/cleanup/two/four/eight. Every form keeps one eight-byte spill; root state
stays 72 bytes, and both groups have zero compiler spills. Four-step IR has 53
loads versus4×14 in cleanup,48 stores versus4×12 and eight checked-read calls
versus4×2. Static inlined protected-range guard sites are5/8/14/26 for
cleanup/two/four/eight: four has14 sites rather than4×5 in duplicated cleanup.
Separate read-helper guards are not included in that count. The number of
direct-call instruction sites remains three per cloned source step. These
are code-shape counts, not measured dynamic instruction frequencies. The
speedup combines fewer callback entries, shared setup and the changed JIT
sequence; no spill removal or eliminated source read explains it.
[IR](ir.csv), [JIT](code.csv), [frames](frames.csv).

Across the available scheduler evidence,[contributor ranking](contributors.csv)
puts loop drivers/saved state/checked reads first, then tree-walk proof setup
and argument-word readers. The earlier spill reassociation saves about 0.6–1.9 ns,
and two measured native-lock callers remain near native. Historical wide
cputime arithmetic is a separate large opportunity, with about 150 ns removed
by exact narrow common paths and the original wide fallback; its older real-task
protocol is not pooled with these object-array timings. WK183356Z now admits
`cputime_adjust` again, but its newest compiled body has not been timed here.

A workload-weighted cost ranking across all 189 current admissions remains
open. This study retimes three already measured bodies and adds no coverage:
100/135 historical fixed-object bodies,35 untimed,99 of those100 admitted in
WK183356Z. Six of all 135 fixed-object bodies no longer admit in that newer
compiler/image pair. [Current membership](coverage.csv) prevents conflating them.

RT separately reports110 active together, one publication/rollback journal
and BusyBox execution;[RT evidence](../../../../../../experiments/rt-live/entry-callback-analysis.md)
is not a result of these direct-body fixtures. CPUpri still has the old
task/output/saved-cp physical interface, so this transformation does not make
its original native entry directly bindable. U must retain the real typed
source interface. All-task stack drain, physical retirement and NMI publication
remain RT obligations. This prototype activates zero real entries.

Reproduce with `run.py --out results/NEW --stage build`, then stages `context`,
`native`, `step`, `clean`, `pair`, `quad`, `oct`, `paired`, followed by `report.py`
and `audit.py --out results/NEW`. The original derived-artifact archive and P's
matching image must still be available. Guest output, logs, code and compiler
commands are compressed under the cited run.


Retained artifacts: `results/proto-sched-priority-callback-groups-20261015-01/work-retained.tar.gz` preserves 130 regular files and 0 symbolic links. Every regular-file hash and symbolic-link target was read back before removing only the owned prototype scratch after its analysis and data extracts were pushed. [Retention sizes/hash](retention.csv). Compressed guest output, verifier logs, extracts and receipts remain. Borrowed RT/canonical inputs were not removed. Restore this work tree from its archive before reusing the diagnostic image; rebuild from current matching RT inputs when needed.
