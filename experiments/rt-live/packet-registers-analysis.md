# Native register restoration: 342 functions linked together

**Functions linked in place:342 (+3), including239 kernel/sched and103 other
functions. Canonical BusyBox membership:133/1,012 (+3).** All3 arrivals publish
together at the next switch point:name_to_int,pcpu_next_fit_region and
pcpu_next_md_free_region. This runtime preparation rule adds no scheduler name.
[Class before/after](../../archive/experiments/rt-live/packet-registers-data/class-before-after.csv),
[modules](../../archive/experiments/rt-live/packet-registers-data/modules.csv), [intake](../../archive/experiments/rt-live/packet-registers-data/intake.csv),
[every function and per-call cost cell](../../archive/experiments/rt-live/packet-registers-data/functions.csv).
Individual execution hits, per-function differential counts and median/tail
costs remain unmeasured. New timing samples:0,following the maintainer's stop.

The completed BusyBox intake had four originals refused by register_entry's
compiler_packet_remains gate. Actual old-selector replay on the current ELF
reproduces rc7 for all4. The complete native/source prototype, source-position,
register-width, calling-convention, original read-only/noncapture packet and
existing-caller checks already pass. LLVM inlines the original packed body into
the public native C-register entry, but a private alloca remains:three bodies
store its address in a synchronous loop-callback context;reusable_anon_vma keeps
a readonly consumer after one reader inlines. Ordinary SROA cannot remove it.

Requiring that private storage to disappear was an optimization policy, not a
public ABI or memory-safety proof. The generic selector now reports
packet_eliminated=false and packet_allocas_remaining=1 at that stage rather
than refusing otherwise-compatible native registers. Typed stores, all original
consumers, complete source metadata and memory effects survive. No packed source
wrapper remains after inlining. The storage keeps its ordinary function lifetime;
there is no shared scratch, shortened lifetime, invented pointer capability,
callee substitution or per-function setup. Every resulting graph must still
pass the unchanged actual verifier and cold native-entry checks. All other ABI
refusals and LLVM validity checks stay in place. This changes a compiler
preparation gate, not verifier semantics or proof budgets.

Ten compiler controls pass. They retain pointer-width, duplicated packet-index,
wrong-width, wrong-record, existing-packed-caller and used-pointer-bit refusals.
The new readonly opaque-consumer control leaves one private alloca and its real
read call intact, while the existing eliminated-packet control still removes
its storage and extra calls. Independent native C and restored-register IR
match8,643 host return/writable-word/guard-word pairs. These are bounded host
compiler diagnostics, not KVM execution or a general semantic proof.
[Controls](../../archive/experiments/rt-live/packet-registers-data/compiler-controls.csv),
[host comparisons and explicit storage scope](../../archive/experiments/rt-live/packet-registers-data/host-comparison.csv).
Both initial and final control executions remain raw;their comparisons are
not counted twice.

All4 real graphs now emit through the ordinary C++ compiler/LLVM pipeline and
prepare native entry sites. Actual KVM replacement-context loads admit3 full
graphs at204,486 and330 processed instructions under the unchanged1,000,000
limit. Each admits in two separately loaded copies in both compiled arms.
reusable_anon_vma still rejects at-22 before checking a body:replacement
requires a scalar or void result,processed0. All4 such real rejections remain
visible;it stays native and receives no link credit. No result-contract check
is bypassed. [All actual object-load attempts](../../archive/experiments/rt-live/packet-registers-data/all-load-attempts.csv),
[verification work](../../archive/experiments/rt-live/packet-registers-data/verification-work.csv),
[class outcomes](../../archive/experiments/rt-live/packet-registers-data/class-before-after.csv).

Fresh separate native,normal and forced-workload-failure KVM use the same actual
image,controller,manager and BusyBox workload. Both compiled arms publish the
retained339 in281+58 journals,then all3 eligible arrivals in one journal,reaching
342 together. Both process343/343 distinct offers,including the one refused
result contract. Every342 native entry restores,with zero controller errors,
cold refusals or duplicate observations. Exactly **7,140 entry-byte checks**
match the actual native locations and dumped compiled exports. All339 preceding
canonical graph/authority/IR paths and bytes remain exact;none is refreshed or
substituted by this rule. [Arms](../../archive/experiments/rt-live/packet-registers-data/arms.csv),
[progress](../../archive/experiments/rt-live/packet-registers-data/progress.csv), [journals](../../archive/experiments/rt-live/packet-registers-data/journals.csv),
[offer receipts](../../archive/experiments/rt-live/packet-registers-data/offer-receipts.csv),
[entry-byte parts](../../archive/experiments/rt-live/packet-registers-data/entry-byte-parts.csv),
[retained triples](../../archive/experiments/rt-live/packet-registers-data/retained-triples.csv).

Native completes2 BusyBox blocks;normal completes59,including2 with342 active;
forced failure completes53 plus179 partial tail bytes. Every complete output
body matches native. Partial output has no completed-work credit. These are
workload and binding differentials,not individual function result/state proofs,
a measured failed-differential count or source-hit observations.
[Workload](../../archive/experiments/rt-live/packet-registers-data/workload.csv).

