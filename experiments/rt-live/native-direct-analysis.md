# 343 functions linked with native boundary inlining

**Functions linked in place:343 together, including240 kernel/sched and103
other functions; canonical BusyBox membership134/1,012.** The framework now uses
P's existing generic direct-body inliner on RT's actual coherent8459 image.
It removes33 extra native forwarding edges:32 register tail jumps and one
packet call. All33 whole boundary paths are smaller, with92 fewer static
instructions in total. No new timing study runs; every individual hit,
differential and median/tail cost cell remains unmeasured.
[Functions and cost cells](../../archive/experiments/rt-live/native-direct-data/functions.csv),
[modules](../../archive/experiments/rt-live/native-direct-data/modules.csv), [intake](../../archive/experiments/rt-live/native-direct-data/intake.csv),
[all boundary shapes](../../archive/experiments/rt-live/native-direct-data/native-boundary-shapes.csv).

The intake began at342. WK then published complete admissions for
update_rq_clock and cpu_util. The ordinary RT pipeline exports the complete
update_rq_clock graph, including its actual sched_clock_cpu provider, and
prepares its real entry. cpu_util retains its packet_descriptor/needs_register_abi_lowering
refusal:three compiled transport arguments versus four native arguments.
The check remains intact. Initial direct emission of the body-only provider
handoff was diagnostic:it omitted the complete linked provider/export pipeline
and was refused. Preparation uses the archived complete joined graphs and
normal C++ tools instead. SCH published update_rq_clock's343-function runtime
result in6a8214c00 before this run completed. This step coalesces that committed
baseline and credits **zero additional names**, preserving all343 on the new
native image. [Candidates](../../archive/experiments/rt-live/native-direct-data/candidates.csv),
[canonical changes](../../archive/experiments/rt-live/native-direct-data/canonical-changes.csv),
[SCH's credited arrival](../../archive/experiments/sch-file-link/cpu-offset-joins-20261017/entry-analysis.md).

The actual registration list legitimately retains several checked exports for
one source function. The standalone inliner previously called the parser in
compiler-source lookup mode and aborted on that ambiguity. It now requests
registration-entry mode,which selects distinct exported entries. Existing
entry uniqueness,contract-target and directive checks still reject. No kernel
call contract,verifier rule,budget,JIT or native binding permission changes.
Eleven controls pass,including a valid original-plus-export registration,
duplicate entry,unknown contract target,unknown directive,idempotence,wrong
original,unregistered/unknown-prefix entries and extra-store/second-call
forwarder refusals. Independent native before/after implementations match
16,384 complete return/state pairs on the host and in one actual KVM family
run. That bounded family is not33 individual Linux boundary proofs.
[Controls](../../archive/experiments/rt-live/native-direct-data/compiler-controls.csv),
[KVM family](../../archive/experiments/rt-live/native-direct-data/family-KVM.csv).

The inliner refreshes33 of248 existing ABI/packet entries in the current
137,516,668-byte native IR. It copies each original body through LLVM's normal
inliner,preserving entry ABI and target attributes,including noimplicitfloat.
All33 actual final machine bodies contain no SIMD register use and no remaining
forwarding transfer to the original. This is the same generic transformation
P measured,integrated into RT's later image without transplanting P's ELF or
later headers. Existing RT entry substrate and its compiled object are exact
retained inputs;SC's concurrent entry-slot source is not consumed.
[Every entry status](../../archive/experiments/rt-live/native-direct-data/native-class.csv),
[actual tools](../../archive/experiments/rt-live/native-direct-data/tools.csv),
[image hashes](../../archive/experiments/rt-live/native-direct-data/images.csv).

The complete old forwarding entry plus original body contains3,623 decoded
instructions;the new entries contain3,531. The32 register boundaries account
for80 fewer instructions;gup_fast_pud_leaf's packet boundary accounts for12.
The old entry portions contain108 instructions:33 IBT landing pads,30 patch
slots/padding,33 transfers,nine argument adaptations and three frame/return
instructions. LLVM folds the transport into the body;required argument work
can remain,and body register allocation/landing pads change. The per-instruction
CSV labels these origins rather than pretending every removed old instruction
has an identical new counterpart. Instructions outside actual symbol extents
are excluded. All decoded rows remain in the native-instructions-* and
native-attribution-* CSVs;raw old/new disassembly is retained.
[Origins](../../archive/experiments/rt-live/native-direct-data/native-attribution-summary.csv),
[all transfers](../../archive/experiments/rt-live/native-direct-data/native-boundary-transfers.csv),
[whole-path totals](../../archive/experiments/rt-live/native-direct-data/native-code-summary.csv).

Only one of the retained342 graphs statically calls these changed native
boundaries:has_pid_permissions calls __ebpfos_native_abi_in_group_p. Actual
loaded JIT exports confirm that call resolves directly to the new registered
body. That boundary changes30→27 whole-path instructions. The report also
reads the complete loaded update_rq_clock graph and aligned native callers,
including outlined/provider bodies;neither a symbol's presence nor static
reachability proves an original-call hit. The remaining32 boundary changes
receive no BusyBox-hit or per-call-speed credit.
[IR call witness](../../archive/experiments/rt-live/native-direct-data/native-call-witnesses.csv),
[actual JIT/native transfers](../../archive/experiments/rt-live/native-direct-data/linked-calls.csv),
[decoded callable code](../../archive/experiments/rt-live/native-direct-data/linked-instructions.csv),
[aligned native callers](../../archive/experiments/rt-live/native-direct-data/linked-native-callers.csv).
All33 original native bodies remain present for their other callers. Direct
entry copies therefore grow .text by13440 bytes;removing the extra
transfer is a code-path improvement with a code-size trade-off,not a measured
nanosecond result. [Section sizes](../../archive/experiments/rt-live/native-direct-data/image-code-size.csv).
Existing compiled loop transport,private contexts,spills,source guards and
read-helper filters remain open compiler work. The framework retains its one
switch-time-resolved entry JMP,with no added per-call lookup,lock,atomic,
controller or bpf_prog_run wrapper.

Fresh separate native,normal and forced-failure BusyBox KVM runs use4 CPUs
and2GiB. The native oracle uses the preceding 9fee image;the compiled arms use
new f3f8. Both compiled arms admit343/343 and cold-link all343 in281+62 journals,
reach343 active together and restore every entry. Controller,load and cold
errors are0;5116 entry-byte checks match the actual native sites
and JIT exports. Native completes2 workload
blocks;normal completes59,including
2 at343;forced failure completes
52 with239
partial tail bytes. Every complete body equals native. Partial output earns
no completed-work credit. These are workload/binding differentials,not
per-function result/state proofs or a measured individual failure count.
All arms register8,459 native interfaces with return0/0 and retain TSC.
The controller and BPFv3 capacity281 manager are unchanged.
[Arms](../../archive/experiments/rt-live/native-direct-data/arms.csv),[workload](../../archive/experiments/rt-live/native-direct-data/workload.csv),
[journals](../../archive/experiments/rt-live/native-direct-data/journals.csv),
[entry-check parts](../../archive/experiments/rt-live/native-direct-data/entry-byte-parts.csv),
[offers](../../archive/experiments/rt-live/native-direct-data/offer-receipts.csv),
[load attempts](../../archive/experiments/rt-live/native-direct-data/all-load-attempts.csv),
[actual runtime inputs](../../archive/experiments/rt-live/native-direct-data/runtime-inputs.csv).

The first native assembly recipe generated initcall order from an already
merged IR member. Linux's per-object counter map collapsed repeated source
counters:only197 ordinary selectors remained;rootfs initialization was missing.
The first KVM boot panicked with Requested init /init failed,error-2 and is
retained as a failed diagnostic. The corrected recipe retains source order and
uses the existing retained_order helper against actual current symbols:
281 ordinary and two separate console initializers are accounted for,with
no selector substitutions. The final image boots and registers correctly.
A missing Python transport import,reusable selector executable bit and final
family collector path were setup/extraction errors;their corrections change
no verifier decision. The successful family guest was not repeated merely to
repair its output path. The failed boot and refused preparation records remain under this run;the host-only setup and extraction corrections are [listed separately](../../archive/experiments/rt-live/native-direct-data/diagnostics.csv).
[Initcalls](../../archive/experiments/rt-live/native-direct-data/initcall-preservation.csv).

All78,020 non-DATASEC BTF records,10 storage descriptions and their member
extents remain unchanged;no storage cell moves. Every graph/authority is
nevertheless rebound through existing C++ image/type relocation and every
native entry site refreshed. 119 sites change coordinates;
0 objects,18 IR files and0
authority tables change bytes. No new memory permissions are inferred.
Actual final ELF is e118bae3452e167c46c32a09a3be511e83e83579b34a0cb5dcd0cdd54954b129;
boot f3f8d7f9ad7e8a5fb32f70cc5d7732bb2ce565f3acf798aec9acd516da9c5c3b.
Linux7.1.8 build6,LLVM18.1.3/BPFv4 source graphs and actual retained L1
82e05fed7 are the measured identities. The inherited2048 subprogram ceiling
is unchanged and differs from upstream256. [Types](../../archive/experiments/rt-live/native-direct-data/type-preservation.csv).

Data layout and task/runqueue state remain in place. Stock ftrace batching
uses its own CPU synchronization,followed by stop-machine publication;the text
writes are not all performed while CPUs are stopped. Old graphs remain resident
for suspended frames. Full drain/reclamation,effect undo,layout migration and
rebinding immutable compiled caller targets remain open.

Raw:results/rt-native-direct-20261017-01/. Its current-functions.json.gz is the
next canonical343-function intake;execution-image/ contains the actual final
ELF/boot pair. Native IR and both final aggregates are retained compressed.
Archives preserve all343 offered triples,the failed and corrected recipes,
complete controls/source,exact RT entry object/headers,38 original machine
inputs and470 actual inliner build dependencies. Forty-nine unchanged compiler
tools are byte-checked against their earlier archives;the new native inliner
is retained here. [Archives](../../archive/experiments/rt-live/native-direct-data/archives.csv),
[build inputs](../../archive/experiments/rt-live/native-direct-data/inliner-build-inputs.csv).
No whole-image eBPF batch,new KOperation,kernel verifier/JIT change,code cache,
new timing study or budget increase is part of this step.

After feature `70b0c439d` and its analysis/extracts reached origin/main,
removed the owned native-direct scratch:8,015 files/2,077,389,041
logical bytes. Inventory precedes deletion;symlink sizes/blocks use lstat.
All343 canonical triples,actual final image,native IR/aggregates,raw KVM,
controls and checked archives remain. The reusable inliner is
.build/rt-whole-scheduler-20261016-01/arrivals/native-direct/inline-packet-entries. Its executable mode is retained. Exactly two RT
build roots remain;no borrowed or foreign tree was removed.
[Retirement](../../archive/experiments/rt-live/native-direct-data/retirement.csv).
