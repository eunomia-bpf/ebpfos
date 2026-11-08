# Private mapping policy versions, October 16

The [source-backed continuation](source-analysis.md) replaces this first step's
copied baseline body with the original retained Linux IR and adds CPU moves.

Two BusyBox process groups concurrently use different verified versions of a
VMA split policy in one four-CPU KVM kernel. Four workers and their four forked
children complete136 policy/data checks. The deny policy returns EINVAL;
the allow policy permits mprotect to split the mapping. A separate native
Linux guest runs both policies and has the same results. This first step uses
private, diagnostic vmalloc-backed mappings, not vDSO/VVAR special mappings.

Raw: `results/pp-process-versions-20261016-09/`; preceding failures and controls:
`results/pp-process-versions-20261016-01/` through `-08/`, enumerated with their
full paths in [attempts.csv](data/attempts.csv).
[Outcomes](data/outcomes.csv), [process groups](data/workload.csv),
[costs](data/costs.csv), [binding cost](data/binding-cost.csv) and
[unchanged RT instructions](data/rt-code.csv) are the small extracts.
Run `report.py --run RAW --out EXTRACTS` to regenerate the final guest tables.

RT's existing cold native/BTF contract moves unchanged into
`kernel/kernel/ebpfos/function_contract.h`, kernel commit a4ebb814a.
All six executable sections of its direct-entry linker are byte-identical
under the retained RT compiler flags. The new generic pure-function lease
checks the independently verified global, actual native ABI and layouts,
non-sleepable context, absence of helper/kfunc/tail calls and private JIT
stacks, and owns a reference to the loaded graph. It changes no verifier
rule or limit. The diagnostic VMA owner fixes the slot's native prototype;
callers cannot supply an arbitrary address. Six cold refusals cover a helper,
wrong return width, root export, absent native type, closed descriptor and
unknown version. Refused preparations preserve the old binding.

Selection happens before mmap, and the created VMA owns its operations and
program reference. Linux's unchanged VMA splitter invokes its ordinary
`vm_ops->may_split` callback. No version lookup, invocation gate or counter
is inserted on that call. Existing mappings retain their policy after the
selection changes; new mappings take the new policy. Fork retains the object
binding. The loader closes its handles before releasing the four ready
workers; mapping/file references preserve the code. Full unmapping releases
the references and module removal succeeds. Shared Linux services and layouts
stay common. This demonstrates the design's private-object level, not a
process-wide override of arbitrary calls or shared scheduler state.

The exact clock is TSC at2,200,000kHz before/after both guests. Each version
has1,024 windows of1,024 callback calls, alternating versions. Median
callback-plus-loop cost is11.094ns compiled versus13.242ns native, for both
versions; compiled window p99 is40.95/41.87ns. These are batch-normalized
callback costs in separate guests with one loaded copy, not single-call
latency tails, syscall costs, a speedup proof or universal zero overhead.
The additional version-selection instructions on the existing call are zero.

GCC13.3 builds the diagnostic/native image; Clang18.1.3 emits the BPF objects.
The booted image is Linux7.1.8-b809cfaaf37b-dirty #63, not the current RT
image. Its matching source/header cohort is b809cfaaf37b. Raw logs preserve
an initial current-header offset mismatch and the actual stock refusal of a
non-sleepable SYSCALL root; the final pure globals load in RAW_TRACEPOINT
context without attaching a tracepoint. Their independently checked exports
are entered by the native VMA callback, not by a BPF invocation wrapper.

The initial deny source reproduces Linux's constant special_mapping_split
body; the allow version is an intentional policy change for private fixture
pages. This step does not claim automatic compilation of that source unit,
a complete memory subsystem, arbitrary object discovery, process-wide view
selection, live mutation of an existing mapping's binding or shared-state
policy compatibility. The next source step should consume the retained
original Linux IR through the normal compiler instead of the copied body.
