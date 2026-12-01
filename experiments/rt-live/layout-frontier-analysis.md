# Admit unused opaque addresses at native entries

**362 functions linked in place together (+3):259 scheduler (+3),103 other
functions. Canonical BusyBox membership stays134/1,012.** The three arrivals are
alloc_rt_sched_group,free_rt_sched_group and unregister_rt_sched_group.
They are the original no-op/constant-return implementations in the
!CONFIG_RT_GROUP_SCHED branch of kernel/sched/rt.c. This gains bindings for
configuration-disabled task-group bodies; it establishes no execution of
real task-group scheduling logic and no new BusyBox-path member.
[Functions](../../archive/experiments/rt-live/layout-frontier-data/functions.csv),[modules](../../archive/experiments/rt-live/layout-frontier-data/modules.csv).

RT takes the complete three-function logical_argument_layout class from its
preceding13-function ABI cut,with cpu_idle_poll as the unchanged result-ABI
refusal control. The latest completed WK022753 census's11 newly own-admitted
unlinked offers still have recorded real-callee or absent-symbol obligations;
this step does not count those as executable graphs or wait for another workstream.

The three sources already represent their unused pointers as64-bit scalar
words. The retained C debug declarations name an incomplete task_group record,
with no size or members. entry_abi incorrectly required complete pointee layout
before reaching its existing erased-unused-address case. These bodies have no
executable use of those words:alloc returns1,and the other two return void.
No field offsets,lifetime or memory capability can be obtained from them.

One generic read-only compiler rule now permits this case only for an unused
64-bit integer formal whose source is a pointer to an unsized,memberless,named
C forward declaration. The existing type comparator retains nominal name/kind,
pointer width and qualifiers. Debug-only uses do not count as executable uses.
A physical pointer,any executable word use,wrong width/name/kind/qualifier,
address space,complete record or sized forward declaration keeps its ordinary
refusal. No integer is converted into a pointer;no new trusted/non-null/extent
fact is supplied. Complete incoming-object checks remain for pointer consumers.
The loaded global still undergoes the unchanged verifier and L1 callable checks.

Before/after checker binaries use the same current frozen header closure;only
entry_abi.cpp differs. All four actual input IR files remain byte-identical
through paired audit:three logical_argument_layout refusals become compatible;
cpu_idle_poll remains physical_result_register. Its optimized source returns
void against the native result register;this rule does not invent a value.
Thirteen typed LLVM control modules yield26 matching before/after results,
including two alias positives and ten preserved negative boundaries. Controls
never link or execute. The final stricter forward-declaration guards reproduce
all nine actual object/IR/authority files sent to KVM byte-for-byte.
[Paired real audits](../../archive/experiments/rt-live/layout-frontier-data/paired-checker.csv),
[controls](../../archive/experiments/rt-live/layout-frontier-data/controls.csv),
[same-header comparison](../../archive/experiments/rt-live/layout-frontier-data/compiler-sources.csv),
[final artifacts](../../archive/experiments/rt-live/layout-frontier-data/final-artifacts.csv).

Separate native,normal and forced-workload-failure four-CPU/2GiB KVM guests pass.
Both compiled arms freshly admit,link,update and restore362 functions with
zero load/cold/runtime errors. All359 residents publish in the first journal;
the three arrivals publish together at the next switch point in the second.
Every5,774 entry-byte observation matches actual native locations and dumped
JIT exports. All359 prior object/IR/field triples and site rows remain exact.
All new roots independently verify:alloc processes9 instructions,the two void
functions6 each,under the unchanged1,000,000 limit,in both separately loaded
copies and both compiled arms. This runtime intake claims zero new source
own-body/closure admissions;these originals were already admitted by WK.
[Arms](../../archive/experiments/rt-live/layout-frontier-data/arms.csv),[journals](../../archive/experiments/rt-live/layout-frontier-data/journals.csv),
[progress](../../archive/experiments/rt-live/layout-frontier-data/progress.csv),[entry bytes](../../archive/experiments/rt-live/layout-frontier-data/entry-bytes.csv),
[arrival loads](../../archive/experiments/rt-live/layout-frontier-data/arrival-loads.csv),
[retained triples](../../archive/experiments/rt-live/layout-frontier-data/retained-triples.csv),
[class outcomes](../../archive/experiments/rt-live/layout-frontier-data/class-outcomes.csv).

