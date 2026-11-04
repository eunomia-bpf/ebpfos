# Original allocator metadata now switches on live Linux objects

The runtime now runs original `pcpu_block_update` as a third independently
published component beside the existing eight-entry VMA/scheduler and
three-entry filesystem components. This increases simultaneous replacement
from eleven to twelve original entries. Both allocator versions execute from
real BusyBox callers and write the actual per-CPU allocator metadata in place.
Separate native and compiled KVM runs pass 181 checks. A fresh candidate-cleanup
regression passes 161. No new WK body-admission gain is claimed.

The new component is a leaf with one original export and its compiled scalar
helpers. It is the lane's earlier small allocator target, now reached through
its actual Linux entry rather than contained private objects. WK's completed
open-boundary `20261014T181433Z` admits it with closure;
[the exact row](../../../archive/experiments/rt-component-runtime/native-entry/allocator-data/wk-selection.csv) is retained. It owns writes to
seven integer fields of `pcpu_block_md`: offsets 0/4/8/12/16/20/24, four bytes
each. `nr_bits` at 28 is read-only here. The object has eight signed 32-bit
fields and stays 32 bytes. Grouping gives no additional field authority.

The source is selected recursively from the matching execution image's
retained `mm/percpu.o`, read in place. Its two original TZCNT instructions (count trailing zero bits) pass
through the existing C++ MC lifter, then the existing source ABI/type tool,
field tool, imports, context lowering, LLVM passes and BPF emission. This lift
uses the existing scalar count implementation; it adds no KOperation. One
version uses the selected source, the second ordinary O3 on the same source.
No source algorithm is rewritten and this leaf needs no native call import.
Other current-stage native dependencies remain governed by the declared set.

The lifter selects the BPF target before the source audit. The first host
attempt supplies an x86 adapter and correctly receives `incompatible compiled
target`. Compiling the adapter for its provider's actual BPF target repairs
that stage mismatch. Complete source-record and physical-ABI checks remain.
The native comparator continues to run the actual native Linux definition;
the lifted BPF body is not used as its own oracle.

## Objects, typed publication and live state

[The three components](../../../archive/experiments/rt-component-runtime/native-entry/allocator-data/components.csv) use six objects:
`component1.o/2.o`, `component3.o/4.o` and `component5.o/6.o`. Member calls are
ordinary BPF subprogram calls within each immutable graph. The existing
compiled C manager instantiates `ebpfos_tracing_set` a third time, with one
member, ABSENT and epoch zero. A checked cold request selects group 2; groups 0
and1 retain their original behavior and request layout. No new policy is
implemented in native C++: it prepares objects, transports requests and
observes results. The runtime's product C performs the load, registration,
update, quiescent wait and inverse. Ordinary source calls read no new journal.

The actual native BTF function is 52319, prototype 22370; its object type is 52317.
The loading interface binds that typed entry, and the source-generated field
table is supplied before verification for the actual source writer. The
[missing-authority control](../../../archive/experiments/rt-component-runtime/native-entry/allocator-data/verifier.csv) rejects its first
store at offset 24 with EACCES after 64 processed instructions. Supplying the
seven exact source spans admits the two actual entry programs at 750/650
processed instructions. The manager processes 4,206. Every recorded limit is
1,000,000. No verifier rule, argument trust, budget, kernel or registration
change is introduced.

[Program records](../../../archive/experiments/rt-component-runtime/native-entry/allocator-data/allocator-programs.csv) retain real IDs 33/35,
BTF target 52319, lengths 350/327 BPF slots, seven function records and JIT
lengths 2,151/1,997 bytes. Actual source calls access live kernel objects through
the entry pointer; they neither copy a private object nor call the original
native implementation as fallback.

Both previous original modules and all four old authority tables stay
[byte-identical](../../../archive/experiments/rt-component-runtime/native-entry/allocator-data/source-regression.csv). The allocator adds two
new field tables, each granting the same seven source writes. Source layouts
and prototypes remain compatible across this publication. There is no layout
migration in this live-entry run.

## Calls in flight, removal and native comparison

The primary and filesystem groups publish first, followed by allocator epoch
one. Each of eight trials retains the existing held exec switch, held file-open
switch and two partial-update reversals, then switches the allocator. A gated
child reaches its old allocator entry during exec/exit. Version markers are
recorded before the diagnostic delay and after the complete source body.
The compiled update returns only after that old call finishes; first and last
markers stay in its old version. The allocator reaches epochs 2 through 9.
Its eight [histories](../../../archive/experiments/rt-component-runtime/native-entry/allocator-data/allocator-trials.csv) confirm both other
registration journals remain byte-identical during each allocator switch.

The initial held worker merely mounted/unmounted tmpfs and did not reach the
selected allocator entry in its own task. That failed schedule supplies no
held-switch credit. The final schedule forks all gated children before any
threads, records their actual PIDs, then creates the waiting workers. This
avoids fork-after-thread setup and establishes overlap from actual entry
observations rather than the expected behavior of a filesystem syscall.

Between switches, actual BusyBox commands mount tmpfs, create and copy a file,
compare and print its contents, then unmount. Across both versions the
allocator completes 21,049 observed calls: 10,686/10,363. BusyBox accounts for
7,734/8,321, total 16,055. Eight old calls complete with matching version markers;
final entered/completed counts conserve every call, with no local errors.
The [counts](../../../archive/experiments/rt-component-runtime/native-entry/allocator-data/allocator-counts.csv) also remain unchanged in each
retired version after subsequent ordinary workloads.

