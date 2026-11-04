# Resolve each loaded graph's export at cold link time

**267 functions linked in place together:225 kernel/sched plus42 across11
other source modules;68/1,012 canonical BusyBox members.** Counts are unchanged.
One previously refused, body-identical update now switches to its distinct
compiled graph. [Functions and empty cost columns](../../archive/experiments/rt-live/export-symbol-data/functions.csv),
[module counts](../../archive/experiments/rt-live/export-symbol-data/modules.csv), [version controls](../../archive/experiments/rt-live/export-symbol-data/version-controls.csv).

BTF ordinals belong to one object. The pair interface took the first graph's
ordinal and also required it in the independently loaded second graph. The
[prior control](cold-resident-analysis.md) changes one export's ordinal2→63
by reordering complete LLVM definitions, with every emitted function body
unchanged. Retaining the first graph protected coverage but still refused the
valid update. L1 now keeps the explicit first ordinal and resolves the second
graph's same-named loaded export during cold preparation. A unique export
must pass the existing verified-global, native prototype, register ABI,
layout, qualifier and execution-context checks. Program references retain both
immutable graphs for the journal's lifetime. The controller also reads the
second target using that graph's actual ordinal. No per-function case,
adapter, code cache, verifier/JIT rule or budget change is added.

Kernel change:f01585d73, pushed before the parent gitlink. The main kernel
checkout stays on its existing ebpfos/v7.1.8 branch; the parent stays on main.
The measured image is an incremental native diagnostic: the retained P
machine aggregate plus the rebuilt function_entries.o, linked with Linux's
existing tools and frozen SCH compiler/linker sources (5e04c5a268dd).
Clang/LLVM18.1.3 emits the measured objects; the retained P verifier core
and its limits are unchanged. It is not a full build
of the pinned kernel revision. The old separate-native oracle remains the
same. The image retains its historical2,048-subprogram cap; no pristine
upstream256-budget claim is made.

All267 retained units rebase to that image through the existing C++ image,
field, ABI and entry tools. Every BPF .text section and source-authority table
is byte-identical to its prior selected artifact; all267 native BTF function
IDs stay equal. [Rebase census](../../archive/experiments/rt-live/export-symbol-data/rebase-census.csv).
The reordered update's three per-symbol BPF bodies are byte-identical too.
[Body extents](../../archive/experiments/rt-live/export-symbol-data/unchanged-reordered-bodies.csv). No new source
body or function-name coverage is claimed. Every selected triple is retained
under this run's own raw artifacts; the accepted reordered triple is the
current version, while the refused candidate never becomes current.

Raw: `results/rt-export-symbol-20261016-01/`. Six owned four-vCPU/2GB KVM
boots comprise separate native, full normal/forced-failure runs, an old
controller on the same new image, and two focused negative controls. Both full
compiled arms freshly admit267 original graphs, retain267 together and
restore267 through two journals of234+33. The valid reordered update has
first/second IDs2/63 and different actual JIT targets. The old controller
still refuses it `-95` and retains its first graph. The new controller accepts
it in both normal and forced-failure arms. [Arms](../../archive/experiments/rt-live/export-symbol-data/arms.csv),
[old controller](../../archive/experiments/rt-live/export-symbol-data/before-arm.csv),
[progress](../../archive/experiments/rt-live/export-symbol-data/progress.csv), [journals](../../archive/experiments/rt-live/export-symbol-data/journals.csv).

All4,074 main entry-byte checks pass: actual direct-JMP destinations, both
versions, invalid-wave preservation, reverse rollback and original native-byte
restoration. [Entry bytes](../../archive/experiments/rt-live/export-symbol-data/entry-bytes.csv). Native completes
two BusyBox blocks; normal switching36, including two at267; forced failure33
plus219 partial bytes. Every complete body equals separate native Linux;
partial output receives no complete-block credit. The old-controller control
also matches36 complete native blocks and passes2,037 byte checks.
[Workload](../../archive/experiments/rt-live/export-symbol-data/workload.csv), [control workload](../../archive/experiments/rt-live/export-symbol-data/control-workload.csv).