Machine-code readback retains all3 complete callable graphs,the original native
bodies and7 aligned native caller bodies/call sites:1,157 JIT instructions and
169 native instructions,plus the169-row execution-native duplicate,1,495 decoded
rows total. Root-only counts would hide outlined work. The complete graphs are:

| Function | Compiled graph instructions/bytes | Native body instructions/bytes |
|---|---:|---:|
| name_to_int |288/992|25/75|
| pcpu_next_fit_region |499/1,768|92/270|
| pcpu_next_md_free_region |370/1,289|52/181|

These static graph differences are not dynamic executed-instruction counts or
per-call costs. Every graph includes a root, bounded group/callback/step bodies
and ordinary readonly-load helpers. The readback exposes native-entry landing
pads/frame saves, private packet/context initialization, stock-inlined bpf_loop
bounds/iteration/callback transport, source guards, spills and readonly-helper
probe filters. For example,name_to_int retains two nested stock-inlined loop
levels;the original native body has one direct source loop. The main root's
53 instructions alone cannot be compared with the25-instruction native body
as a whole-call cost. No timer or work budget is removed to shorten that path.
[Complete graph shapes](../../archive/experiments/rt-live/packet-registers-data/callable-graph-shapes.csv),
[all decoded instructions](../../archive/experiments/rt-live/packet-registers-data/instructions.csv),
[function counts](../../archive/experiments/rt-live/packet-registers-data/code-counts.csv),
[actual transfers](../../archive/experiments/rt-live/packet-registers-data/calls.csv),
[callers](../../archive/experiments/rt-live/packet-registers-data/native-callers.csv),
[register uses](../../archive/experiments/rt-live/packet-registers-data/register-mentions.csv).
This step claims no exhaustive one-to-one source-instruction correspondence,
hot instruction removal or speedup. Removing those compiler-loop/memory extras
while retaining their actual safety obligations remains open. Framework binding
stays a switch-time-resolved direct JMP,without a per-call lookup,lock,atomic,
controller or bpf_prog_run wrapper. Private source/compiler stack work is reported
rather than hidden as zero overhead.

All3 KVM boots use4 CPUs/2GiB and register8,459 native interfaces with return0/0.
They retain actual TSC before/after;no timing experiment runs.
[Registry](../../archive/experiments/rt-live/packet-registers-data/registry.csv), [actual runtime inputs](../../archive/experiments/rt-live/packet-registers-data/runtime-inputs.csv),
[images](../../archive/experiments/rt-live/packet-registers-data/images.csv). The unchanged actual context8459 ELF
is3e8f9bd6039b42ed6ab74fd262930c0e6559782c1f153a1ed4dba92c3b842f7c;
boot9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d.
Linux7.1.8 build6,kernel82e05fed7,LLVM18.1.3/BPFv4 sources and the BPFv3
capacity281 manager are the actual identities. Source emission reuses the
retained compiler/SDK mixture with only the generic C++ register selector
rebuilt against captured headers. The inherited2048 subprogram ceiling remains
unchanged and is not upstream256 compliance. No kernel/image rebuild or later
header/catalog mixture is introduced.

Data layout stays unchanged. Stock ftrace text batching uses its own CPU
synchronization,followed by stop-machine publication;the writes are not all
performed with CPUs stopped. Old graphs stay retained for suspended frames.
Full drain/reclamation,effect undo and layout migration remain open. Previously
compiled immutable call targets need caller re-emission to change bindings.

The first host result collector omitted339 baseline names from its candidate
metadata and stopped with KeyError __checkparam_dl. Adding those existing names
repairs extraction without changing any guest or verdict;the first table and
failure remain raw. [Diagnostic](../../archive/experiments/rt-live/packet-registers-data/diagnostics.csv).

Raw:results/rt-packet-registers-20261017-01/. Canonical next intake:
current-functions.json.gz. The next reusable selector is
.build/rt-whole-scheduler-20261016-01/arrivals/packet-registers/register-entry.
The input archive retains all343 offered triples,
all4 original failed preparations,new selector/source/include closure,50 provider
inputs,actual compiler controls,manifests and recipes. A separate archive retains
573 actual build dependencies,including libbpf. All48 unchanged tools are
byte-checked against the retained catalog archive;the new49th tool is archived
here. The reusable runtime and actual image remain at their existing stable
paths. [Archives](../../archive/experiments/rt-live/packet-registers-data/archives.csv), [tools](../../archive/experiments/rt-live/packet-registers-data/tools.csv),
[selector build inputs](../../archive/experiments/rt-live/packet-registers-data/selector-build-inputs.csv).
No whole-image batch,new KOperation,verifier/JIT change,code cache or budget
increase is part of this step.

After feature `bc7e1addb` and its analysis/extracts reached origin/main,
removed the completed packet-registers scratch:2,766 files/380,984,605
logical bytes. Inventory preceded deletion; all342 canonical triples, four
original failed preparations, new reusable selector,573 archived build inputs
and48 unchanged compiler/SDK tools passed readback. All343 offered triples,
342 durable canonical triples, three raw KVM boots, exact controls, actual
image/runtime/selector and complete code readbacks remain. Two RT build roots
remain. [Retirement](../../archive/experiments/rt-live/packet-registers-data/retirement.csv).