Native completes2 BusyBox blocks,normal60 including2 at362 active,and forced
failure58 plus179 partial-tail bytes. All complete bodies equal the separate
native oracle. Partial tails receive no complete-block credit;the injected
failure triggers successful rollback and receives no successful-workload credit.
[Workload](../../archive/experiments/rt-live/layout-frontier-data/workload.csv). These are binding/workload checks,
not individual source result/state differentials or observed hits at the three
new entries. Per-function hits,differential-failure counts and median/tail prices
remain unmeasured;no new timing study runs.

The actual JIT/native readback contains45 decoded rows for all three full bodies
and their execution-native duplicates. No aligned direct caller edge to these
entries is found. alloc has9 JIT instructions/27B versus4 native/15B;the void
functions each have8/22B versus3/10B. For every root,the five extra instructions
are one extra3-byte NOP,one extra4-byte ENDBR64,and PUSH RBP/MOV RSP,RBP/LEAVE.
That is two landing/padding instructions and three frame instructions,12 extra
bytes. Constant-result and return instructions match in count. Every instruction
is listed with its origin;no calls,argument copies,spills,bounds checks,boundary
calls or global loads occur in these no-op bodies. The stock JIT's extra frame
and landing work remains;this cold audit fix removes no hot instruction and
establishes no within-few-nanoseconds performance claim.
[Sizes](../../archive/experiments/rt-live/layout-frontier-data/code-summary.csv),
[all instructions/origins](../../archive/experiments/rt-live/layout-frontier-data/instruction-origins.csv),
[transfers](../../archive/experiments/rt-live/layout-frontier-data/code-calls.csv),
[caller readback](../../archive/experiments/rt-live/layout-frontier-data/code-native-callers.csv).

Existing or compiled callers use a switch-time-resolved direct jump. Ordinary
calls add no framework lookup,lock,atomic,counter,argument adapter or
bpf_prog_run. Existing text-poke/ftrace synchronization precedes stop-machine
publication per journal transition;the text writes do not all occur with CPUs
stopped. Task/runqueue layouts remain unchanged. Old graphs remain pinned for
suspended frames;general frame drain,reclamation,effect undo and live-layout
migration remain open. Immutable compiled callees need caller re-emission to
select another graph.

All three guests boot the unchanged aa83 image/8518 registered interfaces with
registration/replacement errors0/0. Linux7.1.8 build6,LLVM/Clang18.1.3,BPFv4
source bodies and BPFv3 manager remain. The prior L1/verifier extensions and
inherited2048-subprogram ceiling remain distinct from upstream256. No kernel,
verifier semantics,budget,JIT,interpreter,cache or KOperation change or
whole-image batch is introduced. Preparation keeps the explicitly retained
mixed catalog SDK/source producer;the checker alone is rebuilt from the same
current header snapshot. Source units are WK234507's retained originals.
[Image identities](../../archive/experiments/rt-live/layout-frontier-data/images.csv),
[actual tools](../../archive/experiments/rt-live/layout-frontier-data/tools.csv),
[dependencies](../../archive/experiments/rt-live/layout-frontier-data/dependencies.csv).

The first host control launch found the copied baseline checker lacked execute
permission. Its PermissionError is retained;marking that owned binary executable
and running against the same-header baseline yields all13 final controls.
No guest,program or verdict changes for this setup correction.
[Diagnostic](../../archive/experiments/rt-live/layout-frontier-data/diagnostics.csv).

Raw:results/rt-layout-frontier-20261017-01/,with before/,after/,final/ preparation,
paired-checker/ same-IR audits,kvm/ guest output,and code/ plus code-focus/
assembly/binaries. inputs.zip retains exact before/after C++/header closures,
typed controls,actual runtime/graphs/readback and scripts;its canonical SDK/source
dependencies are referenced by hash rather than duplicated. The accepted next
intake is current-functions.json.gz plus artifacts/ for the three new roots;
all359 residents keep their prior canonical paths. Raw/build retirement follows
analysis/CSV push and preserves canonical inputs.

After `46c976e76` and its30 CSVs were pushed, RT removed only its completed
layout-frontier build leaf and published preparation/guest/code trees: 8 paths,
9255 regular files, 547389440 unique allocated file bytes.
No live process referenced those paths. Deep raw citations above now identify
retired output; committed extracts retain observations. All1088 current362
artifact/image references and its manifest remain hash-identical. All4 retained
source/runtime/SDK dependency archives pass CRC; inputs.zip also retains the
actual JIT/native assembly/binary readback. Canonical362 triples, current image,
manifest and all input archives remain, with two reusable RT build roots.
[Removal inventory](../../archive/experiments/rt-live/layout-frontier-data/retirement.csv).
