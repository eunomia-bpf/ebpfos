# Core entry linking after the descriptor repair

**core.c85/331 linked in place (+11); scheduler200/827;242 bindings active
together.** Fair16/87, rt5/42 and deadline15/76 are preserved.
[Every source file](files.csv), [all827 originals and refusals](functions.csv).
No scheduler file is complete. The compiled checkpoint remains778/827.

Raw: `results/sch-core-descriptor-20261016-01/`. Replay all226 compiled,
unresolved core originals from WK062409's retained units through RT's committed
typed-producer descriptor repair, the existing late NULL/global-word passes,
checked native imports and normal entry preparation. This is a scoped replay,
not a new whole-image batch or an isolated compiler-delta measurement.
Thirty-one emit;20 refuse normal loading and11 bind. The new originals are
schedule, schedule_idle, preempt_schedule_irq, rt_mutex_schedule,
rt_mutex_pre_schedule, rt_mutex_post_schedule, io_schedule,
io_schedule_timeout, io_schedule_prepare, io_schedule_finish and
__trace_set_current_state. The entry path remains one direct five-byte JMP.

The initial RT230 manifest omitted SCH's already verified
sched_balance_trigger and included internal_add_timer instead. Its two initial
compiled guests reached241; they are retained under `kvm-rt-baseline/`.
Merge both prior manifests to231 distinct residents, then rerun both compiled
arms with all31 core offers. The final handoff contains242 and preserves every
prior SCH and RT function. [Manifest comparison](manifest-union.csv).

Five owned four-vCPU/2GB KVM boots ran: one separate native oracle and two
compiled/forced-failure pairs. The final pair loads/binds242, refuses20 and
restores242, with zero controller or cold-link errors. All3,806 entry-byte
observations match. [Final arms](arms.csv), [byte counts](entry-bytes.csv).
The native oracle from the first pair is reused explicitly through the final
raw directory's native link. All31 positive and27 forced complete workload
blocks match its2 blocks; the179-byte forced tail receives no complete-block
credit. [Workload](workload.csv). Individual source hits, return/state
differentials and per-call costs remain unmeasured; no timing study was run.
The unchanged image retains its historical2,048-subprogram cap.

The core preparations expose51 missing entry trace sites,38 emitted first
argument contract mismatches and3 result contract mismatches. Preserve these
actual sidecar refusals in on-demand preparation and reporting instead of
collapsing them to "no native entry emitted". Python syntax checks pass.
[Remaining causes](preparation-causes.csv). P/SC retain source/image layout,
missing per-CPU/native exports and dispatch membership work. U/V retain
writable destinations, typed NULL stores, trusted references and extents.
No verifier, kernel, budget, native-call or write-authority check is relaxed.

`current-functions.json.gz` and `artifacts/` retain all242 handoff entries;
`inputs.zip` retains all226 exact inputs and31 emitted products. Tool and
orchestration archives accompany the raw evidence. Fair, RT, deadline and
remaining files are replayed next in source-file order.