The deliberately incompatible-prototype diagnostic first stops at BTF load:
its generated unused parameter lacks a retained debug name (`-22`, Invalid
arg#1). That is the one expected offered-load failure in each full arm, with
its checked first graph retained. Adding a debug value alone still loses the
retained variable during finalization in the first focused control. Neither
prerequisite failure receives cold-ABI rejection credit. Installing the
retained parameter after finalization makes both graphs load. The final
focused KVM then refuses the incompatible offered prototype with
`-EPROTOTYPE` (`-91`, descriptor-1), cold-checks the original again and switches
its two eligible control bindings, including the valid distinct graph update.
It restores both and passes10 byte checks/four complete native-matching
BusyBox blocks. [Final cold-ABI arm](../../archive/experiments/rt-live/export-symbol-data/cold-abi-arm.csv),
[all version outcomes](../../archive/experiments/rt-live/export-symbol-data/version-controls.csv).
No incompatible graph is activated or executed.

The initial host build assertion expected the whole BTF byte string to stay
identical and stopped before execution. The relinker reserializes the header
and completes storage descriptions. All existing non-DATASEC records retain
their original IDs and contents. Four DATASECs keep every old VAR and width,
with physical offsets updated by the native link;23 VARs/four storage structs
are appended, no FUNC. [BTF records](../../archive/experiments/rt-live/export-symbol-data/btf-records.csv),
[sections and changed offsets](../../archive/experiments/rt-live/export-symbol-data/btf-sections.csv).
A second overstrict old-offset assertion also stopped; a shell newline
nevertheless launched its dependent rebase, which was interrupted. The final
comparison and rebase complete before any KVM execution. Exact failed source,
receipts and interrupted logs remain; those host stops supply no execution
credit. [Preparation outcomes](../../archive/experiments/rt-live/export-symbol-data/preparation-stops.csv).

Actual JIT/native bodies, loaded callees and static caller paths contain1,152
decoded instructions/four aligned oracle caller edges, with execution-image
address resolution. The accepted mutex root is17 instructions/66B before and
after; its nine-instruction/27B forwarding body stays. Native root9/44B and
the shared native slow path stay distinct from framework overhead.
[Extents](../../archive/experiments/rt-live/export-symbol-data/code-counts.csv),
[every instruction](../../archive/experiments/rt-live/export-symbol-data/instructions.csv),
[transfers](../../archive/experiments/rt-live/export-symbol-data/calls.csv), [callers](../../archive/experiments/rt-live/export-symbol-data/native-callers.csv).
Resolution scans occur only during cold linking. Source entries still use one
five-byte direct JMP; this change adds zero call-path instructions, locks,
atomics, lookups, version checks, tickets, counters or program-run wrappers.
It removes no existing body instruction and makes no latency claim.

Per-function execution hits, return/state differentials, failed individual
differentials and median/tail costs remain unmeasured here. Cost columns stay
blank; new timing samples are zero as requested. Existing native-global trust
and forwarding overhead remain open. Stock text patching and a following
stop-machine publication point retain old graphs; full suspended-stack drain,
physical retirement, source-effect undo and layout migration remain open.
Already-seen later-snapshot names are still deduplicated; this fixes paired
independent-graph preparation, not a general incremental version-update
protocol. Next intake can use WK's newer scoped scheduler admissions without
waiting for a whole module.

After publication, removed finished export-symbol scratch and pushed prior cold-resident verifier/transport bulk. A duplicate-image comparison then stops before deleting either old image file. Its exact total deletion inventory had not yet been written, so retired byte/file totals remain unknown rather than inferred. The native boot image, every ELF section, BTF and decoded symbol match; a scratch reproduction shows that an implicit-output llvm-objcopy section dump rewrites the outer container by eight bytes. Explicit distinct output preserves both inputs and the extracted sections. [Readback controls](../../archive/experiments/rt-live/export-symbol-data/section-readback.csv), [toolchain lesson](../../archive/lessons/objcopy-dump-rewrites-input.md), [retirement inventory](../../archive/experiments/rt-live/export-symbol-data/retirement.csv). The old image pair remains retained. Completed readback scratch is also removed with its inventory written first. No runtime/code/count/timing result changes. Every selected triple, exact source/controls, actual JIT/export/code and latest complete KVM output remain. Operational controller:`.build/rt-whole-scheduler-20261016-01/arrivals/controller-symbol-exports`; image:`results/rt-export-symbol-20261016-01/execution-image/`; selected manifest:`results/rt-export-symbol-20261016-01/current-functions.json.gz`. Two RT roots remain.

After the successor [272-function intake](ready272-analysis.md) and its CSVs
were pushed, retired this run's superseded verifier and guest transport bulk:
1,615 files/9,832,188 logical bytes, recorded in the successor's
[retirement inventory](../../archive/experiments/rt-live/ready272-data/retirement.csv). Exact mutex control
failures, selected triples, source/control archives, JIT/code dumps and the
operational execution image remain. Latest complete KVM output is now
`results/rt-ready272-20261016-01/kvm/`; retired deep transport replay is
unavailable. No binding, admission, workload or timing claim changes.
