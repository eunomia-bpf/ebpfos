# Setup and matching behavior

Raw `results/proto-sched-priority-loop-cost-20261015-01/` retains separate
native04, baseline05, first-callback07, cleanup09, step-inlined14 and paired15
KVM arms under `attempts/`; three `rt-context-*` guests check real entry loading.
Two refused-reader guests and one admitted-but-aborted fixture account for
the other guests. Four CPUs/2 GiB, CPU0 caller, actual TSC before/after and BPF
statistics disabled. All six timing guests use one image. [Guests](guests.csv).

Inputs cover absent/present queued stop tasks, sixteen positive root-domain
reference counts, and priority scans with zero through100 bucket visits,
no/early/late matches and NULL/non-NULL output masks. Native BTF checks every
object size and named non-bitfield offset. Objects are native-layout private
`rq`, task, root-domain and priority-vector objects; none joins an actual queue.
Linux's `nr_cpu_ids` and active CPU mask stay real. [Domains](domains.csv),
[inputs](inputs.csv), [source-derived visit counts](cases.csv).

Each window constructs32 independent fixtures; every call uses its own object.
The native reference executes outside TSC, its complete resulting bytes are
saved, and initial bytes are restored before timing. Every timed returned
word matches; all fixture bytes match after every window. Binding, references,
construction, saved-argument packaging, IRQ/preemption setup and comparisons
are outside the entire interval. Timing includes direct-call-loop argument
reloads and return collection. This is neither pure instruction latency nor
BusyBox's input distribution. All243,648 windows /2,734,560 timed calls pass.
Single-call63-window and bulk31-window medians/p99 remain; bulk p99 is the
maximum of31 windows. [Checks](checks.csv), [all comparisons](comparison.csv).

# Two compiler changes

Baseline `cpupri_find` cuts at the priority-bucket back edge. Its72-byte record
contains phase, result, priority structure address, output-null flag, converted
priority, next index and three retained arguments. Fresh phase0 initializes
and visits a bucket; phase1 resumes at the stored index; phase2 returns the
stored result. Three nested `bpf_loop` drivers call the same step until done.
Their counts are262144/8388608/8388608. [Exact fields](saved-state.csv).

[shape.cpp](shape.cpp) uses IR structure, never function names. First-callback
lowering requires a constant valid helper count≥2, zero flags, unused helper
result and an unused callback index. It calls/inlines the actual callback with
index0 before the loop. Nonzero completion skips the helper; zero continuation
enters the original callback loop with N−1 visits. Leaf drivers are transformed
before parents. No source bound, new cap or changed total iteration allowance.
All original checks, state updates and error behavior remain.

Step inlining recognizes a callback passing its context as the last argument
of a defined function with the existing phase0/1/2 dispatch. It inlines that
actual function into the callback, keeping every checked reader and source
write. Ordinary InstCombine/SimplifyCFG follows. It removes one repeated call,
its prologue and redundant context checks; it does not remove the record.
The independently emitted unused generated step drops from the load. Every
original source function remains independently checked.

Paired32-call window medians, ns/call, summarized across three resident copies:

| Input/buckets | Baseline | Identical cleanup control | First callback | Step inlined |
|---|---:|---:|---:|---:|
| 0/zero | 25.94 | 26.56 | 13.13 | 24.38 |
| 1/one, hit | 42.50 | 43.13 | 30.63 | 41.25 |
| 2/nine, miss | 129.07 | 129.69 | 117.19 | 109.06 |
| 4/49, miss | 577.83 | 568.76 | 569.08 | 476.26 |
| 7/99, late hit | 1152.53 | 1128.78 | 1148.15 | 949.40 |
| 8/100, miss | 1150.34 | 1131.28 | 1146.59 | 944.71 |

Trial-paired differences are separately summarized, not table subtractions.
Against cleanup, step saves179.38–186.25 ns on the99–100-bucket cases. Every
copy improves; [copy distributions](paired-step-incremental.csv) retain spreads.
First-callback immediate cases save about12 ns; long cases lose16–19 ns in
median paired differences against cleanup. Baseline/cleanup ELFs are identical,
yet one copy's long-case difference reaches58 ns: that is not a cleanup win.
Code placement/measurement variation limits causal precision. Unchanged body
and native paired controls move by at most0.31 ns in their case medians.
No universal tail improvement follows: a step case's bulk p99 reaches2.18 us
while its median is0.94 us. [Paired data](paired-summary.csv).

