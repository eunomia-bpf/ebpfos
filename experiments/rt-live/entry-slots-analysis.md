# Reserved native entries:352 linked together

**Functions linked in place:352 together (+9), including 249 kernel/sched
(+9) and 103 other functions. Canonical BusyBox membership:134/1,012.**
All nine arrivals are scheduler logic bodies,with no tracing-wrapper gain:
default_idle_call, rt_task_fits_capacity, sched_clock_cpu, sched_clock_idle_sleep_event, sched_clock_idle_wakeup_event, sched_clock_stable, sched_clock_tick, sched_clock_tick_stable, task_curr. They publish at the next switch point alongside the343
retained functions. Every complete BusyBox output equals separate native Linux;
both normal and forced-failure runs restore all352 entries. No per-function hit,
differential or per-call median/tail cost is inferred;all those cells remain
unmeasured,and no timing study runs.
[Modules](../../archive/experiments/rt-live/entry-slots-data/modules.csv),[every function/cost cell](../../archive/experiments/rt-live/entry-slots-data/functions.csv),
[intake](../../archive/experiments/rt-live/entry-slots-data/intake.csv),[class outcomes](../../archive/experiments/rt-live/entry-slots-data/class-outcomes.csv).

SC's committed728fff134 L1 substrate can patch a compiler-reserved native
instruction when a function has no ftrace site. Its earlier nine-function
fixture was not an original scheduler switch. This step integrates that
existing substrate with RT's current native-direct image and adds the generic
host entry planner. No kernel source is changed by RT. The native reservation
pass takes SC's entire56-name measured missing-site class,derived from verdicts,
without per-function adapters. It reserves48 entries:38 trace callbacks and10
logic bodies. Six fastcc,one noinstr andone replaceable definition still refuse.
All56 original LLVM bodies remain unchanged;only eligible padding attributes
and the immutable compiler table/NOKPROBE metadata are added.
[Reservation outcomes](../../archive/experiments/rt-live/entry-slots-data/native-reservations.csv),
[all actual prefixes](../../archive/experiments/rt-live/entry-slots-data/native-prefixes.csv),
[SC's prior substrate evidence](../sc-static-calls/NATIVE-ENTRY-SLOTS-20261017.md).
The prior33 direct native boundary bodies remain in the native IR.

The planner reads the same optional pointer/count table as L1,checks its
complete mapped extent,and recognizes the actual ENDBR64 plus five-byte LLVM
NOP. It follows L1's existing-ftrace-first selection. Existing native/BPF
prototype,live-text,context,field authority,reference and ownership checks
remain independent. Table membership grants no invocation permission.
When the table is absent,an actual old ftrace entry produces identical planner
output. Fifteen input controls pass with Clang18;the same15 also pass GCC13
UBSan. They exercise absent/empty tables,truncation,oversized counts,bad
addresses,incorrect instruction bytes and region roles. Repeated membership
has L1's ordinary set behavior. These are host reader diagnostics,not Linux
function execution. [Controls](../../archive/experiments/rt-live/entry-slots-data/compiler-controls.csv).

The first real-table replay refused because this kernel's output .rodata
inherits SHF_WRITE despite Linux protecting its __start_rodata..__end_rodata
range in mark_rodata_ro. The planner now recognizes those actual kernel
boundaries;writable data outside the range still refuses. A host-only copy of
the actual ELF moves all48 valid function pointers into .data and is rejected;
it is never booted. Site-only diagnostics show0/56 prepared with the old
planner on either image,and48/56 with the new planner on the new image.
Those diagnostics deliberately use synthetic compatible flags and establish
only site recognition,not ABI compatibility or admission.
[All site-only rows](../../archive/experiments/rt-live/entry-slots-data/class-sites.csv),
[setup/correction scope](../../archive/experiments/rt-live/entry-slots-data/diagnostics.csv).

The source intake is exactly the48 reserved names from WK221501's retained
own-admitted sources. All50 real compiled providers are rebound through the
existing C++ image/type tools. The normal compiler pipeline emits all10 logic
graphs. All38 trace callbacks retain emitted_native_contract_argument_0 and
are never offered as replacement programs. This does not conflate their
existing own-body verdicts with native-entry admission or silently drop their
argument obligation. P/SC/RT retain transport ownership;U/V retain the actual
pointer contracts. [Candidates](../../archive/experiments/rt-live/entry-slots-data/candidates.csv),
[tools](../../archive/experiments/rt-live/entry-slots-data/tools.csv).

Actual replacement-context loads admit nine complete graphs,in two copies
in both compiled arms. update_cfs_rq_load_avg still rejects with-EACCES in a
real callee at the variable-offset BTF-global read:var_off=(0x0;0x7c),255
processed instructions,unchanged1,000,000 limit. It stays native with no link
credit. The named validation blocks and all raw attempts remain visible.
This is U/V's fixed-array global-read transport obligation;no verifier rule,
source bound,type permission or safety check is relaxed.
[Exact remaining stop](../../archive/experiments/rt-live/entry-slots-data/remaining-verifier-stop.csv),
[all actual load attempts](../../archive/experiments/rt-live/entry-slots-data/all-load-attempts.csv).

Fresh native,normal and forced-failure KVM use4 CPUs and2GiB. The separate
native arm boots the preceding native-direct image;the compiled arms boot the
new slot image. The unchanged capacity281 controller/manager publishes281
then71 entries,including all nine arrivals in the latter journal. Both reach
352 together,process353 distinct offers including the rejected graph,and
restore352. Controller/cold errors are0;one graph rejects in each arm.
**5206 entry-byte checks** match the actual locations/JIT exports,
including restoration of LLVM's original NOP bytes. Native completes
2 workload blocks;normal
57,including2
at352;forced failure completes54 plus
279 partial tail bytes. Complete bodies
match native;partial output earns no completed-work credit. All boots register
8459 native interfaces with return0/0 and retain TSC.
[Arms](../../archive/experiments/rt-live/entry-slots-data/arms.csv),[workload](../../archive/experiments/rt-live/entry-slots-data/workload.csv),
[journals](../../archive/experiments/rt-live/entry-slots-data/journals.csv),[entry-byte parts](../../archive/experiments/rt-live/entry-slots-data/entry-byte-parts.csv),
[receipts](../../archive/experiments/rt-live/entry-slots-data/offer-receipts.csv),
[actual runtime inputs](../../archive/experiments/rt-live/entry-slots-data/runtime-inputs.csv).

The nine actual loaded graphs,the original native bodies,the execution-image
native bodies and aligned native callers are decoded into2652 rows. Every
outlined provider/helper remains in those counts. Detailed code is split into
sub-MB linked-instructions-* CSVs without dropping rows. Source packet/context
transport,stock loop lowering,read-helper filters,spills and source guards
remain compiler work;this step does not remove them or claim a nanosecond
improvement. The hot binding is still a switch-time-resolved direct JMP,with
no added per-call lookup,lock,atomic,controller or bpf_prog_run wrapper.
The new unbound native entries have a reserved NOP instruction;the switched
entries use it for that direct JMP.
The code reader initially rejected rt_task_fits_capacity because its decoded
direct-transfer table was empty. It now writes the empty table with its
schema;all machine instructions remain present. Extraction was repeated,
without repeating a guest. Native callers that inline a source body or reach
it indirectly are not proved to traverse a patched entry. The bound count
is not an execution-hit count. Canonical BusyBox membership stays134.
[Complete code counts](../../archive/experiments/rt-live/entry-slots-data/linked-code-counts.csv),
[actual transfers](../../archive/experiments/rt-live/entry-slots-data/linked-calls.csv),
[callers](../../archive/experiments/rt-live/entry-slots-data/linked-native-callers.csv).

The new BTF contains78033 records versus78030.
78018 old non-DATASEC records are byte-identical.
The two unchanged private runtime VAR descriptions,entry_operations and
entry_retained,move from78029/78030 to78031/78032;their nominal records and
extents match exactly. All original function/prototype/type/tag records keep
their IDs. All ten original storage sections retain their allocations/extents;
2920 allocation coordinates move. Every343 retained
graph,authority table andsite is freshly rebound rather than reusing stale
addresses. 343 old sites,0 old
objects and0 authority tables change.
The first diagnostic demanded ordinal identity for private VARs and stopped;
matching those exact records by name identifies their renumbering without
changing a compiler/verifier gate. The actual C++ linker still checks every
binding. [Types](../../archive/experiments/rt-live/entry-slots-data/types.csv),
[private VAR movement](../../archive/experiments/rt-live/entry-slots-data/renumbered-runtime-variables.csv),
[storage coordinates](../../archive/experiments/rt-live/entry-slots-data/storage-moves.csv),
[canonical changes](../../archive/experiments/rt-live/entry-slots-data/canonical-changes.csv).

The original WK bootstrap-source tree retired during assembly. Only the
boot/resolver scaffolding resumes from the pinned728fff134 kernel checkout;
the original native IR,38 retained machine inputs and exact earlier RT
contract headers remain the body inputs. Retained source initcall order
preserves281 ordinary/two console initializers;the changed L1 initializer's
selector is regenerated from its actual object. An initial source-image
identity mismatch was corrected by borrowing the exact77147199 source ELF;
the older archive's2c41 image was not substituted for WK221501. Clang's missing
UBSan runtime is a host setup failure;GCC supplies the sanitizer control.
All attempts remain diagnostic records. Linux7.1.8 build6,LLVM18.1.3/BPFv4 and
the BPFv3 manager are the actual execution identities. The inherited2048
subprogram ceiling remains unchanged and differs from upstream256.
[Images](../../archive/experiments/rt-live/entry-slots-data/images.csv),[archives](../../archive/experiments/rt-live/entry-slots-data/archives.csv),
[planner build inputs](../../archive/experiments/rt-live/entry-slots-data/reader-build-inputs.csv).

The reserved instructions use stock x86 text-poke synchronization and existing
journal ownership;publication then reaches stop_machine. Mixed ftrace/native
writes are not all performed while CPUs are stopped. Old generations remain
resident for suspended frames. Full drain/reclamation,effect undo,layout
migration,enabled-kprobe blacklist testing and irrecoverable rollback injection
remain open. Runqueue/task layout andstate stay in place;this is not a layout
migration experiment.

Raw:results/rt-entry-slots-20261017-01/. current-functions.json.gz is the next
canonical 352-function intake;execution-image/ retains the actual ELF/boot.
Native IR/aggregates,all353 offered triples,48 preparations,50 provider
triples,complete planner source/373 build dependencies,controls and raw boots
are retained. No whole-image eBPF batch,new KOperation,verifier/JIT change,
code cache,budget increase or timing study occurs.

After feature `824f52a3a` and its analysis/extracts reached origin/main,
removed the owned entry-slots scratch:8,011 files/1,907,203,931
logical bytes. Inventory precedes deletion;symlink sizes/blocks use lstat.
All352 canonical triples,actual final image,native IR/aggregates,raw KVM,
controls and checked archives remain. The reusable planner is
.build/rt-whole-scheduler-20261016-01/arrivals/entry-slots/entry-points-emitted. Its executable mode is retained. Exactly two RT
build roots remain;no borrowed or foreign tree was removed.
[Retirement](../../archive/experiments/rt-live/entry-slots-data/retirement.csv).