Compiled removal executes one synchronous inverse and closes both retained
program descriptors after the binding is gone. The allocator journal reaches
ABSENT/epoch 10, while the primary and filesystem journals remain active at 9
and unchanged. A further BusyBox allocator workload completes without advancing
retired allocator counters. That absence workload uses the restored original
Linux definition and receives no compiled allocator execution credit. The
existing filesystem component is removed afterward while the primary remains
published; its live-file checks still preserve completed data. No source
state or journal snapshot is restored.

Native Linux boots separately on the same image and keeps its original bodies.
A native-only entry/return observer pair records 32 actual BusyBox calls,
including all eight fields before and after, plus the original `start`/`end`
arguments. Matching is per actual task; the selected leaf has no callbacks,
and its allocator metadata lock excludes nested updates in that context.
Every retained record has one entry and one completed return. The records are
transferred as diagnostic inputs to the compiled guest after its native run.
Both compiled versions replay all 32 against bounded writable packets and match
all 64 complete resulting states. [Native transitions](../../../archive/experiments/rt-component-runtime/native-entry/allocator-data/allocator-samples.csv),
[replay verdicts](../../../archive/experiments/rt-component-runtime/native-entry/allocator-data/allocator-replay.csv). These packets provide a
separate exact differential; actual entry-execution credit comes from the
published programs' live calls above. No guessed range restriction is imposed
on captured arguments.

All nine four-line allocator workload outputs match native Linux, as do the
existing seventeen BusyBox outputs and 256 cases each for file contents,
directory/symlink types, exec results and mapping split/merge behavior.
The existing scheduler scalar differential retains 1,024 matches. The 181 checks
comprise 98 current primary checks, 44 existing component checks and 39 allocator
checks. [Checks](../../../archive/experiments/rt-component-runtime/native-entry/allocator-data/checks.csv) retain their individual verdicts.

## Timings, regression and limits

[Allocator timings](../../../archive/experiments/rt-component-runtime/native-entry/allocator-data/timings.csv) have eight switch samples and
one removal sample. Request-to-update-return ranges 255.341–459.526 ms, median
451.112 ms. Removal takes 160.249 ms. These include deliberate held calls,
diagnostic observations and L1 grace periods. The prior eight-entry switch
median is 3,608.485 ms; three-entry timing remains separately recorded. Small
fork/exec/wait medians are 1.463 ms native and1.855 ms compiled; ordinary
mmap/touch/munmap medians 68.009/69.963 us. These observations do not isolate
switchability overhead or establish zero-cost ordinary calls.

`results/rt-allocator-prepare-regression-20261014-01/` freshly runs the prior
candidate-cleanup mode with the final common sources and the old group
selector range. Its 102 primary and 59 component/preparation checks pass:
161 total. Actual timer rejection still reverses three candidate descriptors,
fresh-map retry and stale cleanup retain their prior semantics, and both old
components still switch. The new allocator group is absent from that mode.
Historical 119 filesystem and 130 rseq checks are reused committed extracts,
not new execution or new raw re-extraction.

The first fresh-regression extraction fails after its current execution checks
because the previously published historical rseq raw directory has retired.
`extract_setup.py --saved-regression` now accepts the committed historical
extracts; `extract_multi.py` supplies its existing `multi-data/` tables. New
execution checks still read the fresh raw outputs. The 181-check main extraction
is byte-identical before and after this reporting repair. The failed traceback
is retained with the fresh run. No KVM rerun, compiler input substitution or
canonical copy is made for the reporting change.

Five fresh raw roots are documented in [runs.csv](../../../archive/experiments/rt-component-runtime/native-entry/allocator-data/runs.csv):

- `results/rt-busybox-allocator-20261014-01/`: host target mismatch; no KVM.
- `results/rt-busybox-allocator-20261014-02/`: native observer load refuses kernel-structure reads because the new object omitted GPL license metadata. The object's license section is fixed; no checking rule changes.
- `results/rt-busybox-allocator-20261014-03/`: native workload completes and compiled entry programs admit, but its mount worker does not provide the requested old call in flight.
- `results/rt-busybox-allocator-20261014-04/`: final separate-native/eBPF pair passes 181 checks.
- `results/rt-allocator-prepare-regression-20261014-01/`: fresh prior mode passes 161; historical report-input repair as above.

Every guest uses real four-vCPU, 1 GiB KVM and retained L1 image
`.build/rt-native-entry-20261014-01/image-final`, source commit
`afcb9745d94aecc2c106f8908342d2ff27172d3b`, bzImage SHA256
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`.
It has the existing generic L1 substrate and approved verifier extensions;
it is not an unmodified stock kernel. LLVM 18.1.3 and the separate retained
component/runtime compiler bundles are unchanged. Native observers process
119/4,778 instructions and private replays 675/576, with unchanged limits.
Executed C/C++/header/runner snapshots match final source files. Failed build
work is archived and checked before expanded duplicates are removed, after
this analysis and 71 CSVs are pushed. Canonical IR, BTF and images stay in place.
No whole-image batch runs.

This is a compatible replacement of one more actual Linux entry, not a complete
allocator replacement or a general composition proof. The original source leaf
performs no callback/timer/work registration; its runtime entry registration is
owned and reversed by the compiled journal. General source-effect discovery,
complete compiled object preparation, all-user incompatible layout migration
and physical reclamation remain open. Twelve measured originals do not
establish 80% BusyBox coverage or alter WK's independent admission totals.