# What accounts for the gap

Root machine-code size alone is misleading: native `cpupri_find` is a16-byte
wrapper tail-jumping to315-byte `cpupri_find_fitness`, whose full work is timed.
Compiled work is spread across the driver, groups, callback, source step and
read/scalar helpers. The old inventory's zero root-IR loops does not mean the
source function lacks a loop. [Native loop](native-loop-code.csv),
[complete helper code](helper-code.csv).

All three original roots and baseline loop helpers have zero compiler spills.
Step inlining introduces one eight-byte callback spill, yet wins. The root's
72-byte LLVM frame persists; the ordinary JIT allocates96 bytes there, plus
24 bytes in each helper-driven group. Those JIT loop temporaries are distinct
from compiler spills. First lowering grows the driver179→412 JIT bytes without
adding compiler spills. Step merges68-byte callback/664-byte step into650 bytes,
retaining all five inline read guards and the reader calls. No source call
through the native boundary is introduced or removed. [Frames](frames.csv).

A second reader experiment retains its actual volatile i32 load and NULL guard,
but loses the separately checked function interface: the address recovered as
a scalar from state has no direct-load pointer proof. Both normal contexts
refuse at instruction2105, after3850 processed instructions, with
`R3 invalid mem access 'scalar'`. No source call or JIT timing exists for that
form. Do not add a cast/nonnull tag to pretend the missing proof is present.
[Refusals](refusals.csv), [exact rule and next work](handoff.md).

# Admission, scope and retained failures

All135 source globals remain. Twenty-eight complete-object admissions pass;
two reader loads refuse. RT-context baseline/first/step use15517/15574/17056
processed instructions under the unchanged million limit. The unchanged table
has842 declarations;841 apply after the unused generated step disappears.
An early fixture incorrectly insisted on842 live rows after verification had
already passed. That count gate is removed; authority preparation and verifier
checks stay. This early load executes zero source calls. [Loads](admissions.csv),
[entry context](rt-context-admissions.csv), [fixture diagnostic](diagnostic-admissions.csv).

Fourteen host shape controls pass. Base, cleanup and first forms reproduce
exactly during final builds; the final step and refused-reader replay also
reproduce their earlier objects. All135 original root bodies retain bytecode apart from resolved function
addresses in the step form; first lowering changes only the priority driver.
Its helper callback supplies the step-form change. Native19752 executable prefixes and2599655 BTF
bytes remain identical. [Bytecode](bytecode.csv), [native audit](native-sections.csv).

Other failures stay compressed: initial selection finds native symbols for
`entity_lag`/`update_protect_slice` but no native FUNC BTF, so neither executes;
a nested-main diagnostic build fails; the first callback clone lacks a call
location and LLVM rejects conflicting debug argument scopes. Retaining the
owner's call location fixes that metadata without stripping it.
[Interfaces](interface-probe.csv), [toolchain](toolchain.csv).

Coverage is100/135 in the fixed RT object,35 untimed. All three selected names
remain admitted in WK172810Z's178/827; the183356Z refresh is still pending.
RT separately activates110 together; two selected names are active there,
while cpupri_find still needs register-ABI lowering. This fixture adds zero
real entries or all-task drain evidence. Raw borrowed RT inputs are recovered
from compressed derived artifacts; its original image is read through an
anonymous descriptor, with no canonical disk copy. Own .build count stays0.


Retained artifacts: `results/proto-sched-priority-loop-cost-20261015-01/work-retained.tar.gz` preserves 242 regular files and 10 symbolic links. Every regular-file hash and symbolic-link target was read back before removing only the owned prototype scratch after its analysis and data extracts were pushed. [Retention sizes/hash](retention.csv). Compressed guest output, verifier logs, extracts and receipts remain. Borrowed RT/canonical inputs were not removed. Restore this work tree from its archive before reusing the diagnostic image; rebuild from current matching RT inputs when needed.
