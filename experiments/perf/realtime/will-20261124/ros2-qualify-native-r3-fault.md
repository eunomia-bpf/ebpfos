# ROS2 Native qualification r3 (job 1637): the guest page-faults inside a rule bind

Job 1637 ran the Native ROS2 load pilot against the re-produced candidate
(`final-real-components/loop/candidate`). It returned 1, and the reason is a
guest kernel oops, not a driver or pipeline error.

## What the guest reported

`.../raw/realtime/20261125-will-ros2-qualify-native-r3/pilot-native/run-serial.log.gz`,
line 3650 onward:

```
BUG: kernel NULL pointer dereference, address: 0000000000000008
#PF: supervisor write access in kernel mode
Oops: 0002 [#1] SMP
CPU: 0 PID: 2648 Comm: busybox Not tainted 7.1.8+ #1 PREEMPTLAZY
RIP: 0010:__rmqueue_pcplist+0x7eb/0x930
RSI: dead000000000122   R14: dead000000000100
Call Trace:
 get_page_from_freelist
 __alloc_frozen_pages_noprof
 get_free_pages_noprof
 copy_table
 ebpfos_ptview_bind
 ebpfos_rule_bind_view
 task_rule_resolve
 do_syscall_64
```

`dead000000000122` is `LIST_POISON2` (`poison.h`: delta + 0x122).
The frozen Native disassembly shows `mov [rdx+8], rsi` at +0x7eb, with
RDX=0 and RSI=LIST_POISON2: unlinking reaches a descriptor whose list node
was already removed. The earlier writer and ownership error remain
unidentified; this instruction does not establish a ptview double free.

The write is not the allocator's own bookkeeping: the stack puts it inside
`copy_table` ← `ebpfos_ptview_bind` ← `ebpfos_rule_bind_view` ←
`task_rule_resolve`, i.e. inside the rule bind that runs on a syscall
(`ORIG_RAX 0x111`, `getppid`). The guest dies before the workload finishes:
`RT_COMPONENT_COMPLETE` appears 0 times in 3,708 serial lines, which is why
`tools/kvm_guest` raised `run guest incomplete`.

## Where in the sequence

| event | value |
|---|---|
| last complete load | `loaded SEQ_printf trusted 1768`, `jit ... 30,291 B` |
| verified / trusted / native | 1,605 / 0 / 0 |
| reported pipeline bugs | 150 (counted down from 175 during loading) |
| `control_ns publish` | 196,607,316 |
| `control_at_ns publish` | 216,251,125,463 → 216,447,732,779 |
| `linked` | 514 |
| crash | immediately after, on the first bound-syscall of the pilot |

So publication itself completed — 514 entries linked, a 197 ms publication
window — and the fault is on the first syscall that resolves a rule through
the bound view.

## Reading

- This is a real kernel defect reproduced by the re-produced candidate, in the
  entry/view bind path (`ebpfos_ptview_bind` → `copy_table`), not in the
  component composer.
- It is not the `component-733` ABI mismatch: that one stops composition of
  the system-call-table component and produces no object; this one loads 1,605
  definitions and faults at run time.
- 150 pipeline bugs are counted by the guest's own loader statistic during
  this image's load; they are the producer-side count, reported as observed,
  and are not this failure's cause (loading completed past them).

## Both images fault in the same function (job 1639, AoT)

Job 1639 ran the same pilot on the AoT image and also returned 1, with the
same failure point:

| | Native (1637) | AoT (1639) |
|---|---|---|
| last load | `SEQ_printf 1768` | `SEQ_printf 1768` |
| verified / trusted / native | 1,605 / 0 / 0 | 1,605 / 0 / 0 |
| `control_at_ns publish` window | 197 ms | 317 ms |
| `linked` | 514 | 514 |
| fault | `__rmqueue_pcplist+0x7eb`, CR2 `0x8` | `__rmqueue_pcplist+0x9d1`, CR2 `0x8` |
| `RT_COMPONENT_COMPLETE` | 0 of 3,708 lines | 0 of 3,772 lines |

The AoT trace shows the bind running as compiled eBPF and still reaching the
allocator the same way (the `__rmqueue_pcplist` offset differs from boot to
boot — an earlier AoT run reported `+0x332` — so the stable signature is the
`copy_table`→`ptview_bind` frame pair, not the offset):

```
 copy_table+0x78/0xe0
 .__bpf_native_ebpfos_ptview_bind_1_1+0x161/0x34c
 ebpfos_rule_bind_view+0xe1/0x160
 task_rule_resolve+0xd7/0x1a0
```

So the fault is in `copy_table`'s allocator interaction, not in one image's
compilation path, and it reproduces on two independent boots. Both images
publish 514 entries and then die on the first bound syscall of the pilot.

## Where the allocator sees a poisoned node

`copy_table` (`kernel/kernel/ebpfos/ptview.c:261`) copies one page-table page
per level, keeps the copy in `binding->tables`, and dedupes by page identity:
`list_for_each_entry(table, &binding->tables, node) if (table->page == source)
return source;` — which matches only after the parent entry already points at a
copy, so each of the four levels gets one page per binding. `free_mapping`
(line 246) frees every `table->page` with `free_page` and every table with
`kfree`, but never `list_del`s the nodes; with `list_for_each_entry_safe` a
single pass over that list is correct, so the asymmetry only bites if the list
is walked a second time.

Both free paths restore `mm->pgd` before freeing, so no installed pgd entry
points at a freed copy; the sequence inside `ebpfos_ptview_bind` is
restore-old, install-next, flush, free-old. What remains is the dedupe list
itself: after `free_mapping`, the `ptview_table` nodes it walked are freed
while the list still links them, and the list head lives inside the binding
that is freed last. A second pass over that binding therefore reads freed
nodes. The poisoned store the allocator performs while splicing a page
(`dead000000000122`) is consistent with reusing a page that this list still
describes.

This is recorded as the next thing to test, not as a proven cause: no source
change was made, and the exact second pass that re-reads a freed list is not
yet identified.

## Reproductions so far

Four independent boots reach this fault with the same frame pair, the first two
against the earlier candidate and these two against the re-produced one
(jobs 1619/1620 recorded in
[`bootstrap-controls/qualification-r2-result.json`](bootstrap-controls/qualification-r2-result.json),
jobs 1637/1639 here). It is therefore a property of the publication path, not
of one candidate product or one image:

| job | image | `__rmqueue_pcplist` rip | frames under it |
|---|---|---|---|
| 1619 | Native | `+0x7eb` | `copy_table` → `ebpfos_ptview_bind` |
| 1620 | AoT | `+0x332` | `copy_table` → `__bpf_native___alloc_frozen_pages_noprof_0_1` |
| 1637 | Native | `+0x7eb` | `copy_table` → `ebpfos_ptview_bind` |
| 1639 | AoT | `+0x9d1` | `copy_table` → `__bpf_native_ebpfos_ptview_bind_1_1` |

All four link 514 entries first and report `CR2 = 0x8` with a list-poison
value in the register, and none reaches `RT_COMPONENT_COMPLETE`.

A fifth boot, the first arm of case 3's timed group (job 1640,
`raw/realtime/20261124-will-ros2-scopes/00-native-workloads`), fails at the
same `__rmqueue_pcplist+0x7eb` before any timed arm runs. So case 3's 40 timed
arms are blocked by this fault rather than by host contention: the run aborts
on arm 00 and the four `preview-*` directories are empty (0 serial lines),
which is a consequence of the abort, not separate evidence.

## Limits

- One run, one arm, one host minute-set; the fault is deterministic in this
  run (`CR2 0x8`, poisoned node), but no second run confirms repeatability yet.
- The serial log is the guest's own console; no host-side symbols were added.
- Raw files stay in place; nothing was rebuilt.

## 2026-11-27 shared bootstrap repair

Retained r3 decoding and the frozen Native disassembly agree on
`__rmqueue_pcplist+0x7eb` (the list unlink write), `copy_table+0x4c`,
`ebpfos_ptview_bind+0x1ea` and `ebpfos_rule_bind_view+0xac`.
There is one oops, two occurrences of each list-poison constant and zero
`RT_COMPONENT_COMPLETE` markers. RDX at the unlink is zero and RSI is
LIST_POISON2: the allocator is attempting to remove an already removed,
subsequently reused page. The old low-bit explanation above was incorrect.
The allocator failure is observed; the precise earlier corrupting operation
is not captured by this log. A second walk of free_mapping's list is not
established. The lazy-borrower reclamation defect and previous drain version
remain a repair candidate, rather than a demonstrated causal explanation.

The earlier combined scoped publication did not ensure the repair ran on
its own first bind. The retained corrected definitions are now produced as
one trusted repair package by component/prepare.py. run.py's
--bootstrap-package publishes that package globally, without a task/cgroup
scope, outside both the map-create holder and the scoped publisher. The
outer image-link owns it until the nested arm has finished. This is the
1704 shared entry-link path and does not require ptview binding to install
the repair. Standalone verifier/site decisions remain diagnostic only.
No image/kernel/Native build, new check, benchmark tuning or paper edit is
part of this change. Scoped outcome and causal confirmation are pending.


Producer2135 completed0: three trusted repair roots. Queued scoped set2138
uses the original1640 command/settings and40 arms, with only a fresh output
name, the global bootstrap package and the already-approved removal of the
quiet lock. Four generated launch variants passed shell syntax validation;
each has one global publisher, zero scope options on that publisher, and a
background owner which remains installed through guest export/shutdown.
Normal/site diagnostics2137/2139 are independent and do not control2138.

Retained comparison rows (not new runs; period1000us):

| job/arm | execution over period / samples | execution p99 us | completion interval p99 / max us | pgbench TPS |
|---|---:|---:|---:|---:|
|1704 global Native|20/15394|258.286|1311.389/6195.458|748.833055|
|1725 Native control|143/18849|873.789|3781.7/896456.4|265.19|
|2009 PREEMPT_RT|20/18555|189.99|1244.53/130784.665|962.42183|
|2138 scoped drain repair|not completed|not completed|not completed|not completed|

1704/1725 have different observed host contention; these individual rows
are not a paired causal estimate. The original failures and partial loads
remain recorded. The retained scoped command's implementation now installs
the correction before the first map-create or rule bind, rather than adding
repair rows to the scoped loop package itself. The underlying allocator
corruption is not yet causally resolved by an executed corrected arm.

## 2026-11-28 original scoped attempt2138

The selected2138 trial ran21:51:36--22:05:18UTC and returned1. Only the
first of the original40 arms was attempted; no arm completed. The retained
serial has3 BUG events,6 Oops headers and0 completion markers. The bind
stack now includes the globally installed BPF repair at+0x2b9 and its
copy_table subprogram at+0x7c. Thus the shared bootstrap covered the bind,
but the drain version did not remove the allocator failure. The first
oops is already in exec page allocation; the second is in copy_table.
__rmqueue_pcplist remains Native and is not a loop-package root.

The observed failure is removal of an already removed PCP-list node. The
earlier corruptor is not recorded; neither a second free_mapping walk nor
a lazy-borrower cause is established. Treating the earlier drain change
as a demonstrated root-cause repair was incorrect. No deadline, execution
percentile, completion interval or TPS exists for2138; missing values are
not zero. Raw and receipts are retained in component/results-2138.

2137/2139 diagnostics: original bind normal-22 and verbose-28/truncated;
repair bind-13; original and repair free_mapping verified; original and
repair mm_free-13. These report beside publication and did not gate2138.
2140 replay command returned0 but its nested guest returned1 and has no
normal verdict.2141 never started because2138 failed; its callback workload
was not attempted. The frozen comparison rows above remain unchanged.

Next repair candidate retains old mapping pages, view and decision leases
for the guest lifetime instead of freeing that graph immediately. This
removes that reclamation path as a controlled implementation change; it
is not evidence that the unrecorded PCP corruptor has been identified.

The next component changes free_mapping to retain its entire graph, including
its view and release lease; bind/unbind and mm teardown still restore the
original slots and drain borrowers. The intentional allocation retention
ends with the VM. The named change is removal of immediate mapping-graph
reclamation in the failed drain-only version. A result that still faults
will refute reclamation as a sufficient repair. No allocator, timing, image
or admission policy is changed. Only this changed component can justify a
new scoped attempt;2138 remains a failed observation.

Producer2145 completed0 and emitted the three retention roots in one trusted
component at raw/ptview-retain-20261128/package. The next original scoped set
uses that component before the first bind; period, workload, placement and
forty-arm commands are unchanged. The retention change removes immediate
mapping-graph reclamation, the named defect under investigation after2138.
No root-cause or successful-publication claim follows from production.
Normal/site diagnostics use the new component and remain beside publication.

Retention diagnostics2147/2148 completed0. Original bind's normal control is
-22; its verbose terminal is-28/truncated. Retention bind is-13 in both.
Both free_mapping versions verify; both mm_free versions are-13. Site rows
are bind original/repair rejected (pending326/315), free_mapping both accepted,
and mm_free both rejected (pending13 each). Full logs, reports and production
receipt are retained in component/results-2145. They do not gate trusted2146.
2146 selected trial1795835712650518550 starts03:15:13UTC with unchanged forty
arms and the retention component. Actual publication and timed results pending.

## 2026-11-28 mapping-retention attempt2146

Job2146 returned1 after03:15:13--03:19:50UTC. Its first arm has3821 serial
lines,2 BUG markers,4 Oops headers and0 completion markers. No timed arm
completed, so all deadline, execution p99, interval p99/max and TPS fields
are unavailable. This is not a zero result. Full raw and receipts are in
component/results-2146, with a machine-readable result.json.

The fault includes __rmqueue_pcplist+0x7eb, the globally installed retention
bind+0x2b6 and its copy_table+0x7c. Retaining the complete mapping graph did
not remove the failure. This refutes immediate graph reclamation as a
sufficient explanation/repair; the retained r3 and2146 logs still do not
identify the earlier PCP-list corruptor. No further timed repeat is justified
without another concrete implementation defect. The1026 loop-package roots
include no allocator/PCP root, and __rmqueue_pcplist stays Native here.

| job/arm | execution over1000us | execution p99us | interval p99/maxus | TPS |
|---|---:|---:|---:|---:|
|1704 global Native|20/15394|258.286|1311.389/6195.458|748.833055|
|1725 Native control|143/18849|873.789|3781.7/896456.4|265.19|
|2009 PREEMPT_RT|20/18555|189.99|1244.53/130784.665|962.42183|
|2146 scoped retention|unavailable|unavailable|unavailable|unavailable|

2149 was never started because its2146 dependency failed. The independent
release regression is now2151, using the exact unstarted command without a
success dependency on the failed scoped arm. It retains the2136 trusted
release component and post-loader callback witness. This does not replay a
completed callback cohort or establish that case3 is repaired.

## Page-lifecycle diagnostic preparation

Coordinator03:27UTC requests an untimed recording component to find the
unrecorded writer, with no image change. ptview-record.c preserves the frozen
function bodies and adds records at table/text/root allocation, installation,
restoration and return. Eight roots form one trusted component. Each record
contains PFN, struct-page address, function/event, sampled CPU and owner.
Sequence numbers come from the existing printk ring, read as /dev/kmsg; no
new counter, allocation, ring implementation or lifetime behavior is added.
The diagnostic shell streams that ring to the existing serial capture as
well as /output so an oops cannot hide records behind an incomplete export.
It runs only the original failing first scoped arm and is explicitly untimed.
This restores original reclamation for the diagnostic, rather than recording
the retention candidate which suppresses the suspected returns. A named
page/path requires correspondence with the PCP error registers; preparation
alone is not evidence of the writer. Normal/site results remain diagnostic.

Producer2153/trial1795836966126901250 completed0 and produced8 trusted roots.
The actual diagnostic shell prepared successfully; its one /dev/kmsg stream
starts before the outer bootstrap publisher.2155/trial1795837059906916742 is
the sole untimed lifecycle replay, using the original first Native workloads
arm, unchanged scoped loop package and the recording component before bind.
No lifecycle observation or writer identity follows from this preparation.
recording-results retains producer/request receipts and the exact shell.
component/diagnostic.py lifecycle_report retains PFN/descriptor events and
allocator registers in lifecycle.json while printing counts only. Descriptor
address matches at offsets0/8/16 are candidates, not automatic causal verdicts;
the instruction and the page's owner history still need to establish a return
while live. Release regression2151 continues independently; neither repair
has been claimed complete, and the agent loop remains paused.

## Lifecycle diagnostic2155 result

The untimed first-arm diagnostic returned1 (03:37:40--03:46:38UTC), with
1375 unique ring records, one BUG event, two Oops headers and no completion
marker. The two allocator-frame observations are console/ring copies, not
two independent crashes. Each has148 address correspondences:74 map_page.pgd
records for RAX at descriptor offset0 and74 for RCX at offset8; they all
refer to one descriptor and one recorded owner. No ring sequence was parsed
for the allocator frame, so correspondence alone cannot establish ordering.

The retained load IR of the bind calls Native copy_table/free_mapping, and
the fault stack has Native copy_table+0x4c. No copy_table.alloc or free_mapping
record occurs. The diagnostic therefore did not cover those helper bodies:
installing a separate shared entry does not rewrite direct Native helper
calls inside the caller. Earlier retention tests cannot establish that their
no-op free_mapping ran for these calls. The prior claim that retention was
falsified as a sufficient mechanism was too strong; coverage is unresolved.

The corrupted descriptor corresponds to a previously installed PGD-level
copy. Its exact freeing/writing operation is still absent. Next repair the
component's helper closure/recording coverage, retaining the original lifetime
behavior for diagnosis, then identify the writer before another timed arm.
All raw, selected request/receipt and lifecycle addresses remain under
component/recording-results. This diagnostic supplies no timing result.

The recording coverage correction marks its three private helpers always_inline
and selects only public roots (bind, mm_free, prepare, compose, put). The
existing producer --roots selection keeps helper definitions inside those
callers instead of allowing imports of their old Native bodies. No new
recording point, lifetime change, check or timing change is introduced.
After production, retained load IR identifies whether copy_table and
free_mapping are still external before the one untimed diagnostic continues.

Producer2161/trial1795838325223974849 completed0,with five public roots.
The retained bind/mm_free load IR has no external copy_table/free_mapping/
map_page calls; their allocation/free records are present inside the roots.
The exact first-arm shell prepared successfully,then2163/trial
1795838432422314248 started04:00:33UTC with the inline-recording package,
original first-arm commands and original lifetime behavior. It is untimed.
Its results are pending; no forty-arm timed set was repeated.

## Inline lifecycle diagnostic2163 result

2163 returned1 at04:04:51UTC. It records1957 distinct ring events:42 copy
allocations,28 table returns,4 root returns,and no completion marker. Two
BUG events/four Oops headers include duplicated console/ring observations.
The copy/free records are now in the actual bind/mm_free component bodies.
The47 distinct root/table pages contain no observed free-before-allocation
or consecutive double free. The allocator descriptor matches only the root
allocation at sequence2210;no return of that page is recorded. The previous
seven table returns and one root return are different pages. An equal owner
address across these generations can be slab reuse,not one binding identity.
All intact unsequenced console records agree with the ring parser.

Frozen disassembly correction: +0x7eb stores RSI at [RDX+8],not RDX at
[RSI+8];RDX=0 and RSI=LIST_POISON2. Thus PCP reaches an already removed
page descriptor with next0/poisoned prev. The failed Native allocation
reaches the root descriptor which the previous allocation already returned.
The earlier corrupting operation remains unidentified. This is not evidence
of a ptview double free or a completed retention repair.

Fresh result review: incomplete run,inconclusive writer hypothesis,dependency
evidence only. The next discriminating recording compares the relevant PCP
queue heads and root node immediately after root allocation and before each
table-page allocation. It distinguishes a stale head already returned by
Native allocation from one changed by intervening preparation/kmalloc. No
new check,refusal,lifetime change,allocator replacement or timed run follows.
Full2163 raw and receipt are in component/recording-results/inline-run.

The next component adds two read-only PCP snapshots to the same recording
definitions: root.afteralloc and table.beforepage. Each records root-node
next/prev and every online CPU's order0 PCP-list head/first for the root's
zone. READ_ONCE snapshots are not an atomic cross-CPU census; differences
locate an interval,not an instruction writer. No locks,allocation,check or
allocator-policy change is added. All previous lifetime behavior remains.

Producer2164/trial1795839059959001248 completed0 and emitted the five public
roots with PCP/root snapshots. The one untimed diagnostic2165/trial
1795839295832295260 started04:14:56UTC using that package and the original
first-arm workload. It records the currently unresolved stale-PCP interval;
no timing result or corrected-publication claim is made. Production metadata,
logs and selected request are retained in component/recording-results/pcp-run.
Release2151 has independently completed11/11 segments and10/10 transitions,
with0 publication/restoration/detach errors. Its retained result review leaves
callback execution and whole-graph retention open; it does not close either
repair or resume the paused agent loop.

## PCP snapshot diagnostic2165 result

2165 returned1 at04:19:25UTC. It retains1000 ring events,287 PCP snapshots,
24 root-node snapshots,and0 completion markers. All three recorded roots
have next0/poisoned prev immediately after allocation and before table
allocation;none is a sampled PCP head. The five allocator frames include
console/ring duplicates and subsequent faults,not five independent replays.
None matches a recorded page descriptor. PCP-head register correspondence
identifies CPU2/3 order0 lists,but not their earlier writer. The sampled
snapshots do not name a ptview return as the cause. Full raw and the complete
correspondence remain in component/recording-results/pcp-run. All timing
metrics remain unavailable;the original40-arm timed set was not repeated.

The retained2145/2146 component did not establish its no-op reclamation on
Native direct helper calls. The same coverage defect observed in2155 applies
to that untested retention path. The corrected retention definition now
forces its no-op free_mapping into bind/mm_free and selects only those two
publication roots. This is a correction of the component's actual lifetime
behavior,not a new allocator hypothesis. Its load IR must be retained beside
the run; the earlier PCP writer remains unidentified. No extra call-path
check,image build,period change or timing-policy change is introduced.

Producer2168 completed0 and emitted the two trusted view roots. Both retained
load IR bodies contain0 free_mapping references and0 free_page calls: unlike
2146,this component actually removes the Native free-helper path from the
changed roots. The scoped arm now uses this corrected coverage before bind,
with the original1640 forty-arm commands,1000us period and unchanged inputs.
Normal/site diagnostics use the same component beside the scoped run and
are not publication dependencies. This still does not identify the original
PCP writer or establish successful scoped execution before a real result.

Scoped2170/trial1795840064421140102 started04:27:45UTC with2168's trusted
retention roots before the unchanged original40-arm set. Independent normal
replay2172 and site review2173 are queued;neither gates publication. The
actual selected request is retained beside2168's coverage and load IR.
No scoped deadline/p99/interval/TPS or writer conclusion is available yet.

## In-root retention scoped attempt2170

2170 returned1 at04:34:11UTC:0/40 arms complete,3844 serial lines,1 BUG,
2 Oops headers and0 completion markers. The Native allocator faults at
__rmqueue_pcplist+0x7eb through the BPF copy_table+0x7c and repaired
bind+0x2b6. The in-root retention change is insufficient in this run; the
prior writer remains unidentified. No repeated timing arm was submitted.
Full raw,receipt and result.json are retained in component/results-2170.

| job/arm | execution over1000us | execution p99us | interval p99/maxus | TPS |
|---|---:|---:|---:|---:|
|1704 global Native|20/15394|258.286|1311.389/6195.458|748.833055|
|1725 Native control|143/18849|873.789|3781.7/896456.4|265.19|
|2009 PREEMPT_RT|20/18555|189.99|1244.53/130784.665|962.42183|
|2170 scoped in-root retention|unavailable|unavailable|unavailable|unavailable|

Normal/site2172/2173 returned0 as diagnostic jobs. Bind original normal
control-22 has verbose-28/truncated;repair-13. Both mm_free versions are-13.
Site pending counts are326/315 for bind and13/13 for mm_free;all four rows
are rejected. These remain beside trusted publication,never its gate.

## Untimed write-observation continuation

After2170,the existing root/PCP snapshots still do not identify a writer.
The diagnostic runner now reuses QEMU RSP reads from JitObservation and arms
three upstream write-watchpoints: the latest recorded root's list next/prev
and its sampled CPU's order0 PCP head. Every observed write retains the
stopped CPU/registers,instruction bytes and watched memory in page-writes.jsonl;
there is no guest policy,refusal or allocator replacement. Root notifications
can arrive after a write and CPUs can migrate: an unobserved interval remains
unobserved. Debugger pauses make this run explicitly untimed. It reuses2164's
original-lifetime recording package and only the original first scoped arm.
No forty-arm timing set is repeated. Exact Native instruction correspondence
and ownership still have to establish the writer;watch preparation is not a
root-cause claim. The only shared runner change passes an optional serial
observer to its existing QEMU launch path.

## Rebind-alias hypothesis review, 2026-11-28

The maintainer proposed that copy_table could retain old private child-table
frames in the next binding, followed by free_mapping returning those frames
while next still references them. This remains a hypothesis, not the named
cause of the allocator failure. The frozen bind already replaces every old
changed PGD slot with old->original before saving next->original and walking
map_page. A normal rebind therefore does not simply start from old->root.
copy_table reuses only pages listed in the new binding's own tables list.
The retained records do not include complete child-entry snapshots, so they
cannot establish or exclude every cross-binding alias at the return point.

Re-reading the retained2163 lifecycle JSON gives1957 events,32 root/table
returns,and0 consecutive repeated returns of one recorded page without an
intervening allocation. Each duplicated allocator frame matches one recorded
page,with0 recorded returns of that page. These counts do not identify a
previous writer or prove an unrecorded alias impossible. They do not justify
publishing a speculative alias correction or repeating the timed set.

The already-running2176/trial1795840893780504483 uses the committed untimed
write observer from9fc4c001cb and the original-lifetime2164 recording package.
It observes the root descriptor and sampled PCP head before the original
first scoped arm;it is not another forty-arm timing cohort. Its selected
queue request was checked live. Release-closure2171 remains running with the
retained2470 package,11 original segments,10 transitions,and the corrected
address-taken callback definitions. Both actual outcomes remain pending.

## Write-observer2176 result and initial-stop correction

2176 returned1 after the guest stopped making progress. Its4311 serial lines
contain0 BUG/Oops and0 completion markers. The lifecycle reader retains76
ring events,1 root,9 PCP snapshots and1 node snapshot. The observer retains
0 watchpoint arms and0 writes,then debugger-disconnected/broken-pipe errors
when QEMU exits. It supplies no earlier-writer evidence or timing result.
All raw and the selected receipt are in recording-results/write-run-2176.

The first-connection path requested '?' and then sent a second interrupt and
waited for another stop packet before arming anything. The existing shared
JitObservation.begin uses the initial '?' stop directly. The page observer
now follows that same handshake and records its initial stop. This removes
the duplicate stop wait which can leave an already-stopped guest halted;
it changes no guest component,lifetime,benchmark setting or admission rule.
The continuation is untimed and is not a repeated forty-arm cohort.

## Write-observer2178 result and cross-CPU coverage correction

2178 returned1 at05:10:39UTC. The initial-stop correction works:9 watchpoint
arms receive OK and3304 writes are retained. The guest still faults at
__rmqueue_pcplist+0x7eb;5021 serial lines have1 BUG,2 Oops headers and0
completion markers. The lifecycle report has702 ring records,214 PCP
snapshots,19 node snapshots and0 descriptor matches for its two allocator
frames. Full raw and receipt are in recording-results/write-run-2178.

The first fault's R13 equals the recorded CPU0 order0 PCP head,which was
never armed. The last root notification came from CPU1,while the earlier
notifications came from CPUs2/3. Watching only the root allocation CPU's PCP
head therefore leaves the actual faulting queue unobserved after migration.
The writes to watched root descriptors and sampled heads do not establish
the earlier corruptor of CPU0's queue. They are retained without causal claims.

The same observer now arms the four existing guest CPUs' order0 PCP heads
from the already-recorded snapshots,instead of two root-descriptor words
and one sampled head. No recording component,guest behavior,CPU placement,
allocator,admission or timed command changes. This corrects diagnostic
coverage;the continuation remains untimed. Initial missed intervals remain
unobserved. No forty-arm timing set is repeated and no writer is yet named.

The untimed four-CPU continuation is2181/trial1795842910028964721,started
05:15:10UTC. Its live selected request confirms VERIFY/kvm,8GiB memory
reference,the original recording component and first-arm commands. The
selected request is retained in component/recording-results/2181-request.json.gz.
It is running without a terminal receipt;no writer,publication repair or
new deadline/p99/interval/TPS result is established. The completed release
regression2171 is retained separately;the agent loop stays paused for case3.

## Four-CPU observer2181 result and zone coverage

2181 returned1 at05:19:58UTC. Full raw and receipt are retained in
component/recording-results/write-run-2181. It has1025 lifecycle records,
312 PCP snapshots,26 node snapshots,four roots,3 BUG markers,8 Oops headers
and0 completion markers. Four watchpoints armed OK and62 writes were
retained:29 at free_frozen_page_commit+0x64 and33 at
__rmqueue_pcplist+0x7f2. These observe only the initial zone's CPU heads.
The first two roots use those heads;the last two use another zone,whose
heads were not armed. The observer retains only root0's writes over4.178s;
its later notifications were not consumed before the debugger disconnected.

The final root appears at its CPU2 order0 PCP head in both after-allocation
and before-table-allocation snapshots. It matches RAX as the page descriptor
and RCX at descriptor+8 in six duplicated allocator frames. No prior
allocation or return of that page appears in the retained lifecycle events.
These facts locate the stale PCP membership but do not establish its earlier
writer. Root descriptor next=0 and prev=LIST_POISON2 also occur in all the
earlier successful roots,so those descriptor values alone are not the cause.
The allocator unlinks at+0x7eb;the observed+0x7f2 is the later poison store.
No corrected-component or timed arm result follows;all new performance
metrics remain unavailable. No forty-arm cohort is repeated.

## Observe the existing allocator mutation instructions

The observer now uses two existing upstream QEMU execution breakpoints,at
Native __rmqueue_pcplist+0x7eb and free_frozen_page_commit+0x55,immediately
before the first list mutation in each path. These capture all CPUs/zones
without following one root zone. Each stop retains the complete registers,
node/head bytes and stack bytes,then steps over the original instruction
and rearms. It starts after the first root notification and keeps the
earlier interval explicitly unobserved. Root notifications update context
without requesting another asynchronous stop,removing the prior observer's
unconsumed-notification stop wait. This is an untimed diagnostic on the
same original-lifetime component and first-arm commands,not a timed repeat
or a guest allocator/lifetime correction. No writer is yet identified.

PCP mutation observation2182/trial1795843588200662783 was submitted after
2307ddf6af,with the same recording component and first-arm commands. The
selected live request confirms VERIFY/kvm,8GiB memory reference,and output
20261128-verify-ptview-pcp-mutations. Its selected request is retained beside
2181. Actual mutation history and a causal correction remain pending.

## Mutation observer2182: maintainer stop and retained evidence

The maintainer stopped2182 at07:40:26UTC after2h13m57.953s because console
activity kept resetting the inactivity timeout. Queue receipt isKilled/1.
Its recorded QEMU command identifies /var/tmp/realtime-625cc_i1/run-guest,
whose retained serial.log was recovered byte-for-byte into the run archive.
The live process identities from its journal now have0 running descendants.
Archive job2215 completed0;full647923023-byte mutation JSONL,console,register
layout,input records,first-stall excerpt,analysis and receipts are retained
in component/recording-results/mutation-run-2182. Original files remain.

The console has139 RCU-stall markers,244 decay_pcp_high frames,0 BUG/Oops
markers and0 completion markers. The first RCU-stall stack is in
io_serial_out/serial8250_handle_irq;later stacks repeat
queued_spin_lock_slowpath+0x68,decay_pcp_high+0x62,refresh_cpu_vm_stats+0xbd
and vmstat_update+0xb. This is not a reproduced __rmqueue_pcplist fault.
Lifecycle parsing gives996 records,288 PCP snapshots,24 node snapshots,
three roots,and0 allocator frames/root-at-head observations.

Both mutation breakpoints armed OK. They retain136192 unlink and74709 free
stops,210900 step records and13106 other stops. Registers agree with node
memory and with the saved RIP throughout. One unlink,index472,has a prev
pointer different from its head after the same page was unlinked at406.
That page has0 matches in the ptview lifecycle log. PCP-only capture omits
buddy/bulk transitions;14900 repeated-free and15054 repeated-unlink
observations therefore do not establish double frees or duplicate allocations.
Other stops also leave single-step coverage incomplete. The isolated list
mismatch does not identify the original writer. No timed cohort or new
performance row was completed.

The next untimed diagnostic uses existing kernel kmem allocation/free/bulk/
PCP-drain tracepoints through runtime.measure.native_trace,with existing
stacktrace triggers and serial retention after bootstrap. It does not pause
the allocator instruction stream. Per the maintainer's07:40 request,the
diagnostic process has a600s wall-clock alarm with the existing guest cleanup
path;console activity does not reset it. This bound applies to diagnostics,
not to any timed benchmark command. No image,Native,guest component,check,
admission rule or measurement setting is changed.

## Bounded upstream allocator trace2216

32956cd0d7 retains2182;bf99356d19 adds the diagnostic wall alarm/native
trace setup. Prepare-only caught an absent SETUP prefix in the nested
bootstrap child;7052f5300f prefixes that child's actual body instead.
The regenerated real scripts pass sh-n and contain5 enabled events,3
stacktrace triggers,1 serial reader and1 unchanged workload-end marker.
Preparation sources and counts are retained in recording-results/native-trace-prepare.
No guest was launched with the absent-prefix preparation.

2216/trial1795852349097474482 selects VERIFY/kvm,8GiB memory reference,
the existing ptview-record-pcp component and original first-arm command.
It has no debugger/watch option and an explicit600s wall-clock alarm.
The selected request is retained beside preparation. Actual event delivery,
loss,publication outcome and earlier-writer evidence remain pending.
The original40-arm timed set is not repeated;new performance metrics remain
unavailable. Release2171 remains the completed bounded regression and the
agent loop remains paused for the case3 repair.

## Upstream trace2216: wall alarm and UART loss

2216 returned1 at08:02:31UTC. Its wall alarm fired at600.000180196s;
console output did not extend it. Full raw,wall receipt,scripts,inputs and
queue receipts are retained in recording-results/native-trace-run-2216.
The492382-line console contains58967 memory-event mentions,of which58920
parse as complete upstream event records. Its102 lost-event markers report
3679032 lost events. There are10 RCU-stall markers,0 BUG/Oops/completion
markers and0 ptview lifecycle records/allocator frames. Component loading
had not reached the first lifecycle record. No publication repair or
performance result follows. The underlying writer remains unidentified.

Tracing began before the original scoped candidate's loading and sent full
allocation stacks through UART. This observation window and transport did
not deliver usable page histories. The next diagnostic starts the same
upstream events immediately before the original shared-workload cgroup move,
after scoped candidate loading. Earlier preparation remains unobserved by
these tracepoints;the lifecycle ring still records it. The frozen image
already has CONFIG_VIRTIO_CONSOLE=y. QEMU's installed device help confirms
virtserialport/chardev/name/nr and virtio-serial-pci. A separate virtserialport
will carry raw trace bytes to a retained host file;UART keeps the lifecycle
ring. The trace reader's own PID is excluded through the existing upstream
set_event_notrace_pid file. The600s diagnostic wall alarm remains. No guest
component,Native/image,benchmark command or measurement setting is changed.

## Targeted virtserialport trace2229

4fd977b305 retains the real prepared shells and diagnostic port setup.
Five event enables,three upstream stacktrace triggers,one reader exclusion,
one original cgroup move and one original workload-end marker are present;
all generated shell scripts pass sh-n. Event setup now precedes that cgroup
move inside shared-workload.sh,after the scoped candidate has loaded.
No earlier-event coverage is inferred. The lifecycle ring keeps UART;raw
trace bytes go directly to the host allocator.trace through /dev/vport0p1.
A completed arm also appends the upstream loss counters after its reader
drains;missing counters in an incomplete run remain missing.

2229/trial1795853250531029265 started08:07:31UTC. Live selected request
confirms VERIFY/kvm,8GiB reference,the existing recording component,
original first-arm commands and --wall-seconds600 with no debugger.
The actual recorded QEMU command contains both port/chardev arguments;
the host file exists but was0 bytes at initial inspection. This establishes
launch only,not event delivery or the allocator's writer. The selected
request is retained beside preparation. Case3 repair and all new deadline/
p99/interval/TPS metrics remain pending;the agent loop stays paused.

## Virtserialport2229: trace setup follows the actual join

2229 returned1 at08:15:58UTC. Its6410-line console has1 BUG,2 Oops headers
and0 completion markers. The first fault remains __rmqueue_pcplist+0x7eb,
through the recording BPF ebpfos_ptview_bind+0x6e8 and
ebpfos_rule_bind_view+0xac. Lifecycle parsing retains1641 records,493 PCP
snapshots,42 node snapshots,six roots,two allocator frames and0 recorded
page matches/root-at-head observations. All raw,including the empty host
trace and queue receipts,is retained in recording-results/virtio-run-2229.

PTVIEW_TRACE_START appears0 times and allocator.trace is0 bytes. The script
never enabled events before the failure. runtime/link/image_link.c:1043
shows the child joins cgroup.procs before execvp;the later identical shell
move was not the first join. This is an observation-window defect,not a
measured virtserialport delivery failure or a new allocator cause.

The next observation starts after bootstrap and before that actual child
join,keeping the same host port. kernel/include/linux/trace_events.h:750
also states that unfiltered triggers run before soft-disable/PID handling.
The reader PID is therefore excluded from the three stacktrace triggers
themselves through their existing common_pid filter,as well as from event
output. A transport marker and setup return codes are recorded,not used to
refuse publication. The600s wall alarm remains;no guest allocator,component,
benchmark command or image is changed. The original writer is still unknown.

## Early filtered virtio trace2230

156c643130 retains the corrected real preparation. The trace begins in
after-bootstrap.sh before its nested publisher and pre-exec cgroup join.
The parent shell drains its own reader before preserving the original
exit status. Shared-workload.sh keeps its original commands. Port-open and
three filtered-trigger return codes are reported without gating publication.
The generated scripts pass sh-n and contain5 enabled events,3 filtered
trigger targets,one trace start before the publisher,and one original
shared-workload cgroup move. Upstream trace_events.h documents that
unconditional triggers run before the PID-filter decision;the new triggers
explicitly exclude the reader PID instead of relying on event output alone.

2230/trial1795854166831576941 started08:22:47UTC with VERIFY/kvm,8GiB
reference,the same recording component/first-arm commands,and600s wall alarm.
The live selected request is retained in recording-results/virtio-early-prepare.
Actual transport return codes,event delivery/loss and original-writer
evidence remain pending. No corrected publication component or new timed
result is claimed;1704/1725/2009 and completed release2171 remain unchanged.


## Early filtered trace2230: retained page histories and observation loss

2230 returned1 at08:32:21UTC,after573.602s. Its4972-line console records
1 BUG/2 Oops headers,395 lifecycle events,113 PCP snapshots,10 node
snapshots and0 completion markers. The first fault is now
__get_pfnblock_flags_mask+0x44 via free_pcppages_bulk/free_frozen_page_commit
and free_buf/reclaim_consumed_buffers in the virtserialport writer;the
original copy_table allocator fault is not reproduced in this trace.

The11837567688-byte trace is retained as177 numbered gzip byte ranges.
Concatenating their decompressed contents in numeric filename order restores
all source bytes;the original remains in the shared store. Analysis2233
on e1cf4b8540 returned0;boundary correction gives31602822 events:4040414 alloc,10562962 free,
8024109 free_batched,6943112 pcpu_drain and2032225 alloc_zone_locked.
There are18617 selected records for86 lifecycle/register-derived pages,
34596 loss markers reporting35262278 lost events,and0 stack-name mismatches.

The first analysis2232 wrongly associated post-trigger stacks with the next
event. Kernel trace_events_trigger.c:1638 sets EVENT_CMD_FL_POST_TRIGGER.
e1cf4b8540 corrects the association to the preceding event on the same CPU
and checks its __do_trace function. The real1MB prefix has2708 events,
2220 with a matching stack,and0 mismatches.2233 reparses the same bytes;
no guest or timing arm was repeated for the parser repair.2232's stack
interpretations are superseded and supply no writer claim.

Two recorded binding roots have ordinary recorded allocation/return/reuse
sequences. Neither register-derived fault target has a ptview lifecycle
match. The last observed target0 return is tlb_remove_table_rcu,with0 later
loss markers;target1's last allocation is pgd_alloc,with130 later loss
markers. Register correspondence is not a page-owner proof. No double-free,
earlier corruptor or corrected-publication success is established.

Full per-event stacks produced more reported lost events than captured
records. The next diagnostic keeps the same five upstream page events and
virtserialport,removing only global stacktrace triggers to obtain a usable
allocation history. Original first-arm commands,component behavior,600s wall
alarm and all measurement settings remain. This is an observation-overflow
repair,not an allocator change or timing rerun. The whole scoped set waits
for an evidence-grounded corrected component.1704/1725/2009 remain the rows
already reported above;new deadline/execution/interval/TPS values are absent.
Release2171's bounded published-graph/callback result remains complete;
the agent loop remains paused for case3.

Two exact newline-aligned byte boundaries skipped one alloc and one free
record. The parser now preserves a complete first line at those boundaries;
reading the two retained4096-byte windows restores both event counts,with0
additional selected-page records. No trace source bytes or guest changed.


## Event-only allocation observation2234

47161d0483 removes the three global stacktrace triggers from this untimed
observation. The five upstream events,reader PID exclusion,existing lifecycle
component,virtserialport and original first-arm commands stay the same.
Actual generated shell preparation passes sh-n and contains5 page-event
enables,0 stacktrace triggers and1 trace-start marker. The earlier count of
6 /enable substrings includes the global disable command,not a sixth event.

2234/trial1795856533142751630 was selected live as VERIFY/kvm,8GiB reference,
with27GiB available before submission. It uses the original recording
package and600s wall alarm,without debugger stops. Request,configuration and
prepared shells are retained in recording-results/events-only-prepare.
Delivery,loss and original-writer evidence await its own terminal artifacts;
no new timed arm,corrected component or performance result is claimed.


## Event-only2234: bounded observation without an allocator fault

2234 returned1 at09:12:15UTC after its600s alarm (600.000234157s measured).
The5636-line console has0 BUG/Oops/completion markers and1013 lifecycle
records:4 roots,23 copy allocations,7 table returns and1 root return.
There are324 PCP snapshots/28 nodes,0 root-at-head snapshots and0 allocator
frames. This observation does not reproduce the original fault or finish
its first arm. Its recording component keeps the frozen lifetime behavior.

2236 analyses the retained6951862090 bytes and returns0. The full raw trace
is retained in104 numbered gzip byte parts,with metadata/serial/queue
receipts beside it and the original still in the shared store. There are
54445500 events:10102839 alloc,16201496 free,9708644 free_batched,
6173325 alloc_zone_locked and12259196 pcpu_drain;21995 selected records
cover102 pages.61 loss markers report110516 lost events. Printk and ftrace
timestamps do not yet establish loss-free coverage of a root lifetime. Missing final
per-CPU counters remain missing because the arm did not complete.

The printk timestamps and ftrace mono clock have not been aligned at an
identical event. Raw timestamp comparison therefore does not establish
that a root was returned while its binding was live. No earlier writer or
corrected-publication result is inferred from this no-fault observation.
The next observation avoids pre-publication allocation recording:the
existing bpf_kernel_rule_link_create return probe activates the five events
when the original publication succeeds,before image-link forks and its
child joins the cgroup. An _printk entry probe records the existing PTVIEW
format/PFN/owner fields on the same ftrace clock. These probes only select
and report diagnostic events;they do not decide publication. Earlier
allocation events remain unobserved by this window. The original component,
first-arm commands,600s alarm,images and measurement settings stay fixed.

Case3 remains open with no new deadline/execution/interval/TPS value;
1704/1725/2009 and bounded release2171 remain unchanged. Agent loop paused.


## Publication-triggered observation2237

b4ac1708a3 uses the existing return event on bpf_kernel_rule_link_create
with retval:s32 and five enable_event triggers,activating page records on
successful return. The original image-link creates its link before fork and
before the child's cgroup.procs write. The five pages events are not hard
enabled during component loading. The recording component and original
first-arm commands are unchanged;the diagnostic remains untimed/600s.

Preparation passes sh-n for every actual script. The shell contains1 return
probe,1 _printk entry probe,5 enable_event triggers,0 stacktrace triggers and
1 trace-start marker. It uses set +e,so probe setup errors are recorded
beside the arm and do not refuse its publication. No verifier/site result
is connected to this observation setup.

2237/trial1795857616916595238 was selected live as VERIFY/kvm at09:20:17UTC,
8GiB reference,27GiB available before submission. Request,configuration and
prepared shells are retained in recording-results/after-publish-prepare.
Actual serial setup reports publication probe0 and all five enable triggers0.
The _printk entry probe/filter/enable each report1;the same-clock lifecycle
bridge is therefore not established. Its precise registration error is not
yet retained in tracefs error_log;no unsupported cause is assigned. The arm
continues. At initial inspection the host trace contains108 bytes of startup
markers and0 publication/lifecycle/page events. This is a prefix observation,
not a terminal fault,coverage or success result. Local/workstream queue-wait2237.
Case3's original writer,corrected component and scoped timing remain pending.


## Publication-triggered2237 terminal observation

2237/trial1795857616916595238 ended09:27:10UTC with return1. Its4541
serial lines contain1 BUG,2 Oops headers and0 completion markers. The fault
is __get_pfnblock_flags_mask+0x44 through free_pcppages_bulk+0xe2,
free_frozen_page_commit+0x1e3 and free_to_partial_list+0xf4 on an openat
path. It does not reproduce the original copy_table allocation stack.
The lifecycle ring records241 events,one root,seven table allocations,
96 PCP snapshots and8 node snapshots;no recorded root-at-head snapshot.
The selected job has0 running recorded descendants after completion.

The full20643286-byte allocator trace is retained with serial,metadata and
queue receipts in recording-results/after-publish-run-2237. Existing parser
analysis gives152579 page events,66 selected records for84 target pages,
0 loss markers and0 stack-name mismatches. The publication-return probe
has1 event. Page events cover370.727779--373.027336 on the trace clock;
the return event is at370.696967. There are0 lifecycle probe events.
The recorded root has17 page events (8 allocations,7 frees,one zone
allocation andone PCP drain);its last captured page event is an allocation.
Those earlier frees cannot be assigned to its live binding without the
missing lifecycle clock bridge. The fault-register-derived target has14
page events and0 lifecycle correspondence. Neither history identifies an
earlier corrupting writer. No root return while live,ptview double-free or
successful repair is inferred.

The _printk entry registration/filter/enable failures remain unexplained by
an actual tracefs error diagnostic. The next observation retains that error
before attempting the x86 Native entry-register form of the same probe.
This repairs observation coverage only;publication remains independent.
There is no changed component,forty-arm replay or new deadline/execution/
interval/TPS result.1704/1725/2009 and bounded release2171 stay unchanged.
The agent loop remains paused for the unresolved case3 publication blocker.


## Lifecycle probe diagnostic retention

The untimed shell now sends tracefs error_log to the existing retained host
port immediately after the original $argN registration. On failure it tries
the same _printk entry probe using the frozen x86 SysV argument registers:
DI/SI/DX/CX/R8 for format/PFN/descriptor/CPU/owner. The frozen _printk
entry disassembly confirms this register assignment before its stack frame
saves the variadic arguments. Both registration diagnostics are retained even
if the guest later faults before export. The original error is not guessed
from configuration or the fallback's result. Setup outcomes remain reports;
no component or publication decision changes. This is an untimed observation
coverage repair,not a repeat of the original forty-arm timed set.


2240/trial1795859075724643049 selects the committed diagnostic as VERIFY/kvm,
8GiB reference,with24GiB available before submission. Actual preparation
passes sh-n for4 shells and contains1 register fallback,2 error captures,
5 publication-enable triggers and0 stacktrace triggers. The request and
prepared shells are retained in recording-results/register-bridge-prepare.
The original recording component and first-arm commands remain unchanged.
Actual probe errors,clock bridge and writer evidence await this job's own
records;no new timed result or corrected-publication success is claimed.


## Register-bridge2240 terminal result and named probe defect

2240/trial1795859075724643049 ended09:51:20UTC,return1,with0 recorded
running descendants. Its4913 serial lines contain2 BUG events,4 Oops
headers and0 completion markers. The original Native allocator failure
recurs at __rmqueue_pcplist+0x7eb through the recording BPF bind+0x6e8,
ebpfos_rule_bind_view+0xac and task_rule_resolve+0x94. A later fault is
__get_pfnblock_flags_mask+0x44 through tracing_release_pipe+0x82.
The lifecycle parser retains486 unique ring events,2 roots,12 table
allocations,7 table returns,1 root return,175 PCP snapshots and14 node
snapshots;no root-at-head snapshot or allocator-register correspondence.
Interleaved console/ring fault copies are not independent executions.

The complete29028549-byte trace has213563 page events,95 selected records
for89 target pages,0 loss markers and0 stack mismatches. Publication return
appears once at355.064357;page events cover355.112392--358.990804. There
are0 lifecycle probe events. Raw,queue receipts and reports are retained in
recording-results/register-bridge-run-2240. No root lifetime is assigned by
comparing unaligned printk and trace clocks.

Both _printk registrations return1. Their actual tracefs error_log names
BAD_STRING at the format field (command offsets43 and41): String accepts
only memory argument. Frozen trace_probe.c:1491 requires FETCH_OP_DEREF or
another memory fetch for :string;FETCH_OP_ARG and FETCH_OP_REG are absent
from that accepted list. The existing upstream kprobe_args_string.tc uses
+0(argument):string. Therefore neither disabled BTF arguments nor a variadic
function refusal is the demonstrated cause. The named observation defect
is the missing explicit dereference in fmt=$arg1:string and fmt=%di:string.
The next shell uses fmt=+0($arg1):string and fmt=+0(%di):string for the same
entry probe,with error capture retained. This changes no publication policy,
component lifetime,image or timed command. The allocator's earlier corruptor
remains unidentified;there is no new scoped timing or successful repair.
1704/1725/2009 and bounded release2171 stay unchanged;agent loop paused.


## Explicit-memory lifecycle fetch preparation

The actual generated shell now uses +0($arg1):string,with +0(%di):string
as the existing failed-registration fallback. Both are explicit memory
fetches as required by the frozen parser and its upstream string selftest.
All4 generated shells pass sh-n;the setup has1 of each memory expression,
2 error captures,5 publication-enable triggers and0 stacktrace triggers.
Prepared shells/configuration are retained in recording-results/memory-bridge-prepare.
This fixes2240's named BAD_STRING observation defect. Actual registration
and lifecycle/page ordering still require this continuation's own records.
The recording component,original first-arm commands,600s diagnostic alarm,
images and timed cohort remain unchanged. No allocator repair is claimed.


2242/trial1795859661178884801 was selected live as VERIFY/kvm,8GiB
reference,with27GiB available before submission. It runs the committed
explicit-memory observation with the same recording package and original
first-arm commands. The selected request is retained beside preparation.
Actual registration,clock correspondence and earlier writer remain pending;
no forty-arm replay or new scoped performance row is submitted.


## Explicit-memory2242: lifecycle clock correspondence and bounded stall

2242/trial1795859661178884801 ended10:04:22UTC,return1,after the600s
alarm (600.000160815s measured). All _printk probe/filter/enable return0;
tracefs error diagnostics are empty. No register fallback was needed.
Its7170 serial lines contain0 BUG/Oops/completion markers and10 RCU-stall
reports. The repeated RIP observations are queued_spin_lock_slowpath+0x68
via decay_pcp_high+0x62/refresh_cpu_vm_stats+0xbd/vmstat_update+0xb.
These are stall stacks,not ten allocator faults. The selected job has0
running recorded descendants. No original copy_table fault is observed.

The27783333-byte trace retains1 publication return,1316 lifecycle events
and202039 page events. There are0 delivered loss markers/stack mismatches.
Lifecycle events span234.895232--238.205740;publication is235.153746;
page events span235.154090--238.209368. _printk's format string includes
an actual newline,so its numeric probe fields are on the following line.
Joining that continuation parses1316/1316 lifecycle events,not0. The1316
contain75 text allocations,4 roots,28 table allocations,1200 mapping
records,1 mm-free root record,7 table returns and1 root return.

Same-clock lifetime correspondence records107 text/root/table intervals,
8 with a captured explicit return and99 lacking a captured end. Within
those delivered intervals there are0 earlier page frees and0 additional
page allocations of an active recorded page. This is a bounded prefix
observation,not absence of the original corruptor:the trace stops long
before the alarm and lacks final per-CPU counters. The serial ring parser
has1307 records;1273 exact function/PFN/descriptor/CPU/owner tuples match
trace,with43 trace-only and34 ring-only. Later ring returns and missing
trace tail cannot be assigned complete page histories. Complete raw and
inspection JSON are retained in recording-results/memory-bridge-run-2242.

The next untimed continuation reads all QEMU vCPU registers,remaining
16KiB task-stack bytes and frame-pointer chains when the first existing
RCU-stall report arrives. It reuses PageWriteObservation/JitObservation,
sets no instruction/watch breakpoint,and detaches after that snapshot.
The frozen config has KASAN disabled and x86 THREAD_SIZE_ORDER2. This
observes the actual stalled CPUs rather than guessing a lock owner from
one reporting worker. It changes no guest function,publication decision,
image,measurement command or period. The recording package and first-arm
commands remain unchanged. The earlier PCP writer and corrected component
remain pending;no timed cohort is repeated or new performance row claimed.
1704/1725/2009 and bounded release2171 remain unchanged;agent loop paused.


2249/trial1795860762592934532 selects the committed stall snapshot as
VERIFY/kvm,8GiB reference,with25GiB available before submission. Actual
prepared4 shells pass sh-n and the configuration records stopped-CPU
observation enabled. The selected request is retained beside preparation.
No debugger breakpoint is armed by this mode;the first reported RCU stall
triggers one all-vCPU snapshot. Actual stopped PCs,stack bytes,frame chains
and any observation error await this job's own records. The earlier writer,
corrected publication and scoped1640 timing remain unresolved.


## Stall-snapshot2249: original allocator fault before a stall

2249/trial1795860762592934532 ended10:21:42UTC,return1. The5603
serial lines contain1 BUG,2 copies of the allocator RIP and0 completion
markers. The original __rmqueue_pcplist+0x7eb recurs. There are0 RCU
stall markers,so the stall observer never starts and there is no stopped
vCPU snapshot; this is not an observer failure or a captured lock owner.

The1018 lifecycle records contain75 text allocations,4 roots,21 table
allocations,14 table returns and2 root returns. There are289 PCP and25
node snapshots. One root-after-allocation snapshot still has that root
at CPU1 order0 PCP head. The allocator RAX descriptor and RCX descriptor+8
correspond to this last root. Its lifecycle record is absent from the
delivered trace prefix,so the earlier same-clock no-collision intervals
do not cover the faulty root. No prior writer or ownership error is yet
established. Complete raw,queue records and analysis are retained under
recording-results/stall-snapshot-run-2249. No timed arm or corrected
publication succeeded;1704/1725/2009 and release2171 remain unchanged.


## Native PCP mutation observation

The next untimed first-arm continuation uses six kprobes on the existing
frozen Native instructions: __rmqueue_pcplist+0x7eb/+0x7fd for list
removal,+0x6e9/+0x702 for bulk insertion,and free_frozen_page_commit
+0x55/+0x64 for single-page insertion. Each pair records its actual
descriptor,head and links before and after the existing stores. The
instruction boundaries and registers were read from this Native ELF.
Events start before scoped loading so the faulty root's initial allocation
is not omitted by waiting for publication return. Registration/enable
return codes and tracefs error diagnostics are retained; they do not
refuse publication. The existing all-vCPU snapshot also starts on a BUG
marker,covering2249's fault-before-stall outcome. No instruction/watch
breakpoint is armed. This is an observation of the original recording
component and first-arm commands,not a repeated timed cohort or a repair.

## Native mutation diagnostic2255 and retained-trace analysis2263

2255/trial1795862007426616955 ended10:51:54UTC,return1. Its6493
serial lines contain1 BUG,2 Oops headers,0 RCU-stall markers and0 completion
markers. All six Native mutation probes registered and enabled with return0.
The1650 lifecycle events include550 PCP snapshots and45 node snapshots.
The fault-triggered observer captured all four vCPUs:three in default_idle
and one in io_serial_out;these delayed snapshots do not identify the writer.
The interleaved RIP lines did not parse as intact symbolic allocator frames.

Raw shells,serial,lifecycle,snapshots and selected queue records are retained
in component/recording-results/native-mutations-run-2255. The complete
688795253-byte allocator.trace.gz stays at the absolute trace_path in its
result.json. An initial whole-file decode exhausted its process memory;
no raw file was changed. cab0009c43 adds bounded parallel streaming analysis.
2263/trial1795864128932738297 is selected VERIFY/heavy and running against
that retained trace only. No new guest or timed cohort is submitted.
The earlier writer and corrected component remain unresolved pending actual
mutation correspondence. No new deadline,execution p99,interval p99/max or
TPS exists;1704/1725/2009 and bounded release2171 remain unchanged.

2263 completed11:20:11UTC,return0. Its bounded streaming pass reads
12894409147 decompressed bytes and retains236267 mutations mentioning the
226 mapping-descriptor/node words. Counts are9979835/9979831 unlink before/
after,13986278/13986273 single-free before/after,and5891267/5891270 bulk
before/after. There are2341 delivered loss markers;unequal counts cannot
therefore establish an unpaired mutation. Six recorded roots have no
target-subset unlink with next0. All40363 selected unlink-before records
have node=page+8,first=node,prev=head;40362 same-CPU/page/head pairs have
after.first=before.next,with0 mismatches. These observed pairs do not name
the faulting page or exclude an earlier unobserved writer. Complete selected
rows,terminal receipt and correspondence are retained beside2255.

63badc81b2/2b979e76ae extend this same retained-data parser to include every
invalid unlink regardless of mapping-page membership and retain lifecycle
headers with their following numeric fields.2264/trial1795864956838964423
selects VERIFY/heavy against the same gzip;no guest or timed arm is started.
The original trace remains unchanged. The cause,corrected component and new
scoped performance row remain pending;the prior comparison rows stand.

2264 completed11:23:48UTC,return0. It retains one invalid unlink at
__rmqueue_pcplist+0x7eb,CPU3,time465.589318:node=page+8=first,next0,
prev=LIST_POISON2. The1951 same-clock lifecycle records include seven
root allocations;the faulty descriptor is the seventh root at465.589174,
144us before the failing table allocation. That root was absent from the
1650 serial-ring subset. Its selected preceding mutations include valid
CPU0 unlink/free traffic,with the last selected successful unlink at
465.579788. This is a descriptor/clock correspondence,not yet the earlier
writer. The first filtered pass did not select all events for this page.

baeb48e074 adds this now-identified descriptor/node to the existing parser
targets and retains the failing PCP head's mutations within100ms of the
fault.2265/trial1795865202017428907 selects that retained-data continuation
as VERIFY/heavy. Full2264 selected rows,lifecycle correspondence,receipt and
resources are retained beside2255. No guest or timed command is rerun.

2265 completed11:27:59UTC,return0. Its241723 selected mutations include the
faulty's root complete delivered descriptor matches:617 single frees and
418 bulk before/after pairs,615 unlink-before and614 unlink-after records.
The root allocation's unlink at465.589171 already has prev different from
the actual head,while next equals head and first=last=node. Its after record
still has first=node. The allocation returns this root at465.589174;the next
table allocation reuses that stale first pointer at465.589318 and faults.
This identifies the stale-head propagation through the root allocation;
it does not name the earlier operation which first made the queue invalid.
The preceding delivered selected mutation for this head is396.708514.

6b4aee6bb2 extends the same retained-data analysis over that preceding
head interval and retains delivered loss-marker text for inspection. It
starts no guest and changes no publication or benchmark behavior. The
component correction remains pending the earlier-writer evidence.

2266 completed11:32:08UTC,return0,with241991 selected rows and421
mutations for the failing head. Its last delivered earlier unlink is at
465.044629/465.044630,followed by the already-invalid root unlink at
465.589171. No delivered normal PCP mutation sets this head's first pointer
to the faulty root. The remaining change interval is544541us. There are
2341 loss markers overall,including361 for CPU3;their location relative to
that interval is not established by counts alone. Complete selected rows
and loss text are retained in2266-native-mutations.json.gz.

eae2d92510 retains each loss marker's nearest preceding/following same-CPU
clock within its bounded input chunk;missing boundary clocks stay null.
2267/trial1795865671578263995 selects the same-gzip analysis,VERIFY/heavy.
The earlier writer,corrected component and scoped timed arm remain pending.
No new guest,benchmark replay,image build,check,tuning or paper edit occurs.


## Retained loss-clock analysis2267

2267 ended11:36:10UTC,return0,same2255 trace only:12894409147 decoded
bytes,241724 selected records and2341 loss markers. CPU3 has361 markers;
its last bounded loss ends357.808950s. Six markers lack a preceding
chunk clock,but all have following clocks before350s;none lacks a following
clock. No delivered CPU3 loss interval overlaps465.044630--465.589171,
the544541us stale-head change interval. This does not establish complete
writer coverage:the six probes omit free_pcppages_bulk drain stores and
any non-Native execution. The earlier writer remains unidentified. Full
analysis,terminal queue records and summary are retained beside2255.
No guest,timed cohort,image build,publication check or paper edit occurred.


## Retained page-transition join2268

2268 returned0 on the same2255 gzip and retains430 selected page events.
The fault page has an allocation on CPU0 at465.579790 and another on CPU3
at465.589171,9381us later,without a delivered free between them. No
delivered loss interval on any CPU overlaps that interval. CPU3 has0
PCP-drain events in465.044630--465.589318. These observations locate
repeated allocation ownership before the root copy;they do not identify
the writer which changes CPU3 head to that page. All raw/queue/analysis
records are retained beside2255. No new guest or timed cohort ran.


## Direct Normal-zone PCP-head writer observation

The existing --watch-pcp observer now keeps four hardware write watches on
the Normal-zone order0 unmovable PCP heads,one per guest CPU. A root with
PFN>=0x100000 identifies the frozen x86 Normal zone;its existing snapshots
supply all four addresses. They stay fixed across later roots and zones,
addressing2181's observed zone omission. KVM watch registration replies
remain evidence,not publication decisions. Each actual head write retains
the stopped PC,registers and head bytes;an unrecognized writer additionally
retains all stopped vCPU stacks using the existing snapshot routine.
The four known Native next-store PCs are __rmqueue_pcplist+0x7f2/+0x702,
free_frozen_page_commit+0x64 and free_pcppages_bulk+0xf5. Other PCs are
recorded for attribution,not refused. The watch mode omits the Native
kprobes/trace stream so relocated probe instructions do not hide the writer.
It reuses the original recording component,first-arm commands and600s
diagnostic alarm. No image,publication policy,cohort or timing setting
changes. Actual arming,writer and corrected-component outcome are pending.


## Normal-zone2269: missing root notification

2269 ended12:13:35UTC,return1,with2 BUG markers,4 Oops headers and0
completion markers. The original __rmqueue_pcplist+0x7eb recurs. There
are0 root notifications,0 watch registrations and0 write records. Setting
page_lifecycle_ring=false removed both Native trace probes and the
/dev/kmsg-to-console forwarder. INFO-level lifecycle records therefore did
not reach serial_observer;the observer never started. This names an
observation defect,not a failed hardware watch or an identified writer.
Full run and queue records are retained in recording-results/normal-head-writes-run-2269.
The correction keeps the existing ring forwarder while omitting trace
installation in watch mode. The recording component and first-arm
commands remain unchanged;no image,timed cohort or publication check ran.


## Normal-zone2270: observed writes outside fault-head coverage

2270 ended12:22:36UTC,return1. All4 watches registered OK and captured
3896 writes:2153 rmqueue+0x7f2,1733 freecommit+0x64,8 rmqueue+0x702
and2 freepcpbulk+0xf5. There are0 unknown-writer records. Two roots and
0 completion markers are retained. The allocator fault remains+0x7eb;
its R13 head is outside all4 watched addresses,0x100 before the CPU1 head.
Therefore the observed writes do not cover the fault head. Full raw and
queue records are retained in recording-results/normal-head-ring-run-2270.
The next observation uses the existing kernel perf breakpoint API per CPU
and populated zone,rather than QEMU's four shared watch addresses. Frozen
CONFIG_PERF_EVENTS and CONFIG_HAVE_HW_BREAKPOINT are enabled. It remains
a non-timed first-arm diagnostic;no publication gate or image change.


## Per-CPU populated-zone perf writer preparation

The recording component now emits each populated zone's order0 unmovable
head for every online CPU before the first view allocation. The existing
--watch-pcp diagnostic stages its guest observer from diagnostic.py and
uses Linux perf_event_open(PERF_TYPE_BREAKPOINT,HW_BREAKPOINT_W,8 bytes),
one pinned event per zone and CPU. It retains event IDs and registration
errno on console and streams standard perf_event records through the
existing virtio port. Samples contain identifier,IP,TID,time,address,CPU,
callchain and interrupted x86 registers(mask0xff03ff);sample_type0x500af
follows the Linux perf_event ABI. Ring overruns and kernel lost/throttle
records remain observation limits. Each ring has a reader thread;records
are copied in batches without a project control protocol or publication
decision. The four-address QEMU head watcher is removed;the existing
all-vCPU fault/stall snapshot remains available. No image is compiled.
The recording component alone is re-produced by the existing producer;
the original first-arm commands and600s diagnostic alarm remain unchanged.
Actual perf registration and writer attribution await the real guest.


2271/trial1795869149607465870 completed12:32:45UTC,return0. The existing
producer retained8 replaced definitions and5 publication roots as one
recording component package. The package,changed flat source,overlay and
terminal queue records are retained in recording-results/allzone-perf-prepare.
Actual guest preparation has4 shells,all sh-n0,one perf observer launcher,
0 Native kprobe installations and a Python-compile0 observer. Actual perf
registration/publication/writer evidence remains pending. No image or
timing cohort was rebuilt or rerun.


## All-zone perf2272: repeated free path captured

2272 ended12:38:50UTC,return1,6569serial lines and0completion. All8
zone/CPU watches registered0;13024samples/4049400bytes decode fully,with0
delivered lost/throttle/overrun records. Faulthead0xffff88813bca99e0 is
covered. Faultpage0xffffea0001dc2b40 is allocated to pgd_alloc at
209.379809902s,freed through __mmdrop at210.818193560s,then enters
free_frozen_page_commit from ebpfos_operations_for_object+0xe9 at
210.867946284 and210.868261852s. Both latter chains pass file_view_open
and bpf_prog_get_fd_by_id. The intervening new_slab unlink and the final
filemap unlink each retain next=node,leaving a stale first pointer.
The existing Native disassembly places+0xe9 after decision_put(local).
This identifies a repeated-free path;the actual decision object/allocation
and its earlier ownership violation still need correspondence before a
root fix. Full raw,perf samples and selected page history are retained in
recording-results/allzone-perf-run-2272. No corrected publication or scoped
timing result exists;1704/1725/2009 and bounded release2171 are unchanged.


## Decision ownership correspondence2276

The retained2272 samples place the first observed invalid unlink at
__rmqueue_pcplist+0x7f2 in new_slab,called by
ebpfos_rule_resolve+0x3f through ebpfos_operations_for_object+0x8c.
Its sampled next equals the removed node. The later filemap unlink has
the same relation. Before that unlink,the page is returned through
__mmdrop and then through the decision-put path;the latter recurs after
the slab allocation. This names the observed invalid unlink and repeated
free path,not yet the decision ownership violation.

The frozen Native body keeps the locally resolved decision in R12,passes
it to ebpfos_rule_decision_put at+0xe4,and resumes at+0xe9. Decision put
tail-calls kfree at+0x47. Existing committed diagnostic184767b856 adds
Native resolve-return/put-entry and filtered kmalloc/kfree observations
for that correspondence.2276 is the untimed first-arm diagnostic using
the same recording component and original commands,not the1640 timed set.
All-zone perf output in2272 was4049400bytes;the new trace selects only
the two decision allocation/free call sites. No image is compiled.
The corrected component and scoped metrics remain pending.


## Decision2276: hashed trace pointers prevent the page join

2276 ended13:06:05UTC,return1,11887serial lines and0completion.
The two Native decision kprobes return EINVAL;both selected kmem
tracepoints enable0. Retained6668PCP samples decode all2046184bytes,
with0delivered lost records.6838selected allocations and3frees are
delivered. The frees use2distinct pointer renderings;both match40-byte
decision allocations. Their text ptr fields are31/30-bit hashed `%p`
renderings,not raw addresses. They cannot join the page descriptor
registers. No decision ownership violation or corrected component is
claimed from that failed join. Full raw,queue and parsed records are in
recording-results/decision-ownership-run-2276.

The existing observer now reads those same filtered kmem events through
standard perf RAW samples and retains the running kernel tracepoint
formats beside the event IDs. No kprobe is required. The decoder matches
all13024retained2272samples field-for-field and all4049400bytes.
This corrects the named pointer-rendering observation defect;it changes
no image,publication decision,workload command or timed cohort.


## Raw decision2277: the selected free follows a slab allocation

2277 reached the original600s diagnostic alarm,end13:22:18UTC,return1.
5454serial lines contain6RCU-stall reports at queued_spin_lock_slowpath+0x68
and0completion. All8filtered RAW decision tracepoints registered0;7of8
zone/CPU head watches were delivered,with4kmsg EPIPE reports.726581RAW
samples contain366459allocations and360122frees using56distinct real
pointers.28952PCP samples and all73107728bytes decode,with0delivered perf
lost/throttle or reader-overrun records. Missing head coverage remains.

The indexed retained analysis2279 completed0 in15.102s. Its one selected
page has16PCP mutations and a40-byte/64-byte-allocated decision at page
offset0. That decision allocation follows a new_slab allocation and its
free precedes the slab page return. No selected unlink has next=node.
This is consistent with an empty slab return;the decision path alone is
not evidence of the earlier ownership violation.2272's repeated-free
path remains an observation,not a causal double-free attribution.

An initial all-free/all-sample join was quadratic and was stopped by exact
owned PID. The indexed reader stores each affected page once. Its first
queued invocation2278 failed before analysis because an earlier main
guard ran before the appended reader definition;af879b9567 moves dispatch
after all definitions and2279 reads the same raw successfully. Full raw,
formats,analyses and all3queue trials are compressed beside this record.
The next observation follows all page allocation/free sources with standard
RAW tracepoints and callchains,including queues not covered by the
order0unmovable head watches. No corrected component or scoped result
is claimed;no timed cohort,image rebuild,tuning or publication check ran.


## Full page-source RAW observation

The existing untimed observer now records kmem:mm_page_alloc,mm_page_free
and mm_page_free_batched on every guest CPU,beside the two filtered
decision events. Standard perf samples retain raw pfn/order fields and
callchains;the running kernel event formats remain beside their IDs.
These page-source events cover allocations outside the watched order0
unmovable lists and higher-order page ranges. This addresses the named
head-coverage gap;registration,loss and actual ownership correspondence
remain observations to collect.

The existing virtio output uses a local Unix chardev connected to a gzip
reader,so the full raw stream is compressed while the guest runs. No
uncompressed disk copy is created;perf-stream.json records delivered
bytes and reader errors,and collector-stop tail omission remains explicit.
The original first-arm commands,recording component and600s diagnostic
alarm are unchanged. Existing stopped-vCPU observation also records the
first fault or RCU-stall state. No image compile,timed cohort,publication
check,tuning or paper edit is introduced.


## Page-source observation2280 and retained decoding

2280 ended13:43:20UTC,return1 at the original600s diagnostic alarm.
6918serial lines contain0completion markers and2RIP copies at
__rmqueue_pcplist+0x7eb,beside the recorded printk-path faults/stalls.
The virtio stream delivered7836387048bytes with no collector error and
compressed directly to337755734bytes. The numbered64MiB parts in
component/recording-results/page-ownership-run-2280 concatenate to the
original gzip bytes;raw guest logs and the selected queue trial are retained.
Collector-stop tail omission remains explicit;registration and loss counts
still await full decoding. No corrected-component or scoped result is claimed.

Retained reader2286 uses the existing two-pass page selection. Its single
core execution exceeded one minute,so4b1513ec82 factors the unchanged perf
decoder over bounded complete-record chunks on all cores.13024retained2272
records and4049400bytes match field-for-field across a record-aligned split;
parallel counts also match,with0lost records. No guest,publication decision,
image build,workload command or measurement setting changes.


### RAW callchain field-order correction

2286 was stopped after a named decoder defect was demonstrated,not for
investigation duration. For RAW samples with CALLCHAIN,the decoder read
callchain before CPU. The frozen perf_event.h:989-1009 places CPU first.
The first20000records kept their event counts but decoded10189allocation
and7298free orders as4294967295;the subsequent page-range shift explains
the running reader's large allocation and lack of input progress.
8fb6524cc1 corrects field order without a new check. The same prefix now
has orders0/1/2/3/5/10;no guest or trace capture is repeated.
The previous no-callchain2277record remains identical:366459kmalloc,
360122kfree,28952PCP samples,73107728bytes and0lost records.

2288/trial1795874736129357297 runs the corrected parallel reader against
2280's retained gzip only,VERIFY/heavy/8GiB reference.2286's selected
trial,cancellation and ownership cleanup are retained beside it. No earlier
ownership violation or corrected-component success is inferred before this
analysis returns.1704/1725/2009 remain unchanged;1640 scoped set is pending.


## Corrected retained reader2288

2288 completed0 in96.999s. All7836387048bytes decode:10106000page
allocations,12099686page frees,8698731batched-free records,283994decision
allocations,276269decision frees and25348PCP samples.120target pages retain
53599events. There are21992PERF_RECORD_LOST records;these are records,not
a decoded lost-event count.4531repeated source candidates comprise4526
allocations and5frees. The5free candidates use CPU1/PID182's same
free_unref_folios/truncate_inode_pages_range path,317-329ms apart. Missing
allocation events under loss prevent a double-free attribution.

All20RAW registrations and7head watches report0;one of8delivered zone/CPU
notifications has no registered watch. The fault's head matches zone0/CPU3,
which is registered. Its770selected page events end after a pgd allocation,
__mmdrop free and a __tlb_remove_folio_pages_size allocation;the missing
unlink observation and loss prevent locating the earlier ownership error.
No target-root sample establishes a new invalid unlink in this run.

The page-source trace also records allocations from its own virtio writer
(alloc_buf/port_fops_write) and corresponding buffer frees. The existing
trace_pipe collector already excludes its reader PID;the RAW perf observer
needs the same exclusion across its threads. This is a named observation
feedback defect,not a reason to rerun a timed cohort. Full2288report and
selected queue trial are retained beside2280raw. Corrected publication and
1640scoped results remain pending;1704/1725/2009 are unchanged.


## Observer source-thread exclusion

a3de5f4dcb applies the existing trace-reader exclusion to RAW perf events:
each event filter keeps its original decision call-site predicate and
excludes the observer's currently running native thread IDs. The filters
are refreshed after each drain thread starts,including head-watch drainers.
Filter results are reported as observations,never publication decisions.
PERF_RECORD_LOST now also retains its standard event ID and lost count.
No image,Native body,component definition,workload command or timing changes.

Four actual generated shell scripts pass sh-n and the staged observer parses.
2289/trial1795875375173888459 is selected VERIFY/kvm/8GiB reference,
start14:16:15UTC,with27GiBavailable before submission. It keeps the original
recording component,first-arm commands and600s diagnostic window.2290/
trial1795875403999481570 reads2280's retained gzip only to attribute its
loss records. Prepared scripts and both selected requests are retained in
component/recording-results/self-filter-prepare. Actual filtering,loss and
earlier-writer attribution await the run;no repair or scoped metrics claimed.


## One-shot trace filter and retained loss attribution

2289 ended14:26:16UTC,return1 at600s.3824serial lines contain0completion,
0PTVIEW allocation records,0watch notifications and0registered head watches.
The20RAW events opened,but40filter reports contain400EEXIST results.
The frozen trace_events_filter.c:2721-2722 rejects a second filter;refreshing
filters therefore did not install the growing observer-thread exclusion.
No writer attribution or component execution result follows from this run.
6785885408delivered bytes compressed to300668848bytes with0collector errors;
allraw is retained as ordered48MiB gzip-byte parts in self-filter-run-2289.

2290 completes0 and decodes the21992retained2280loss records as5006488
lost events. Loss belongs to RAW page/decision sources,not the delivered
head-watch IDs:page-free CPU1/3 dominate. The fullper-source table and
updated ownership JSON are retained beside both selected queue trials.
The5apparent repeated frees remain candidates under missing allocation data.

0c62a14d4b uses a fixed collector per guest CPU,started before any RAW
filter. Each event is opened disabled,receives its original call-site
predicate plus allfixed collector thread exclusions once,and is enabled
after mapping. Later head streams use those same collectors. This removes
the unsupported filter updates and4lines net;no new check or publication
decision. Fouractual shell scripts pass sh-n and the staged Python parses.
2291/trial1795876144410708197 is selectedVERIFY/kvm/8GiB reference,
start14:29:04UTC,26GiBavailable before,code0c62a14d4b;originalrecording
component,first-arm commands and600s alarm unchanged. No1640timed set,
image/Native build,tuning,paper edit or corrected-component claim.


## Source-event observation before view preparation2291

2291 ends14:39:06UTC,return1 at the original600s alarm. All20 RAW
sources and20 one-shot exclusions install0,without EEXIST. It loads902
function lines but reaches0 PTVIEW records,0zone notifications,0head
registrations and0completion markers. The7,001,259,216-byte stream is
288,322,925bytes compressed;allraw and queue receipts are retained in
component/recording-results/once-filter-run-2291 as ordered48MiB gzip parts.
2292 decodes the same stream completely,return0:8,335,096page allocations,
11,777,429frees,7,717,719batched frees,14,527decision allocations,8751loss
records and0target pages. These data do not identify a corrupting writer.

Tracing allpage sources during component loading keeps this diagnostic
from reaching its target stage before the alarm. The observer now leaves
the already-open RAW events disabled until the first existing PTVIEW_WATCH
notification in view preparation. That notification is emitted before
scoped rule publication and mm binding;the observer receives it
asynchronously,so delivered coverage still needs the actual registrations.
The recording component,first-arm commands and600s diagnostic
alarm remain the same. This changes observation only;the corrected
component and original1640scoped set remain pending.


The exact boot Native and its symbol ELF match at the retained entries
__mmdrop,__rmqueue_pcplist,ebpfos_operations_for_object and
 ebpfos_ptview_bind:2,000bytes per entry compared in memory after decoding
its existing bzImage,without writing or compiling another image. This
rules out the suspected file-time skew for these instruction windows only.
The earlier invalid new_slab unlink remains named at
__rmqueue_pcplist+0x7f2;neither that correspondence nor a repeated-free
callchain establishes the earlier ownership violation.

2293/trial1795877889840989946 is selectedVERIFY/kvm/8GiB reference,
start14:58:10UTC,27GiBavailable before,codeeaa96f1660. Fouractual
shell scripts pass sh-n and the staged Python parses. The original
recording package,first arm and600s diagnostic remain unchanged;RAW
source enable now follows the existing preparation notification. Its
selected request and prepared scripts are retained beside2291. Actual
head coverage,loss and writer correspondence await its output;no scoped
p99/deadline/interval/TPS result or corrected-component success is claimed.


## View-triggered observation2293 and retained analysis2297

2293 ends15:02:32UTC,return1,after262.078s. It retains4559serial lines,
281PTVIEW events,8zone notifications,4DMA watch registrations and0completion.
The1,320,424-byte delivered stream compresses to76,794bytes without a collector
error. The allocator fault remains __rmqueue_pcplist+0x7eb;it occurs while
Normal-zone watch registration has not yet completed. Raw logs remain compressed.
2297 reads this same stream,return0:2300alloc,483free,359batched-free,30decision
alloc,14decision free and811PCP samples;93target pages,131selected events.
One CPU1 page-allocation loss record contains2688lost events. The single
repeated-allocation candidate has a CPU3 new_slab allocation followed2.688ms
later by a JIT bind allocation;it does not establish an ownership violation.
None of494delivered unlink samples has prev different from its head or
next equal to the removed node. This prefix does not identify the earlier writer.
Fullraw,decoded histories and both selected trial records are retained in
component/recording-results/view-trigger-run-2293. No new scoped metrics exist.

Route review:the earlier2146 retention body still called Native map_page and
free_mapping through direct helper imports,as the2155 IR already established.
That result cannot rule out retention with the helper closure actually inside
the component. The next version inlines copy_table/map_page/free_mapping into
its public roots and retains the existing decision-get reference for the VM
lifetime without replacing/releasing an mm lease. This addresses the concrete
repair-coverage defect;it is not a claim that2272's earlier invalid new_slab
unlink at __rmqueue_pcplist+0x7f2 was caused by a proven decision double free.


## Closed retention component2298

0b781cff80 retains mappings and already-acquired decision references until
VM shutdown. copy_table and map_page are always_inline private helpers;
free_mapping is the retained no-op inside the public bind/mm_free roots.
ebpfos_ptview_mm_retain keeps its caller's reference rather than releasing
another binding's lease after bind dropped the mm lock. No per-call check,
image change or benchmark change is introduced.
Producer2298 ends15:14:06UTC,return0,three trusted publication roots. Actual
load IR for allthree has0old copy_table/map_page/free_mapping imports and
0graph-reclamation imports. The original2146 trial did not establish that
coverage. Package,flat source,IR,coverage record,prepared original scoped
commands and producer receipt are retained in recording-results/closed-retain-prepare-2298.
This is the concrete helper-coverage repair,not a proven cause of the earlier
invalid new_slab unlink. The changed component justifies the next original
scoped set;its execution outcome and metrics are still pending. Standalone
normal/site results are diagnostic and do not decide trusted publication.


2299/trial1795878995836694056 starts15:16:36UTC,VERIFY/kvm/8GiB,
using the original forty-arm1640 set and the closed retention package.
Four actual launch shells pass sh-n;each has one shared bootstrap publisher,
zero scope options on it,a background lifetime holder and readiness before
its nested map-create/scoped publisher. No trace,quiet-host timing or new gate
is added. The changed helper closure is the named implementation defect for
this attempt;successful production does not establish allocator repair.
2300/trial1795878997374746159 independently replays the existing normal/site
requests;the site review is queued after those data. Neither job gates2299.
An initial direct submit call omitted the helper's required priority key and
raised KeyError before queue creation;the actual selected submissions supply0.
Deadline,execution p99,completion-interval p99/max and pgbench TPS await2299.


## Closed component scoped launch2299: pre-kernel QMP timeout

2299 ends15:21:17UTC,return1,after280.818s including guest preparation.
Only8serial lines remain:SeaBIOS1/iPXE2,Linux-version0,component completion0.
The runner raises TimeoutError while the initial pin_vcpus QMP constructor
waits for qmp_capabilities. There is no publication receipt,no allocator fault
and no timed arm result. The closed retention component was not exercised.
Its deadline,execution p99,completion-interval p99/max and TPS are unavailable.
Fullraw and selected queue records are retained in recording-results/closed-run-2299.

Source review shows guest serial writes to a regular file. Blocking the
host serial callback therefore does not establish QEMU serial backpressure;
the cause of the missed QMP reply is not captured. No runner change or timeout
increase is justified from this record. The same original set may continue
under this named pre-measurement QMP startup failure,with a new raw directory
to preserve2299. No successful measurement is repeated. The corrected helper
closure remains unchanged;the underlying PCP ownership cause remains open.


## Closed component diagnostics2300/2301 and startup continuation2302

2300 replay and2301 site review both end0. Ordinary control rejects allfour
existing requests:original bind-22;corrected bind,original mm_free and
corrected mm_free-13. The verbose original bind is incomplete-28 with its
log truncated;the other three reject-13 without truncation. Site review
retains the same rejection/incomplete boundaries. These requests cover bind
and mm_free,not the third publication root mm_retain. All86 diagnostic files
and both queue trials are compressed beside the four-row result. No verdict
controls trusted publication,and no new check or refusal is introduced.

2302/trial1795879629222267584 starts15:27:09UTC,VERIFY/kvm/8GiB
reference,with18GiB available at preflight. It continues the same original
1640forty-arm set after2299's named pre-kernel QMP startup failure. Only the
raw output run name changes;closed retention package,commands and600s guest
console diagnostic remain unchanged. No prior timed measurement is repeated.
The selected request and initial ownership/memory records are retained in
closed-qmp-prepare-2302. Actual publication,allocator outcome and deadline,
execution p99,completion interval p99/max and TPS remain pending.


## Closed component scoped continuation2302

2302 ends15:33:51UTC,return1. The first Native workloads arm reaches
the published ebpfos_ptview_bind body at+0x309 and faults in
__rmqueue_pcplist+0x7eb. There is1BUG,2Oops and0component completion;
no timed arm completes. The closed graph/decision retention component
does not remove the allocator failure. It is not a successful root repair.
Full raw and selected queue records are compressed in
recording-results/closed-run-2302. Deadline misses,execution p99,
completion-interval p99/max and TPS remain unavailable;the1704,1725,2009
rows remain unchanged. The earlier observed invalid unlink is still
__rmqueue_pcplist+0x7f2 in new_slab;its earlier ownership cause is open.
No timed repeat is scheduled on this unchanged component.

## Decision allocation/release instruction-boundary observation

The retained2272 writer records place two decision-release page returns
around the first observed invalid new_slab unlink at
__rmqueue_pcplist+0x7f2. The allocated decision address and the argument
actually passed to decision_put are still missing from that run. The
closed graph/lease retention component2302 also faults, so retention alone
has not identified or corrected the earlier ownership error.

The existing untimed observer now records Native instruction boundaries at
ebpfos_rule_resolve+0x3f (RAX after kmalloc) and
ebpfos_operations_for_object+0xe4 (RDI before decision_put). Two execute
slots and the two populated-zone head slots fit the four hardware slots
per CPU. Actual registration errors and delivered loss remain evidence.
The existing two call-site-filtered RAW kmalloc/kfree events start before
rule publication; full page-allocation/free events are omitted. This
avoids the all-page source volume which prevented earlier observations
from reaching view preparation, while retaining the decision interval
which a view-triggered start could miss. Collector-thread filters and
streamed gzip remain. This observes ownership; it adds no publication check.

Only the existing diagnostic and its retained-data reader change. The
actual staged guest Python parses, and git diff --check is clean. The
original recording component, first-arm command and600s diagnostic limit
are unchanged. The1640 timed cohort is not repeated on the failed closed
component. No image, Native kernel, settings, verifier or paper changes.

Job2304/trial1795881509755288001 selects VERIFY/kvm,8GiB memory
reference,code b0da1060f6,and starts15:58:30UTC. Preflight available
memory is22GiB. The selected request and startup resource/ownership files
are compressed in recording-results/decision-boundaries-prepare-2304.
All four actual generated shells pass sh -n and the staged guest observer
parses. Actual execute-slot registrations,decision pointer correspondence,
loss and allocator outcome remain pending;none is inferred from submission.


## Decision-boundary observation2304 and retained analysis2308

2304 ends16:03:47UTC,return1. Its4539serial lines contain2Oops,
1fault at __rmqueue_pcplist+0x7eb and0component completion. The delivered
2,917,008-byte stream compresses to180,672bytes with0collector errors.
Eight PCP write registrations and eight RAW source registrations succeed.
All eight decision execute registrations fail with EINVAL;0execute samples
therefore do not establish an allocation/release pointer correspondence.

2308 analyzes the same retained stream,return0:7193decision allocations,
684frees/43distinct free pointers,1652PCP samples,3loss records. The selected
page has3allocations/2frees and8mutations;the observed new_slab unlinks are
__rmqueue_pcplist+0x7f2. Pointer reuse with intervening allocation is not a
double-free finding. The earlier ownership cause remains open. Full raw,
analysis and both actual queue trials are compressed in
recording-results/decision-boundaries-run-2304.

The named observer defect is the execute breakpoint length:diagnostic.py
passes1,while the frozen arch/x86/kernel/hw_breakpoint.c execution branch
accepts only sizeof(long),8on this target. Correcting that descriptor does
not change the image,component,publication checks or benchmark. No scoped
metrics are available,and no unchanged timed cohort is repeated.


The observer's execute descriptor now supplies bp_len8,matching the frozen
x86 ABI. The diff changes that one descriptor field;Python parses. Actual
registration and allocation/release correspondence remain to be observed.
This is an untimed continuation for the named EINVAL observer defect;the
recording package,first-arm command,RAW filters and600s diagnostic remain
unchanged. No scoped timed run is submitted on the failed retention body.


2309/trial1795882188354924750 selects VERIFY/kvm/8GiB reference with
20GiB available at preflight. It runs the corrected execute descriptor
from f9e42a7db1 with the same recording component and original untimed
first-arm command. The selected actual request and startup resource files
are compressed in recording-results/execute-length-prepare-2309. Actual
registrations,loss,pointer correspondence and allocator outcome remain
pending. Compressed streaming remains;no timed cohort is submitted.


## Execute observation2309

2309 ends16:15:06UTC,return1,with6928serial lines,0component completion
and2RIP copies at __rmqueue_pcplist+0x7eb. All8execute,8PCP and8RAW
registrations succeed. The137297736-byte stream is fully decoded and
compresses to5160936bytes. It contains14690decision allocations,
7842frees,14687resolve-return samples and299109put-entry samples.
All7842nonnull observed puts match the same task's last returned decision
and R12. No bad put is identified. One resolve event loses240samples;
there are0throttle/unthrottle records. This does not prove every lifetime.

The fault-head watch has51samples. Its last delivered mutation is a
free_frozen_page_commit+0x64 return through __mmdrop;the fault follows with
that head still naming a poisoned page. A head-write breakpoint observes
only stores to the watched address. An invalid unlink with prev != head
can update another node without writing that address,so0observed invalid
head-write unlinks does not establish absence. The instruction before the
unlink at __rmqueue_pcplist+0x7eb has both next and prev in registers;
an execute observation there can retain the missed unlink directly.
The earlier new_slab unlink+0x7f2 remains observed,not a proven decision
double-free. Full raw,decoder reports and selected queue records are
compressed in recording-results/execute-length-run-2309. No corrected
component success or new scoped deadline/p99/interval/TPS is claimed.


The existing observer now uses one Native execute slot perCPU at
__rmqueue_pcplist+0x7eb,before either neighbour write,in place of the two
decision execute slots. Both zone-head watches and the original filtered
RAW decision events remain. The retained-data reader reports first-node
unlinks whose prev differs from the passed list head;full registers and
callchains stay compressed. This is observation only,not a call-path check,
publication condition or allocator repair. Original recording component,
first-arm command and600s untimed diagnostic remain unchanged. No timed
cohort repeats on the failed retention component.


2314/trial1795884236833198194 selects VERIFY/kvm/8GiB reference from6362d1ed84,with14GiB available at preflight. Four actual staged shells pass sh -n and the staged Python parses. It observes the original untimed first arm with the recording component and streamed gzip;actual first invalid unlink and loss remain pending. No scoped timed cohort is submitted. Selected request and startup evidence are retained in recording-results/unlink-before-prepare-2314.

## Bounded decoding of the retained pre-unlink stream

2314 ends16:53:58UTC,return1 at the unchanged600s diagnostic limit.
Its collector retains1,062,319,488bytes compressed to about67MiB with
no collector error. The first retained-data analysis2318 was stopped:
the old small-dataset reader retained every execution-breakpoint sample,
reaching4,804,444KiB RSS after33s before producing a report. This is a
reader memory defect; it establishes neither an earlier writer nor a repair.

The reader now reuses its existing bounded parallel record decoder. Its
first pass retains all head writes, invalid unlinks, decision boundaries,
decision RAW events and losses. Its second pass recovers valid unlinks for
the selected pages. Original record offsets and total sample counts remain
separate from selected evidence. Full compressed input stays unchanged.
This changes no guest, component, publication rule or timed cohort.
Python parses and diff whitespace checks pass; actual retained-data decoding
and earlier ownership attribution remain pending.

2321/trial1795892306690398605 completes0 in12.853s using the committed
bounded reader and an8GiB process address-space limit. All1,062,319,488
bytes decode:2,759,378unlink executions,8,501decision allocations,0decision
frees,7loss records/3,375lost events. There are0invalid unlinks,0head-watch
registrations,0view lifecycle records and0completion markers. Consequently
this run does not cover the failing view interval; the absence of an invalid
unlink is not evidence that publication is repaired.

The named observation defect is enabling every allocator execution before
component loading finishes. Execute registration now starts at the first
existing PTVIEW_WATCH notification, while the two filtered RAW decision
sources still start before publication. Zone-head registrations, original
recording component, first-arm workload and600s untimed bound are unchanged.
Registration itself remains asynchronous: missing early coverage must still
be reported. No corrected component or scoped timing is claimed. The
existing retention helper is also exposed for complete compressed diagnostic
and selected-trial archival; it does not inspect or gate publication.

2323/trial1795892469460147602 starts19:01:10UTC from375c54c734,
VERIFY/kvm/8GiB reference and12GiB process address-space limit,with22GiB
available at preflight. All four actual staged shells pass sh-n and the
staged observer parses. The selected queue request and prepared data are
retained in recording-results/unlink-view-trigger-prepare-2323. It runs
only the original untimed first arm; the new execution-registration timing
is not a component repair. Earliest invalid unlink, actual registration
coverage and losses remain to be collected. Original1640scoped set remains
pending,1704/1725/2009 unchanged,with no new scoped metric or repair claim.

## View-triggered2323 and shared decision lifetime intervention

2323/trial1795892469460147602 ends19:11:11UTC,return1 at the original
600s untimed diagnostic bound. Its collector retains71,131,544bytes with
no collector error. Retained-data analysis2327/trial1795894510029577498
returns0 in9.218s and decodes every byte:39,106decision allocations,
24,781frees,97,973pre-unlink executions and42,621selected samples.
All four execute and eight zone/CPU watches register0. There are six
delivered loss records totaling5,913events. There are no observed invalid
unlinks, no allocator RIP record and no component-completion marker.
Consequently this bounded diagnostic does not establish a successful
publication or disprove the earlier malformed unlink. Full compressed raw,
decoded selections and both actual queue trials are retained in
component/recording-results/unlink-view-trigger-run-2323.

The earlier malformed unlink remains the retained2272 new_slab path at
__rmqueue_pcplist+0x7f2, between page returns through
ebpfos_operations_for_object+0xe9 after decision_put(local). The correspondence
does not prove that the same decision was freed twice. Mapping-graph retention
2298/2302 left this distinct decision-release path active and still faulted.

The next single-component intervention replaces the shared
ebpfos_rule_decision_put body with guest-lifetime retention of each resolved
decision and its generation leases. It covers all callers, including object
resolution before a task has a cached decision, and adds no call-path test.
The existing producer compiles only that root from kernel_rule.c. Its output
replaces the current bootstrap package in the same persistent component
directory; earlier component bytes remain in the committed compressed evidence.
The original Native ptview functions run with this version. The retained
bootstrap is installed globally before the unchanged first-arm workload and
kept until guest shutdown. Decision and generation allocations are deliberately
retained for this bounded guest; no bounded-memory or reclamation result is
claimed. This is a causal lifetime intervention, not an established root fix.

The preparation dry-run resolves the existing kernel_rule recipe and one
publication root, with image_build/guest/publication false. Actual component
emission, trusted publication and the original first-arm outcome remain to
be observed. If it removes the blocker, the original1640scoped commands are
used once with this bootstrap. Verifier and site diagnostics remain beside
publication. No image, Native, kernel, budget, timing setting or paper changes.

2328/trial1795894711194035943 completes0 in12.098s on91824a6b56.
The existing producer emits exactly one trusted publication root,
ebpfos_rule_decision_put. The package plan contains that root only;
CC/LD/AR command-line counts in its worker log are0/0/0. Frozen image,
Native and kernel are not rebuilt. Full producer data and actual queue
trial are compressed in component/recording-results/decision-retain-prepare-2328.

The existing run.py dry-run prepares all four actual Native/AOT and
workloads/process shell variants successfully. Its40-arm plan preserves
the original1640order,10pairs,1000us period,60s workload,5s warmup,
four threads and original load commands. Only the run name and retained
bootstrap component change. Each shell starts the global bootstrap owner
in the background, waits for its ready event before map_create and keeps
it installed through guest export. The prepared shells and plan are
compressed in component/recording-results/decision-scopes-preview.
The ordinary/site request dry-run also succeeds for the original and
retained decision-put bodies. These requests report independently and do
not gate the trusted publication. Actual guest publication, completion,
deadline misses,execution p99,completion-interval p99/max and pgbench TPS
remain pending; producer success alone supplies none of those results.

2329/trial1795894854031481624 starts19:40:54UTC frombb0f80b5dd,
VERIFY/kvm/8GiB reference and12GiB address-space limit,with19GiB available
at submission. Its selected request is the original40-arm scoped command
with the decision-retention bootstrap.2330/trial1795894855103402129 queues
the independent ordinary/site replay;2331/trial1795894871690199693 queues
its review after2330. Actual queue-selected trial paths, workstream, group and
arguments were read back. Startup resources and the prepared cohort are
retained in component/recording-results/decision-scopes-start-2329;
growing guest files there are startup snapshots, not final evidence.
The component's actual publication, earlier unlink outcome and scoped
metrics still require the run's final raw data. No causal repair or benefit
is claimed from successful emission or queue startup.

## Decision-retention first-arm outcome2329

2329/trial1795894854031481624 ends19:48:21UTC with return1 after
446.240s. The first Native/workloads arm retains3,841serial lines,
1,021loaded definitions and no completion or timed-workload marker.
The recorded loop publication lasts793,197,919ns. The guest again faults
at __rmqueue_pcplist+0x7eb, through copy_table+0x4c,
ebpfos_ptview_bind+0x1ea and ebpfos_rule_bind_view+0xac.
The earlier malformed new_slab unlink at+0x7f2 remains the identified
earlier invalid unlink; its ownership cause is not established.

The prepared script starts the retained decision-put bootstrap owner before
map_create, and waits for its ready file. Its stdout and final publication
receipt remain inside the failed guest and were not exported. The serial
transcript therefore does not independently establish that root's publication
or execution. There is no successful repair or new scoped performance row.
No subsequent timed arm was started; the unchanged component is not rerun.
Complete final output and the selected queue trial are compressed in
component/recording-results/decision-scopes-run-2329.

2330's replay command returns0, but its underlying site-load guest returns1
without RT_COMPONENT_COMPLETE or verifications.json.2331 returns0 and
reports both original and retained decision-put OPEN/incomplete because
that verdict file is missing. These are infrastructure-incomplete diagnostics,
not ordinary verifier acceptances or refusals. All24files and both queue
trials are retained in recording-results/decision-retain-sites-2330.

The next observation corrects a coverage omission: the current per-CPU perf
watch for each PCP head runs only on its owning CPU. It cannot observe a
different CPU writing that address. Earlier retained evidence already has a
CPU0 allocation followed by a malformed CPU3 unlink without an intervening
delivered free. The CPU3 heads of the populated zones will be watched on
every CPU. The high-volume allocator execute breakpoint is omitted from
this head-writer observation; RAW decision sources remain unchanged.
This is an untimed observer correction, not a component repair or a claim
that a cross-CPU writer has been found. Other owners' heads and the interval
before asynchronous registration remain outside this observation.

2334/trial1795896018398315405 starts20:00:18UTC from2a3c781f68,
VERIFY/kvm/8GiB reference with12GiB address-space limit and21GiB
available before submission. The selected queue request is read back:
original recording component, first Native/workloads arm, compressed
stream and600s untimed bound. The four staged shells pass sh-n and
the staged guest observer parses. Preparation and startup snapshots are
retained in recording-results/cross-cpu-head-prepare and
cross-cpu-head-start-2334; final raw must be retained after completion.
Actual cross-CPU registration and writer attribution remain pending.
There is no corrected-component or scoped-metric success claim.

2334 ends20:05:33UTC,return1 after314.260s. Eight watches register0,
covering both CPU3 zone heads on all four execution CPUs. The guest
retains5,952serial lines and four __rmqueue_pcplist+0x7eb RIP records,
with no completion. This time the fault is on CPU2: its head is outside
that CPU3 address selection. Thus this run cannot exclude a cross-CPU
writer to the actual fault head. The29,907,368-byte stream is fully
decoded by2335 in5.831s,return0:54,362decision allocations,45,323frees,
10,413head samples and0delivered losses. All observed head writes execute
on the owning CPU,at the four known Native allocator offsets. There is
no evidence here for a cross-CPU corruptor or a successful repair.
All34final files,analyses and both selected queue trials are retained in
recording-results/cross-cpu-head-run-2334.

The next observation removes the CPU3-only address selection. The existing
Native mutation probes already establish that __rmqueue_pcplist's unlink
boundary accepts an ordinary kprobe. A RAW perf source at the pre-write
boundary can retain its page,node,next,prev and head with the callchain.
Its trace-event filter selects a mismatched prev for any of the eight
notified order0 heads,using each head's literal address in both comparisons.
This avoids recording every valid allocator execution and covers all head
owners without requiring eight hardware slots per CPU. The regular head
watches again cover each zone's owning CPU. These are observation filters;
no allocator instruction,publication decision or benchmark command changes.
Registration timing and reported losses still limit the evidence.

The same existing pre-insertion boundary at
free_frozen_page_commit+0x55 supplies a second filtered RAW source. It
retains a page only when its old next or prev still equals one of the
notified PCP heads. These are candidates for insertion while linked,
not a double-free proof. The raw page,next,prev,destination head,old first
and callchain are retained before the Native insertion instruction.
The decoder keeps these candidates separately from malformed unlinks
and joins their pages to the existing decision allocation/free records.
The frozen struct page places pcp_list after its flags word,matching the
existing Native page+8 node correspondence. No image or component is
recompiled for these two observation sources.

2336/trial1795896668382887288 starts20:11:09UTC,VERIFY/kvm/8GiB
reference,12GiB address-space limit,27GiB available before submission.
The selected request retains the original recording component,first
Native/workloads arm and600s untimed bound. Both observation sources and
the reader are committed in d144c59980/b52a1c0b60. The four actual shells
pass sh-n and the staged observer parses. Preparation and15startup files
are retained in recording-results/filtered-unlink-prepare and
filtered-unlink-start-2336. Actual probe/filter registration and earlier
writer attribution require the final raw output; startup snapshots are
not final evidence. No scoped timed arm or corrected component is claimed.

### Filtered unlink diagnostic2336 and retained analysis2337

2336 returned1 at20:15:16UTC after246.898s. The4585-line serial
record has no completion; fault offsets are __get_pfnblock_flags_mask+0x44
(two records) and default_idle+0x12. Both new software probe registrations
returned EINVAL22 before any filter was installed; seven head registrations
succeeded and one /dev/kmsg overrun was reported. This does not observe the
earlier invalid unlink and does not establish a component repair.

2337 decoded all5,515,968delivered bytes in the existing bounded parallel
reader,rc0,2.232s:8785decision allocations,2546frees,21distinct freed
pointers,6849head writes,0perf loss records. Both software sample counts
are zero because registration failed. Final raw and both selected queue
trials (34files) are retained in recording-results/filtered-unlink-run-2336.
The earlier malformed new_slab unlink remains __rmqueue_pcplist+0x7f2;
its ownership cause is open. No new timed scoped result exists.

The registration source uses Python TextIO append on kprobe_events. That
opens the seq-file and seeks to its end; this frozen kernel supplies
seq_lseek, which rejects SEEK_END. The existing shell echo registration
does no seek. Replace only the observer write with os.open/os.write and
record the failing registration stage if needed. Also software predicates
must cover all three order0 migration lists, rather than only the notified
index0 head; hardware slots still observe index0 only. These are observation
coverage repairs, not allocator checks or benchmark changes.

Observer registration now uses write-only os.open/os.write without a seek.
If registration still fails, its kernel error_log tail stays in raw serial.
Software predicates cover all24order0 migration heads in the frozen2zone,
4CPU setup; the existing7/8hardware notifications remain index0 observations.
No compiled component or frozen input changes. Actual guest registration
remains to be checked; Python syntax parsing passed.

2338/trial1795897757026376232 selectedVERIFY/kvm/8GiB reference,
12GiB address-space bound,starts20:29:17UTC,20GiB available before submit.
The original recording package,untimed first arm and600s bound are unchanged.
The four actual staged shells pass sh-n and the staged observer parses.
Selected request/task path/workstream/group/memory were read back. Startup
snapshot is retained in recording-results/filtered-write-start-2338;
final raw still needs retention after completion. No timed arm is submitted.

### Filtered write diagnostic2338 and retained analysis2340

2338/trial1795897757026376232 ended20:39:18UTC, return1 at the original
600-second diagnostic bound. Its5327 serial lines contain0 completion
markers; two unnamed instruction-pointer reports precede five
queued_spin_lock_slowpath+0x68/+0x64 reports. This is not a corrected
publication or a timed arm. The complete2976864-byte delivered perf stream
is retained as172916 compressed bytes, with no collector error and an
explicit possible omitted guest tail.

2340/trial1795898546493379750 decoded all delivered bytes, return0.
There are8133 decision allocations,1029 frees of2 distinct pointers,
1077 head-write samples and0 delivered perf loss records. Both software
probe definitions registered successfully, and all16 RAW event opens
succeeded. Four notified heads acquired hardware watches; the remaining
heads and the interval before registration are uncovered.

The32 software filter updates all returned EEXIST17, yielding0 malformed
unlink and0 linked-free candidate samples. Frozen
kernel/kernel/trace/trace_events_filter.c:ftrace_profile_set_filter returns
EEXIST when event->filter already exists. The initial head==0 filter cannot
be replaced by later notification predicates. Thus absence of malformed
samples says nothing about the allocator fault. This is a named observation
defect, distinct from the unresolved allocator ownership error. All34 final
raw/queue/report files are retained under
component/recording-results/filtered-write-run-2338. Earlier invalid unlink
remains __rmqueue_pcplist+0x7f2 in new_slab; its earlier ownership cause is
not established. No new scoped latency or TPS result exists, and no image,
Native, benchmark setting, publication check or paper was changed.

The observer now opens one independently filtered event group for each new
three-head notification, on every execution CPU. Each perf descriptor gets
its filter exactly once; earlier groups remain enabled. No predicate is
replaced and no unfiltered event is enabled. The original untimed first arm,
recording component, decision-source filters and600s bound remain as before.
Actual open/filter coverage must be read from the next guest, not inferred
from this source change. This changes observation only, not the allocator,
publication path, timed cohort or frozen images.

2341/trial1795898649957766148 selected VERIFY/kvm/8GiB reference with a
12GiB address-space limit, start20:44:10UTC,17GiB host available before
submission. The selected command/request/workstream/group/memory were read back.
Four actual shell variants pass sh-n and the staged observer parses. The
original recording package, first arm and600s diagnostic remain unchanged.
Prepared seven files are retained in recording-results/independent-filters-prepare;
startup snapshots and selected trial are in independent-filters-start-2341.
Growing startup logs are not final evidence; final raw must be retained when
the job ends. Actual probe/filter coverage, invalid unlink ownership and
publication outcome remain pending. No scoped timed measurement is repeated.

### Independent filters2341 and retained analysis2345

2341 ended20:49:11UTC,return1 after300.711s. Its7292-line serial has1BUG,
2Oops and0completion markers. The fault stack includes
get_page_from_freelist+0x30c, __alloc_frozen_pages_noprof+0x108,
get_free_pages_noprof+0xd and the recording bind+0x6e8. An unnamed fault
instruction is not assigned an allocator offset without slot correspondence.

2345/trial1795899431041436293 returned0 in2.800s, decoding all10760976
stream bytes, compressed456783B, with0collector errors and3perf loss
records.19831decision allocations,13202frees of182distinct pointers and
6649head writes were delivered. Both probe definitions registered0. For the
first notified group, both software event groups opened4/4CPU descriptors
and one hardware watch registered0. Thus the previous EEXIST defect is
repaired. The guest emitted8head notifications but the observer processed
only1group before kmsg EPIPE32. No malformed unlink or linked-free candidate
was captured for that group. This does not cover the fault's other PCP heads.
All34finalraw/queue/report files are retained in
component/recording-results/independent-filters-run-2341.

### Observation route review

Repeated partial observations have not established the earlier owner error;
closed graph retention and decision retention both failed publication.
The current route depends on asynchronous head notifications and has now
missed the fault interval despite successful event registration. Continuing
to vary the retention component without a causal writer is not justified.

The next observation uses one once-filtered, all-CPU software unlink event,
active before publication and independent of head notification delivery.
It records every allocator unlink except the observer's own native threads;
the bounded parallel two-pass reader keeps abnormal prev!=head or next==node
records and histories for those pages, discarding unrelated valid samples
only from the derived report, never from the compressed raw stream.
A companion free-insertion probe records old next/prev in the frozen direct
map range, independent of a particular head address; these are candidates,
not proof of double free. Existing per-head hardware watches stay optional
additional evidence. The original untimed first arm, recording component,
600s bound and decision-callsite observations remain unchanged. No allocator
check, publication criterion, image, Native, timing setting or paper changes.

The compressed collector stops receiving at1GiB of compressed output and
records whether it reached that storage bound; its last record may be
partial. This bounds diagnostic storage, does not terminate or decide
publication, and never deletes delivered raw data. The reader now normalizes
software unlink records into the existing bounded allocator-selection path,
including self-next as malformed even when prev still equals head. Full
software unlink counts remain separate from selected abnormal/page histories.

2348/trial1795899631143725646 re-read the same2341 compressed stream using
the changed bounded reader, return0 in3.100s. The entire derived decision
report equals the previously retained2345 report field-for-field, including
all10760976decoded bytes,19831allocations,13202frees,6649hardware samples
and3loss records. This confirms retained-input compatibility;2341 did not
deliver software unlink samples and therefore cannot validate the new
software-record branch. Its real coverage remains for the next guest.
All four actual prepared shells pass sh-n and the staged observer parses.
Seven prepared files and the reader trial are retained in software-all-prepare
and software-all-reader-2348. No timed arm or repaired publication is claimed.

2349/trial1795899662940253444 selected VERIFY/kvm/8GiB reference,
12GiB address-space limit, start21:01:03UTC,22GiB host available before
submission. Selected task path/request/workstream/group/memory are read back.
It runs the original untimed first arm and recording package with the
all-head software observer, not a timed cohort or a changed repair body.
Prepared commands and startup snapshots are retained in software-all-start-2349;
final raw must be retained after completion. The companion reader's second
pass also selects preceding valid unlinks for linked-free candidate pages,
so their history is not limited to pages already identified by an invalid
unlink. Actual registrations, delivered loss and earlier ownership remain
pending. No scoped latency or TPS result exists.

## All-head software observation2349 and bounded reader2357

2349/trial1795899662940253444 ended21:11:05UTC,return1 at the original
600s diagnostic bound. All16 RAW descriptors and8 hardware head watches
registered0; both software probes opened4/4 CPUs. The5700 serial lines
contain8head notices,1166lifecycle records and0completion markers,with
no delivered BUG/Oops/RIP frame. This is an incomplete publication,not
a repaired allocator. The2619750984-byte stream is retained as179301981
compressed bytes;collector error0 and the1GiB compressed bound was not hit.

The first retained reader2352/trial1795900285913393790 failed with
MemoryError while duplicating samples into its per-page join under8GiB AS.
The broad free predicate had expanded target pages to ordinary page reuse.
Its144492110-byte intermediate report and complete trial are retained.
85412bc9e2 keeps the full raw input and all observation counts,while
restricting the derived free-candidate/page join to old links naming an
actually notified order0 head. No guest or publication behavior changes.

2357/trial1795901066822745079 returned0 in39.339s on the same raw input,
decoding all2619750984bytes. It counts9652100software unlinks,13680hardware
samples,12472decision allocations,4767decision frees of26distinct pointers,
and49240broad free observations. There are48loss records/110995lost events.
No delivered software unlink has prev!=head or next==node;none of the broad
free observations has an old link naming the24notified order0 heads.
This does not exclude a missing earlier mutation or establish a repair.
Hardware store PCs inside the kprobe trampoline are retained as addresses;
they are not assigned a Native allocator offset without correspondence.
All47finalraw/report/selected-trial files,including ordered byte-exact gzip
parts,are retained in component/recording-results/software-all-run-2349.

The all-allocation software stream did not reach completion within the
original bound. The next diagnostic uses2349's retained8zone/CPU head
addresses before asynchronous notifications to filter prev!=head directly
in the existing perf observer. It separately records free insertions whose
old links name those24heads. The actual guest notices and seed correspondence
are reported beside the result,never used to permit/refuse publication.
There are no hardware head traps in this seeded mode. Self-next with an
otherwise matching prev is outside its unlink predicate;the raw free
observations and their coverage are reported separately. No allocator,
component,benchmark command,timeout,image,Native or paper is changed.

2358/trial1795901335894513187 selected VERIFY/kvm/8GiB reference,
12GiB AS,starts21:28:58UTC with14GiB available at preflight. The original
recording package,untimed first arm and600s bound are unchanged. Four actual
shells pass sh-n and the staged observer parses. Actual filter registration,
seed correspondence,loss and earlier invalid unlink remain pending.
The earlier observed invalid new_slab unlink remains
__rmqueue_pcplist+0x7f2 through ebpfos_rule_resolve+0x3f and
ebpfos_operations_for_object+0x8c;the preceding decision-put release path
does not establish a double free. No corrected publication or new scoped
deadline,execution p99,completion-interval p99/max or TPS is claimed.

## Seeded observation2358: failure before unlink coverage

2358/trial1795901335894513187 ended21:38:13UTC,return1 after555.262s.
The6926-line serial reports __rmqueue_pcplist+0x7eb and no component
completion. Eight decision RAW descriptors opened successfully and eight
head seeds were printed. The unlink probe definition registered0, but no
unlink perf descriptor/filter completion, free probe registration, ready
marker or actual head notification was delivered. The observer had not
established the intended seeded coverage before the allocator fault.

2359/trial1795902560738011189 returned0 in0.707s on this retained input.
All3160stream bytes decode to10decision allocations,0decision frees,
0unlink samples and0loss records. Collector error is null and the1GiB
compressed bound was not reached. Zero invalid-unlink samples are a
coverage failure, not evidence that the malformed queue disappeared.
All32finalraw/report/selected-trial files are retained in
component/recording-results/seeded-invalid-run-2358.

This diagnostic again fails before the intended ownership observation;
another interpretation of its zero samples cannot identify the earlier
writer. The observed earlier invalid new_slab unlink remains
__rmqueue_pcplist+0x7f2 through rule_resolve+0x3f and
operations_for_object+0x8c. The put+0xe4/kfree+0x47 path still does not
prove a double free. No corrected component publication or new1640 scoped
metric exists. Frozen images,Native,kernel,benchmark commands and paper
remain unchanged.

## Retained mutation-reader omission and continuation2360

The original2255 text-trace reader selected unrelated malformed unlinks
only when next was null or prev was LIST_POISON2. Consequently its earlier
reports could omit the first malformed removal with a non-poison prev or
self-next, before either terminal poison appeared. This is a reader
omission; it supplies no new observation of an allocator writer by itself.

a156ed86d2 applies the same first-node interpretation already used by the
perf reader: prev differs from head, next equals node, or next is null.
The existing parallel text decoder now keeps those rows independently of
the mapping-page target set. Four small diagnostic inputs retain the
three malformed cases and omit one valid unlink. These are host reader
controls, not kernel execution or ownership proofs.

2360/trial1795902829319258857 starts21:53:50UTC,selected VERIFY/heavy,
8GiB reference and8GiB per-process address-space bound,with22GiB host
available before submission. It re-reads2255's existing688795253-byte gzip
and replaces only its derived report; original raw and previous2268 report
remain retained. No new guest or timed arm is started. The selected actual
request and control outcomes are in
component/recording-results/generic-unlink-reader-2360/selection.json.
Actual newly selected earlier removals and their histories await this
analysis. A new invalid row must be joined to its preceding mutations
before assigning an earlier owner or preparing the corrected component.

2360 returned0 in121.218s,decoding all12894409147bytes of2255.
Its241724selected rows contain exactly two malformed unlink-before events,
both CPU3:465.589171 has prev different from head and next equal to head;
465.589318 has next0 and poison prev. The first was present among earlier
selected mapping-page rows but omitted from the old invalid list. No
additional earlier malformed unlink was found in the delivered stream.
All mutation counts and2341loss markers remain unchanged. The first
prev names another page descriptor,node-aligned;four delivered mutations
for that neighbor occur on CPU0,with its successful allocation at465.585455.
This is not evidence of the writer which made CPU3's head name the root.
Full derived report,result and selected final trial are retained in
generic-unlink-reader-2360. No guest or timed command was repeated.

The earlier all-CPU write observer2334 watched only CPU3-owned heads and
faulted on CPU2. The next observer covers all four Normal-zone order0
unmovable heads,on all four execution CPUs,using all four hardware slots
per CPU. Retained seed addresses allow arming before asynchronous notices.
It omits software allocator probes and execution traps;the filtered decision
RAW sources remain. Actual registrations and seed correspondence are
reported beside the result. Other zones/migratetypes and any interval
before arming remain outside this observation. No allocator or publication
check,component body,image,Native,benchmark or paper changes.

2361/trial1795903433350542058 starts22:03:53UTC on3de126f80e,
selected VERIFY/kvm,8GiB reference and12GiB address-space bound,with19GiB
available before submission. Its actual staged four shells pass sh-n and
the staged observer parses. The original untimed first-arm commands,
recording package and600s bound are unchanged. Startup files and selected
request are retained in component/recording-results/normal-writers-start-2361;
these are not final guest evidence. Actual registration coverage,seed
correspondence,loss and writer attribution await the result.

The retained-data reader now joins each hardware sample's perf event ID to
its monitored head and owner CPU. It records writer function counts and
the first16 cross-CPU writes,retaining watched address,registers and call
chain in the compressed report. A remote writer is an observation,not by
itself a corruption finding: legitimate remote drains also need to be
distinguished by their actual mutation and locking context. This changes
only analysis of retained observations. The corrected component and1640
scoped arm remain outstanding;no new deadline,execution,interval or TPS
metric is claimed.

2361 ends22:13:55UTC at the original600s diagnostic bound,return1,
with2,077serial lines,no fault and no completion marker. All16 hardware
and8RAW registrations succeed,but there are no actual head notices or
seed-correspondence observations before termination. Its1,392,315,808-byte
stream compresses to88MiB;collector error is null and its1GiB bound is not
reached. This is an incomplete pre-publication observation,not a repaired
publication or exclusion of a foreign writer.

2362's reader exhausts its8GiB address-space bound while expanding repeated
hardware observations.380c1813e4 summarizes only the all-CPU Normal-head
mode by perf event ID,instruction and execution CPU,retaining first/last
representatives per complete-record chunk and every invalid unlink. Other
modes keep their original selection. All raw observations remain retained.
A1MiB comparison preserves all3,132write counts in9groups with18samples.
The initial control compared deliberately changed registration metadata;
the corrected comparison excludes that input field and preserves decoded
counts and byte boundaries. Both control results remain in
normal-writers-reader-2363.

2363/trial1795904243286529596 returns0 in9.863s and decodes every stream
byte:4,291,300head writes,all on the monitored head's owning CPU,plus
13,714decision allocations and0observed decision frees. There are41loss
records totaling430,638events. The writer counts are2,145,320at
__rmqueue_pcplist+0x7f2,3,224at+0x702,2,142,541at
free_frozen_page_commit+0x64 and215at free_pcppages_bulk+0xf5.
The result does not reach the publication interval being investigated.
All39final raw/report/selected-trial files and its compact result are in
normal-writers-run-2361;large compressed input is retained as ordered parts.

The next observation omits the owner's own head on each execution CPU.
Its12hardware watches still cover each of the four Normal heads from every
other CPU,while avoiding the millions of ordinary local-allocation traps
which consumed2361's interval before publication. Local writes and other
zones/migratetypes are outside this observation;actual registrations,seed
correspondence and losses remain evidence. This is an untimed observer
change,not a component or benchmark change. The earlier malformed unlink
and its ownership cause remain unresolved,and1640 scoped metrics remain
outstanding.

2364/trial1795904427384938680 starts22:20:27UTC,selected VERIFY/kvm,
8GiB reference and12GiB address-space bound,with19GiB available before
submission. Code29f04efa38 adds the foreign-only observation to the same
recording package and original untimed first-arm command;600s remains its
wall bound. The actual four staged shells pass sh-n,the staged Python
parses,and its configuration resolves four Normal seeds into12foreign
head watches,three per execution CPU. Actual registration success is not
inferred from preparation. Startup files and the selected request are
retained in foreign-writers-start-2364;final evidence remains pending.
Summarized writer reports explicitly label the first16 retained samples
as representatives rather than every intervening write. No new scoped
performance metric or corrected-component success is available.

2364 ends22:30:29UTC at the original600s bound,return1,with5,783serial
lines and0completion markers. All12hardware and8RAW opens succeed;all four
actual Normal-zone notices match their seeds. The complete3,169,352-byte
stream has0loss records and no collector error.2365 returns0 in1.377s,
decoding every byte:8,792decision allocations,2,170frees,and21hardware
samples labelled as foreign by event identity,all at__rmqueue_pcplist+0x7f2.
Inspection of every sample finds that neither preceding store address,
RSI or RDX+8,matches its configured watch address. Thus these observations
do not establish21foreign mutations or identify a corruptor. The allocator
fault at+0x7eb remains,and secondary putname/spinlock faults are retained.
All34final raw/report/trial files and compact result are in
component/recording-results/foreign-writers-run-2364. No corrected-component
publication or scoped timing result is available.

Route review: the earlier465.589171 unlink has next equal to its head but
prev equal to another page node;its immediately following unlink is poisoned.
An append of the same page twice during one buddy refill can produce exactly
that shape,but this remains a hypothesis. Existing mutation probes cover PCP
removal,free and drain,not each buddy-to-PCP tail insertion. The next sparse
observation must retain that earlier insertion boundary rather than repeat
ambiguous hardware head watches or the unchanged failed timed arm.

The sparse observer now records the Native inlined buddy-to-PCP insertion
at__rmqueue_pcplist+0x6f2,before its first list_add_tail store,and+0x702,
after all four stores. RDI is the returned page,RAX its node,R12 the head,
and RCX the old tail. The removal source records page-valued prev,null next
or poison prev,without hardware watches. This is diagnostic selection only;
it adds no allocator check or publication gate. Four staged shells pass sh-n
and the staged observer parses;actual probe registration and earlier page
ownership still require the guest result. Prepared files are retained in
component/recording-results/buddy-refill-prepare. The frozen image,Native,
component package and original untimed first-arm command remain unchanged.

The2364/2365 result paths above were staged by VERIFY and concurrently
included in VIEW commit abd1f1e282. Their observations and analysis belong to
VERIFY;VIEW's timestamp source and its validation remain VIEW's work. The
committed evidence is preserved and no history is rewritten.

2367/trial1795906082946100211 starts22:48:03UTC on974875a6d3,
selected VERIFY/kvm,8GiB reference and12GiB address-space bound. Its
selected request uses the original recording package,untimed first arm
and600s bound,with the new refill observations. The actual selected task
and request are confirmed against the queue;startup files are retained in
component/recording-results/buddy-refill-start-2367. These are preparation
and selection evidence,not final registration or execution evidence.
Static disassembly of the frozen Native confirms+0x6f2 precedes the four
list_add_tail stores and+0x702 follows them. At+0x7eb the first unlink
store has not executed yet;the previously observed malformed prev is
therefore already present at that boundary. The upstream insertion or
ownership cause still requires the retained guest observations. No
corrected component or new scoped metric is claimed.

2367 ends22:58:05UTC,return1,at the original600s bound.2370's retained
reader returns0 and decodes all54,672bytes with0loss records:124decision
allocations,0decision frees,63refill-before observations and0refill-after
or malformed-unlink observations. The5,139-line transcript retains one
__rmqueue_pcplist+0x7eb fault and0completion markers. Both refill probes
and the unlink probe have four successful opens,but the observer never
reports ready or actual head notices. Its final registration is the linked
free probe definition,without a completed event open. Full compressed raw
and queue records stay at the paths in buddy-refill-run-2367/summary.json;
only this compact summary and counts are committed.

On2026-11-29 the33compressed companion records left by that retention step
are also committed under buddy-refill-run-2367:937,853compressed bytes,
7,420,818decoded bytes,all gzip streams decode successfully. They include
the retained observations,guest scripts/serial and2367/2370queue records.
The original store data and the existing result interpretation are unchanged;
this completes record retention without another run or an ignore rule.

This identifies a recording blind spot rather than a new allocator cause:
the observer excludes its own threads even from malformed unlinks,and its
paired insertion probes become active during different registration
intervals. Sparse refill mode now includes observer threads at malformed
unlinks and both insertion boundaries,and opens the paired refill events
disabled before enabling the completed set. Sparse unlink recording stays
active during later registration. Existing other modes retain their
exclusion and activation behavior. The63pre-store observations therefore
do not demonstrate missing post-store execution or double insertion.
The earlier malformed465.589171unlink and the later poisoned unlink remain
the observed failure sequence;the responsible earlier writer is unresolved.
No component repair or new1640scoped measurement is claimed by this change.

2371/trial1795907113400579182 starts23:05:14UTC on057bbc49b1,
selected VERIFY/kvm with8GiB memory reference and12GiB address-space
bound;18GiB is available at preflight. The actual queue task resolves to
that request and the same original recording package,untimed first arm
and600s bound. Prepare returns0,all four generated shells pass sh-n,and
the staged observer parses. Selection and preparation are recorded in
refill-inclusive-start-2371/selection.json;actual event delivery and the
earlier writer remain pending. No corrected publication or scoped timing
result is inferred from preparation.

2371 returns1 after292.339s, before observer readiness or linked-free event
opening completes. Retained reader2374 returns0 in0.809s and decodes all
38,544bytes without loss:124decision allocations,0frees,0refill samples and
0malformed-unlink samples. All four unlink and both sets of four insertion
event opens succeed, but deferred insertion activation is not reached.
Four transcript RIP records name __rmqueue_pcplist+0x7eb; these can include
console/ring copies, so they are not four independent corruptions. Stop
snapshots capture three idle CPUs and one serial writer, not the earlier
writer. Full compressed raw and selected trials remain outside this
repository at the paths in refill-inclusive-run-2371/summary.json. This
observation supplies no causal repair or new scoped metric.

The unfinished two-source draft is completed as one component through the
existing producer. Both units compile in parallel and their entries bind
together. Its rule unit retains decisions through guest shutdown, including
the operations_for_object release path, and holds mmap_lock across bind and
the following lease transfer. Its paired ptview bind body leaves that lock
to its sole kernel caller; copy_table/map_page/free_mapping remain inline
and mapping graphs and acquired mm leases remain retained. A repository
call-site search finds no other kernel caller of ebpfos_ptview_bind.
This closes a source-level unlock-before-lease-transfer interval and covers
the decision release outside the earlier ptview-only component. Neither
defect is established as the cause of the malformed PCP unlink. The next
qualification must establish actual publication and helper coverage before
the original scoped timed arm is attempted. No allocator predicate, verifier
gate, benchmark setting, image or Native change is introduced.

Producer2380 completes0 in19.199s on400d270b1a, selected VERIFY/heavy
with8GiB reference and12GiB address-space bound. Its one package contains
five trusted roots: ptview bind/mm_free/mm_retain and rule decision_put/
bind_view. All five selected load IR files have0declarations of the old
copy_table/map_page/free_mapping helpers. Preparation of the original
forty-arm scoped command returns0, with four launch variants passing sh-n,
global bootstrap readiness before the nested publishers and a background
owner retained through shutdown. The independent normal/site dry-run has
ten requests and0missing inputs. Actual publication, scoped completion and
the cause of the earlier invalid unlink remain unestablished by production.

2381/trial1795908094467141845 starts23:21:35UTC onf34fa38c67,
selected VERIFY/kvm with8GiB reference and12GiB address-space bound;
25GiB is available at preflight. It runs the original1640 forty-arm sequence
with the changed repair package and a new output name; the authorized
quiet-lock removal remains. Its first planned arm supplies the actual
publication qualification, without an extra pilot repeating that arm.
All14generated shell files pass sh-n. Independent normal/site replay2382/
trial1795908095401938320 starts23:21:36UTC,also VERIFY/kvm/8GiB with12GiB
address-space bound; it is not a publication dependency. Actual selected
commands and requests are resolved from queue tasks. Selection evidence
is in two-unit-scoped-start-2381/selection.json. Both outcomes are pending;
no executed repair, earlier-writer attribution or new scoped metric is
claimed from the selected jobs.

2381 ends23:32:39UTC,return1/664.423s. Only the first planned arm is
attempted; no arm completes. Its351-byte,11-line serial has no loader
progress, fault or completion marker and no final bootstrap/publication
receipt is exported. This does not establish whether the repair ran,
whether a lock stalled or whether the earlier allocator fault recurred.
Do not repeat this unchanged timed arm. A bounded untimed stopped-CPU
snapshot is needed to identify the silent phase before another source fix.

2382 ends23:31:49UTC,outer return0/613.754s but inner guest return1.
Its951-byte,26-line serial has eight load starts and seven terminal object
progress records. Retained mm_retain/decision_put and original mm_retain
record rc0; retained bind/mm_free/rule_bind_view and original mm_free record
rc-13. All ten final normal records and submitted-input logs are missing;
the collected normal results are incomplete and site results open. Progress
rc values are preserved separately, without inventing full verifier verdicts
or rejection causes. The grouped five-function IDs also expose an ambiguity
in the report's original-version lookup, which must match function as well
as group/image. Neither observation controls trusted publication. Full raw
and reports remain outside Git; two-unit-run-2381/summary.json holds the
compact result. No new deadline, p99, interval or TPS measurement exists.

The existing untimed observer now supports one scheduled CPU/stack snapshot
after the first serial output, without lifecycle software probes or hardware
write/execute breakpoints. It uses the same stopped-CPU reader as the prior
fault-triggered observation, and cancels the scheduled snapshot on shutdown.
This addresses2381's missing silent-phase observation, not an allocator
correction or a performance run. The original first-arm command, component,
guest settings and600s wall bound remain;120s after first serial is the
diagnostic snapshot point. No timing claim will be taken from that guest.

The standalone site reporter now joins a grouped version by function as
well as version/image for both baseline selection and retained replay.
Previously the five functions sharing one version ID produced five matching
originals, and replay selection could overwrite sibling records. The
existing grouped-replay control is extended to retain the sibling and
select each exact function; no new test case or publication condition is
added. This report correction does not supply missing2382verifier captures.

2386/trial1795909070565261215 runs the existing host control module on
b28452955a, VERIFY/heavy/4GiB reference with8GiB address-space bound,
return0/2.236s and144controls passed. Re-reading2382produces ten site-open
rows with0group-matching ambiguities; the verifier captures remain missing.
This is a host report control, not kernel execution evidence.

Untimed2385/trial1795909069526447366 starts23:37:50UTC onb28452955a,
selected VERIFY/kvm/8GiB reference with12GiB address-space bound and16GiB
available at preflight. The existing memory guard may delay actual guest
launch. Preparation returns0, four staged shells pass sh-n and two short
host controls cover one-shot delivery and shutdown cancellation. The
snapshot is scheduled120s after first serial, with no lifecycle probes;
the original first-arm command, current component and600s wall bound stay.
Actual snapshot delivery and silent-phase attribution remain pending.
Selection and host-control summaries are compact files in recording-results;
all guest logs, stacks and queue evidence remain in their original raw paths.

2385 ends23:47:51UTC,return1/601.005s at its original600s wall bound.
Its319-byte,10-line serial has0loader-progress/fault/completion records.
The scheduled snapshot actually delivers four CPU records,0observer errors
and0frame-pointer frames, with all four instruction pointers at frozen
Native default_idle+0x12. The13,667-byte original snapshot and register map
remain in raw. This does not identify a waiting publisher, a lock cycle or
the earlier allocator writer. Inactive-task saved stacks were not observed;
that is the next missing observation, without repeating the timed arm or
adding allocator checks. No corrected-publication or performance claim is
supported by these idle CPU records. Summary: silent-bootstrap-run-2385.

The same stopped-CPU observer now also walks the process-leader list and
reads saved switch frames/stacks. Offsets come from the frozen Native BTF:
task_struct.tasks904, thread2376, thread_struct.sp24 and saved frame bp40/
return48; task_struct is2560bytes. It uses the existing bpftool/BTF reader,
not offsets from the live source checkout. Up to512leader records and their
16KiB stacks are retained in compressed raw, including raw memory on which
later frame interpretation depends. This does not enumerate every thread
in a group, and a running task's saved SP may be stale. It adds no guest
instruction, software probe, breakpoint, publication condition or timing run.
The next untimed observation addresses the specific missing inactive-task
evidence in2385; four idle CPU records alone cannot choose a source fix.

2387/trial1795909910143607574 starts23:51:50UTC on405116d8cf,
selected VERIFY/kvm/8GiB reference with12GiB address-space bound and19GiB
available at preflight. Preparation returns0 and four staged shells pass
sh-n. The running observer writes the actual Native BTF layout before the
guest: task bytes2560, switch-frame bytes56 and the offsets above. This
does not yet establish task traversal or saved-stack delivery. The same
component, original untimed first-arm command,120s scheduled snapshot and
600s wall bound remain. Actual phase/cause attribution is pending; no new
scoped metrics or corrected-publication success is claimed. Selection:
silent-tasks-start-2387/selection.json; full raw remains in the store.

2387 ends23:52:38UTC,return1/47.515s. The pin_vcpus callback times out
in the QMP qmp_capabilities handshake. Its264-byte,8-line serial has no
Linux version, allocator fault or completion record. Neither page-writes
nor saved-task stacks are produced; the successful BTF layout preparation
does not establish guest observation. Peak observed PSS is407,713,792bytes,
without budget excess. Full compressed serial and queue evidence stay in
the store; compact result: silent-tasks-run-2387/summary.json. This is a
named pre-publication startup failure, not evidence about the earlier
allocator defect or the silent phase of2381. Continue the incomplete
untimed saved-task diagnosis with unchanged component/commands/settings
and120s snapshot/600s wall bounds, preserving this failed attempt. No
scoped timed arm is repeated, and no new performance metric is available.

2388/trial1795910128965953586 starts23:55:29UTC on c06b9f06f5,
selected VERIFY/kvm/8GiB reference with12GiB address-space bound and24GiB
available at preflight. The actual selected command resolves to this trial's
request; preparation returns0 and all four generated shells pass sh-n.
Only the output path changes from2387, preserving that startup failure.
The component, original untimed first-arm command,120s snapshot and600s
wall bounds remain. Boot, task-stack delivery and source attribution are
pending; no corrected-publication or performance claim follows from the
queue selection. Compact selection: silent-tasks-qmp-start-2388/selection.json.

2388 ends2026-11-29 00:05:30UTC,return1/601.040s. Its scheduled
snapshot traverses61process leaders and returns to init_task without
reaching the512bound. Two user tasks sleep in the saved frame chain
__schedule+0x654 / schedule+0x50 / rwsem_down_write_slowpath+0x253.
Both saved stacks also contain Native down_write+0x2e,
ebpfos_ptview_bind+0x3d and task_rule_resolve+0x94; these deeper words
are candidates rather than a complete unwind. The327-byte,18-line serial
has no fault or completion marker. Full compressed task stacks, register
snapshot and queue evidence remain in the store; compact summary:
silent-tasks-qmp-run-2388/summary.json.

The actual produced rule_bind_view load.bc retains external .ksyms
declarations for ebpfos_ptview_bind and ebpfos_ptview_mm_retain beside
its own down_write call. The frozen Native bind takes mmap_lock itself.
Thus the caller's added outer lock can recursively acquire the same
nonrecursive rwsem: publishing the five roots together did not make the
compiled caller use the corrected lockless bind. This is a concrete
component call-closure defect consistent with the blocked tasks, not an
identification of the older PCP writer. The repair must package proposed
callees into their proposed callers through the existing provider importer;
separate publication roots alone do not close these Native boundaries.
No timed arm is repeated before correcting this named bug; no performance
or successful allocator-repair result is established.

The existing component producer now lowers both source units in parallel,
supplies all proposed bodies through its existing provider importer and
removes proposed callees from that component's Native call boundary. The
2390emitted rule_bind_view object contains ptview_bind(4,208bytes) and
mm_retain(8bytes) as definitions, retaining Native down_write/up_write for
the caller's single lock pair. The separate publication flags remain those
of the original Native entries. Producer2389 first exposed a table-only
plan from conflating those flags with the import boundary;120ab3a3c3
corrects this before any guest publication. No new checker, gate or runtime
predicate is introduced.

2389/trial1795910938569324823 returns0/11.897s and2390/trial
1795911035296357135 returns0/3.813s, with observed peak PSS881,421,312
and351,585,280bytes. The one shared output is replaced in place and now
holds five trusted text roots. Original1640scope-order dry-run returns0
for40arms; all14generated shells pass sh-n. Normal/site dry-run plans10
original/corrected requests with no missing input. These are producer and
preparation results, not executed repair or performance evidence. The next
scoped attempt continues after the named cross-unit Native-call bug; original
commands, workload placement, timing settings and bounds remain. Full raw
stays outside Git; compact result: linked-producer-2389-2390/summary.json.

2391/trial1795911103353519601 starts00:11:44UTC on e7ebb86367,
selected VERIFY/kvm/8GiB reference with12GiB address-space bound and23GiB
available at preflight. Its actual command is the original1640scoped set
with the corrected component and fresh20261129-verify-ros2-scopes-linked
output. The global trusted bootstrap still owns all five roots through
guest shutdown, before map-create and the scoped loop publishers. No
observation probe, quiet-host lock, setting or image changes. Independent
normal/site2392/trial1795911104346469960 is queued with the same resource
declaration and no success dependency on2391. Both selected queue commands
name their exact retained requests. Actual publication, completed arms and
performance remain pending. Selection: linked-scoped-start-2391/selection.json.

2391 ends00:19:02UTC,return1/438.407s. The first planned arm reaches
1,020JIT-definition records and the loop's514entry publication
(528,352,011ns), then faults at Native __rmqueue_pcplist+0x7eb.
The fault stack now explicitly contains compiled ptview_bind+0x2a6 and
compiled rule_bind_view+0x154 through task_rule_resolve+0x94. This is actual
execution of the corrected component call closure beyond the recursive
Native-bind lock defect. It does not repair the older PCP corruption:
the allocation still unlinks a poisoned node. The236,783-byte,3,839-line
serial has no completion, and no final bootstrap receipt is exported.
Two RIP records are not two independent corruptions. Peak observed PSS
is1,839,263,744bytes without budget excess. No timed arm completes, and no
deadline/p99/interval/TPS result exists. Full compressed raw stays in the
store; compact result: linked-scoped-run-2391/summary.json. Do not repeat
this unchanged timed arm. Independent2392normal/site reporting continues.

The retained2371observer opened both refill boundaries but deferred their
activation until an unrelated linked-free probe finished registering. That
later registration did not complete before the fault, leaving zero refill
samples despite the paired descriptors already existing. Refill mode now
enables the pair immediately after both boundaries are prepared, before
linked-free registration allocates its rings. This changes observation
coverage only. The next untimed first-arm diagnostic uses the actual
current corrected component from2390, with existing sparse malformed-unlink
and refill probes; it does not repeat the failed timing arm or rebuild an
image. All remaining publication/lifetime and allocator claims still require
actual results.

2393/trial1795911806080167681 ends00:28:32UTC,return1/305.502s,
with4,215serial lines,0completion markers and four transcript RIP records
at__rmqueue_pcplist+0x7eb. These records may include console/ring duplicates.
Both refill boundaries and the sparse unlink source open on all four CPUs;
linked-free registration still does not finish and global ready is absent.
Unlike2371, the corrected activation point delivers1,023before and945after
refill records.2395/trial1795912148864768081 returns0/0.706s and decodes
all420,976stream bytes with0loss records,19decision allocations,0frees
and0delivered malformed unlinks. The compressed collector has no error
and does not reach its1GiB bound. Zero delivered malformed events is not
absence at the fault: records may remain in the guest perf rings when the
collectors stop running. That undelivered-tail possibility needs direct
observation before attributing the missing fault sample. No allocator repair
or new scoped performance metric is established. Full raw remains outside
Git; compact result:linked-refill-run-2393/summary.json.

Independent2392/trial1795911104346469960 ends00:28:33UTC,outer0
but retained inner guest1 after620.783s. The27-line,986-byte failed-load
transcript and absent final captures leave all ten normal results incomplete
and all ten site reports open. Existing collect/review consume that retained
run without a new guest. These incomplete reports never decide trusted
publication. Peak observed PSS is6,469,108,736bytes for2392,
1,886,376,960bytes for2393 and46,541,824bytes for2395. Frozen images,
Native, kernel, original timing settings and paper remain unchanged.

To observe a possible undelivered perf tail, the existing guest observer now
reports each mmap address and its process PID with the normal perf registration.
At the existing fault-triggered stop, the same RSP observer finds that process's
mm from Native BTF and walks its page tables to read the rings. It retains each
complete ring, head/tail and errors in compressed raw, plus the readable pending
interval. It changes no guest head/tail, allocator operation or publication.
The existing parallel decoder accepts that separate tail input; its report
explicitly does not add counts to the exported stream, since a collector can
send bytes just before updating its tail. No breakpoint or timing observation
is added. Actual stopped-ring reads and any missing fault sample still require
KVM evidence; this is an observation extension, not a repaired allocator.

2403/trial1795912475975600459 ends00:43:44UTC,return1/547.150s.
The4,327-line,312,351-byte transcript has0completion markers, two RIP
records at__get_pfnblock_flags_mask+0x44 and one atdefault_idle+0x12.
The stopped snapshot has CPU0 in serial output and three idle CPUs. Its
PID-only ring lookup traverses72process leaders and finds no owner for the
reported PID78. All20rings fail before a page-table read, with0pending
bytes recovered. This does not distinguish a PID-space mismatch from an
exited or unlinked observer, and does not identify the earlier corruptor.
No tail analysis is run on the empty artifact.

2409/trial1795913087909642565 returns0/0.731s and decodes all785,672
exported bytes with0loss records:42decision allocations,0frees and1,534
each refill-before/after observations,0delivered malformed unlink samples.
The collector has no error and does not reach its compressed bound. No
allocator repair or new scoped result is established. Full raw, failed ring
records and queue evidence stay in the store; compact result is
stopped-rings-run-2403/summary.json. The next observation must retain the
actual task identities and use an explicitly named observer process to
resolve its mm, rather than interpret an absent PID as empty ring evidence.

The observer now names its own userspace process ptview-perf and reports the
name-setting result alongside its PID. The stopped reader matches that name
against task_struct.comm, retaining the actual task pointer, kernel PID and
mm, plus a compressed list of traversed task identities. Missing ownership
gets an explicit observation error. This distinguishes the two PID views
if a live named task is found; it does not assert that2403 used a PID namespace
or that its observer was alive. Perf mmap now uses MAP_POPULATE so a complete
ring read does not depend on which data pages a userspace collector has already
faulted in. The existing fault trigger, component, untimed workload and bound
remain. These changes affect only the observation process, not allocator or
publication behavior; actual ownership and page-table reads require a new
untimed KVM result.

2412/trial1795913389361476878 selects that focused observation at
00:49:50UTC, VERIFY/kvm,8GiB memory reference and12GiB address-space bound,
with25GiB available before submission. Existing prepare returns0; all four
actual shells pass sh-n and the staged observer parses with its named owner
and MAP_POPULATE present. The selected queue command names the exact request;
workstream, group and memory match. It uses the same2390five-root package, original
untimed first Native/workloads arm and600s bound, with a fresh raw destination
20261129-verify-ptview-named-rings. No timed arm is repeated. Actual owner,
ring reads, pending unlink samples and earlier corruptor remain unresolved.
Selection is retained in named-rings-start-2412/selection.json; full compressed
raw stays outside Git. The historical malformed new_slab unlink at
__rmqueue_pcplist+0x7f2 remains the earliest identified invalid operation,
followed by the poisoned-node unlink at+0x7eb. No new scoped metrics exist.

2412 ends00:58:41UTC,return1/531.613s. The4,364-line,316,380-byte
transcript retains four __rmqueue_pcplist+0x7eb RIP records, which may include
console/ring duplicates, and0completion markers. The observer successfully
names PID79 ptview-perf but then exits with ValueError: ioctl string arg too
long while installing the linked-free expression through fcntl.ioctl's
immutable byte-string argument. That happens after20rings register and before
global ready. The stopped walk returns to init after73process leaders with
no named owner; all20ring reads fail and no pending bytes are recovered.
This concrete observer exit explains the absent owner in this run without
requiring a PID-space explanation; it does not establish2403's exit cause.

2413/trial1795913975387419250 is the retained-data reader,return0/0.713s.
Its actual queue command matches the retained VERIFY/heavy4GiB request.
It decodes all98,728exported bytes with0loss records,229decision allocations,
0frees and46each refill-before/after records,0malformed unlinks. The collector
reports no error or compressed-bound exhaustion. Zero samples after observer
exit do not establish a repaired allocator. No empty-tail analysis runs.
Peak PSS is1,921,661,952bytes for2412 and56,056,832bytes for2413.
Full raw remains in the store; compact result is named-rings-run-2412/summary.json.
The next observation must pass the existing filter's complete buffer through
the ioctl mutable-buffer API so Python's immutable-string limit cannot stop
the collector. Frozen images, Native, kernel, benchmark settings and paper
stay unchanged; no timed arm is repeated and no allocator repair is claimed.

The existing observer now gives PERF_EVENT_IOC_SET_FILTER a mutable bytearray
and mutate_flag=True. This passes the complete original expression, including
its terminating zero, through Python's mutable-buffer ioctl API. The kernel
still parses the same expression and returns its own errno. No filter is
shortened, replaced or added, and no allocator or publication path changes.
The focused KVM continuation must establish that linked-free registration
finishes and the observer remains available for the existing fault snapshot;
source syntax alone establishes neither result.

2414/trial1795914079564449917 selects that focused continuation at
01:01:20UTC, VERIFY/kvm8GiB reference,12GiB address-space bound and25GiB
available before submission. Existing prepare returns0, four actual shells
pass sh-n and the staged observer parses with its mutable filter argument.
The exact selected request, workstream, group and memory were read back. Same2390
component, original untimed first arm, seeds and600s bound remain; only the
observer's named defect and raw destination change. Actual registration,
process survival, stopped-ring reads and earlier writer remain pending.
Compact selection is filter-buffer-start-2414/selection.json. No timing cohort
is repeated and no allocator repair or new scoped metric is established.

2414 ends01:11:22UTC,return1/601.834s at the original600s diagnostic
bound. All24RAWrings, including all four linked-free rings, register and
global ready appears. No ioctl string-length exception recurs. The4,462-line,
331,217-byte transcript has0completion markers and RIP records at
___slab_alloc+0xec(3), __tlb_remove_folio_pages_size+0x6f(1) and
alloc_from_pcs+0x12(1); counts may include console/ring duplicates. The
existing fault/stall snapshot captures four CPUs, then fails with KeyError
'pgd' before ring reads. Frozen Native BTF mm_struct nests pgd inside an
anonymous struct at byte104; the direct-member reader retains only the
anonymous container and flexible_array. This identifies a host observation
layout defect, not a guest allocator repair. No pending ring bytes are read.

The collector retains2,314,528,808exported bytes as about122MiB gzip,
without error or compressed-bound exhaustion. Retained reader2418/
trial1795914718116108495 is selected VERIFY/heavy8GiB,12GiB address-space
bound; its actual queue command matches the request and it is queued at
selection. No decoded count or causal result is claimed before it finishes.
Peak guest-job PSS is1,972,744,192bytes. Full compressed raw stays in the
store; compact terminal result is filter-buffer-run-2414/summary.json.

The existing snapshot reader now expands anonymous BTF members recursively,
adding each container's byte offset, when building its selected Native type
layouts. It reuses the same Native BTF dump and task/mm reader. This makes
the actual mm_struct.pgd available at byte104 instead of assuming it is a
direct member. It changes no guest operation or publication predicate.
Actual stopped-ring reads still require the focused KVM continuation.

The first long-lived observer also makes the old decoder's retention of every
normal refill payload unsuitable:2414exports2.31GB of events. Extend the
existing two-pass reader to count every trace kind in the first pass, retain
decision boundaries and malformed unlink/head-linked free candidates, and
recover refill histories only for selected pages in the second pass. A
refill whose new node is already the old first/tail/predecessor, or whose
completed insertion does not leave that node at the tail, also selects its
page for history recovery. These are diagnostic selections over retained
data, not guest checks. All underlying samples remain in the original gzip.
The existing count fields still refer to the complete delivered stream.
A short read-only inspection of2412's98,728-byte input retains its original
229decision allocations and46each refill boundaries while retaining only
the229decision payloads and selecting0pages. This is a host parser control,
not KVM or a root-cause result. The queued2418large retained read remains
the actual focused execution for the larger input.

2421/trial1795914956032694391 selects the corrected anonymous-member
snapshot at01:15:56UTC, VERIFY/kvm8GiB reference,12GiB address-space bound,
15GiB available before submission. Existing prepare returns0, all four
actual shells pass sh-n and the staged guest observer parses. Instantiating
the existing reader on actual Native BTF produces pgd104, task PID1104 and
comm1568byte offsets. This is host layout evidence, not a successful ring
read. Actual selected request, workstream, group and memory match. Same2390package,
original untimed first arm, seeds and600s bound remain; no timed arm repeats.
Selection is anonymous-pgd-start-2421/selection.json. Independent retained
reader2418 starts01:15:44UTC and is still running at selection; its result
does not gate publication. Earlier writer and new scoped metrics remain open.

2418 finishes01:16:36UTC,return0/52.345s with peak PSS402,426,880bytes.
It decodes all2,314,528,808exported bytes:18,512decision allocations,0frees,
4,165,293refill-before and4,104,018refill-after records,7,285loss records.
The bounded reader selects one page and697refill histories without retaining
millions of ordinary payloads. It captures one actual malformed first-node
unlink on CPU3 at __rmqueue_pcplist+0x7eb: prev names another page's list
node instead of the head; next names a different page node. Its retained
kernel call chain is new_slab+0x8f → ___slab_alloc+0x183 →
kmem_cache_alloc_noprof+0x18 → do_getname+0x29 → do_sys_openat2+0x3e.
This directly observes an earlier invalid allocator operation without the
later root-copy allocation, but does not name its corrupting writer.

The same page has348delivered refill-before and349refill-after records;
none has the selected anomalous insertion shapes. Its last delivered pair
on the faulting head is7,437,528.063/7,437,525.773us before the invalid
unlink: before-node differs from first/tail/predecessor and after-node is
the tail. This only locates a normal earlier insertion. The7,285loss records
and absent ordinary removal/free/drain observations leave the intervening
ownership unresolved. That page has0matches in the decision-only allocation
and free source, which is not an all-page ownership trace. Full raw remains
in the store; updated compact result is filter-buffer-run-2414/summary.json.
No allocator repair, corrected publication or new1640scoped metric follows
from this retained read.2421continues independently with the corrected pgd
layout so the existing fault snapshot can attempt the undelivered ring tail.


The next mechanism step targets the observed stale-head propagation directly.
In retained2255, the465.589171 first-node unlink already has next=head and
prev!=head; its after record leaves first=node, and465.589318 selects that
same now-poisoned node. A head-directed first removal uses the caller's list
head as the predecessor instead of reloading page->pcp_list.prev. It keeps
refill, count, bad-page retry and poison operations unchanged. On a valid
list these are the same stores as list_del; on the observed bad-backlink
shape they update the actual head rather than leaving the returned page
reachable. This adds no validation branch or publication condition.
The original corrupting write remains unidentified. This is a focused
repair of a demonstrated propagation mechanism, not a claim to have found
that writer or to make arbitrary corrupted lists usable. The existing
single-component producer includes __rmqueue_pcplist alongside the five
retained mapping/decision roots; frozen Native and images remain unchanged.
Actual compiled publication and the original scoped arm must establish
whether this removes the case3 blocker before any new metric is reported.


2421 ends01:25:58UTC,return1/601.678s at the original600s bound during
loop-package loading, with1,295serial lines and0completion/fault records.
All24RAWrings and ready appear, but no fault/stall trigger starts a snapshot;
this run therefore does not validate stopped-ring reads after the pgd fix.
Reader2427 fails before reading because its invocation omitted required
metadata arguments; corrected2428 reads the same retained input and ends0
in2.536s. All204,369,368bytes decode:2,015decision allocations,0frees,
361,714/355,802refill boundaries,606loss records,0invalid unlinks. Neither
zero samples nor the diagnostic timeout establishes repair. Full compressed
raw stays in the store; compact result is anonymous-pgd-run-2421/summary.json.
The route now tests the concrete head-directed removal described above
instead of starting another unchanged observation replay.


Producer2432/trial1795916407162693116 ends01:40:43UTC,return0/28.994s,
selected VERIFY/heavy8GiB with12GiB address-space limit. All six bound roots
retain text_target=true and all six package rows are trusted, including
__rmqueue_pcplist. The allocator's ordinary-list behavior retains the same
refill/count/retry/poison operations; __list_del writes next->prev and
head->next using the supplied head. The separately retained2272 self-next
shape is outside this repair, and the original bad writer remains open.
The original scoped command dry-run prepares40plans/four image-scope
previews;14actual staged shells pass sh-n. Bootstrap keep_published=true
covers the whole guest lifetime. This is object/preparation evidence only,
not executed repair or any new scoped metric. Full producer artifacts and
raw remain in the persistent store; compact result is head-unlink-producer-
2432/summary.json. The original scoped set is the next KVM execution after
this named mechanism change; no unchanged failed arm is replayed. Independent
ordinary/site requests include the same six roots and never gate trusted
publication.


2435/trial1795916559540395500 selects the original40-arm scoped command
with the head-directed repair, VERIFY/kvm8GiB reference/12GiB address-space
limit,18GiB available before submission. Only the named component and raw
run destination differ from2391;40plan/four-preview/14shell dry-run passes.
2436/trial1795916564009840019 independently replays ordinary/site results
for all six original/candidate roots, never as a publication gate. The
actual selected requests, workstream, group, memory and command were read back.
Selection is head-unlink-scoped-start-2435/selection.json. Neither job's
startup establishes successful publication, allocator repair, deadline,
p99, completion interval or TPS. The package stays unchanged while these
jobs use it; complete compressed raw remains outside Git in the store.


Current cause statement,2026-11-29 after the maintainer's01:50 message:
The retained traces establish an already-invalid PCP list before the failing
root/table allocation, and a concrete stale-head propagation at the first
removal. In2255, prev!=head with next=head causes list_del to update another
predecessor, leave head->next on the returned page, and let the following
allocation select its poisoned node.2272 additionally retains next=node
and a new_slab unlink through rule_resolve/operations_for_object; neighboring
decision-put/kfree activity does not establish a decision double free or
identify the original corrupting write.2414 retains another malformed
first removal, but its last delivered normal refill is7.44s earlier with
loss and incomplete ownership observations. These are the demonstrated
cause boundary and missing evidence; no broader ownership claim follows.

The current2435 run changes the component against2391 by adding the
head-directed __rmqueue_pcplist root produced in2432. It targets2255's
stale-head propagation and leaves2272's self-next shape unresolved. Its
existing dry-run completed before submission:40plans/four previews and
14shell parses. This is a repair attempt rather than another unchanged
publication-observation boot. A failed2435 must retain its actual outcome;
no unchanged failing publication or timing arm is repeated. Further guest
work requires a named component repair and its existing host preparation,
as instructed by the maintainer. No further observation replay is queued.

2435 ends01:50:33UTC,return1/469.697s,peakPSS1,843,616,768B without
exceeding its declared8GiB reference. The first00-native-workloads arm
reports514linked loop entries and233.016618ms publication, then panics in
__get_pfnblock_flags_mask+0x44 through free_pcppages_bulk+0xe2,
free_frozen_page_commit+0x1e3, __free_frozen_pages+0x1bd and
tlb_remove_table_rcu+0x6f in RCU softirq. The interrupted task is in
may_open+0x1a. These RIP records include the interrupt's saved context;
they do not establish multiple independent faults. The243,227B/3,887-line
compressed serial transcript has no realtime-start/end or completion marker.
No execution deadline, execution p99, completion interval or TPS is available.
Bootstrap output/final receipts were not exported; its six producer tiers
therefore remain preparation evidence, not a recovered six-root load verdict.
The head-directed change has not removed the blocker. This is a failed
repair attempt, not a retained performance result, and the unchanged arm
will not be replayed. The new fault identifies PCP draining of an RCU-freed
table page as the next source/call-boundary investigation; it does not by
itself identify the initial corrupting write. Full raw/selected queue evidence
stays in the store and the compact summary is head-unlink-scoped-run-2435.

2436/trial1795916564009840019 ends02:00:57UTC. The outer ordinary/site
replay returns0, but its loader guest is incomplete after only1,146serial
bytes/31lines, without an init marker or the verifier capture.
All12original/candidate program verdicts remain incomplete and all12site
reports open. This is neither acceptance nor rejection of any body. The
full raw and selected queue evidence remain in the store; compact outcome
is head-unlink-sites-run-2436/summary.json. These diagnostics never gate
trusted publication and are not replayed merely to fill the table.

The retained2435 fault now has a concrete cross-list identity. Frozen Native
ELF symbol pgd_list is at0xffffffff8201ee10. At the fault R12 equals that
address and RBP equals0xffffffff8201ee08, exactly the drain's selected
list_last_entry node minus8. Native free_pcppages_bulk+0xc4 loads the tail
node, +0xc7 subtracts8, and +0xe2 calls __get_pfnblock_flags_mask after
page_to_pfn. Thus the non-page descriptor is pgd_list minus8, not another
PCP head or evidence that the RCU callback's input was itself invalid.
Native pgd_alloc+0x155..0x16b inserts page descriptors in pgd_list;
pgd_free+0x58..0x7c removes and poisons that same node before freeing its
page. Source struct ptdesc.pt_list and struct page.pcp_list overlay at8.
This names the competing page-directory membership implicated by this
fault. It does not establish which page crossed ownership, an omitted PGD
destructor, or the original corrupting store; those require causal evidence.

The retained2255 derived report was inspected without another guest or
full trace replay. Its first malformed unlink's predecessor page has a
normal CPU0 free-before/free-after at465.579544/465.579545 and normal
CPU0 unlink-before/unlink-after at465.585455/465.585457. CPU3 then observes
that node as the wrong predecessor at465.589171. No page trace event for
that predecessor was delivered;2,341loss markers remain. The first1MiB of
the underlying text capture also confirms that ordinary PCP probes have
no adjacent stack records, so adding a reader pass cannot recover their
missing callchains. These observations do not establish a cross-CPU double
free or name a writer. No new observation guest, unchanged timed arm,
allocator workaround or speculative PGD-retention component is submitted.
The outstanding implementation work is the ownership/call-boundary defect
behind the observed PGD/PCP list collision. The earlier invalid
new_slab unlink remains __rmqueue_pcplist+0x7f2 (after its invalid link
mutation at+0x7eb); no corrected publication or new scoped metric exists.

## Callback-slot data-page alias identified, 2026-11-29

The frozen Native symbol table places x86_topology at0xffffffff8201e0e0
and pgd_list at0xffffffff8201ee10: both occupy page0xffffffff8201e000.
The retained loop candidate binds cpu_smt_flags, tl_pkg_mask, tl_smt_mask
and x86_sched_itmt_flags through x86_topology. This is the actual candidate's
operations_bindings, not a hypothetical table. The source path is
bpf_operations_visit_changes -> ebpfos_ptview_pointer_change -> collect_change
-> ebpfos_ptview_prepare. Its old pointer_change visits the data-slot address,
and prepare copies and privately maps the entire containing physical page.
Thus the selected mm also acquires a snapshot of pgd_list and other unrelated
mutable globals on that page. Page descriptors and their pt_list/pcp_list
storage remain shared. The same descriptor can be inserted through one
snapshot head and removed through another. A stale head can consequently
lead into a descriptor later on PCP, matching2435's observed pgd_list
cross-list identity. The source establishes this aliasing defect; there is
not yet an execution trace of the first divergent-head insertion/removal.

The concrete intervening operations are pgd_free's pgd_dtor/list_del and
pgd_alloc's pgd_ctor/list_add. With split physical heads at the same virtual
address, the destructor updates only the head selected by its current CR3;
another snapshot can still name the returned descriptor. A later constructor
in that snapshot writes next->prev through the stale first descriptor,
including after its storage has become a PCP node. This explains how a PGD
membership write can corrupt the shared PCP backlink without a second
decision free. These are source-derived causal operations, not claimed
observations of the missing first writer. The earliest retained malformed
PCP removal remains the explicitly named __rmqueue_pcplist offsets above.

The corrected pointer_change reads the original callback from its shared
slot, obtains its existing ptview entry location, and asks the same visitor
to bind that text entry to the proposed callback. It reuses entry_native_jump
from entry_slot_instruction.h, exactly as task_view_prepare already does.
The slot and its whole data page stay physically shared. This covers every
operation callback automatically, including all four x86_topology members;
there is no table-name exception, added predicate, runtime dispatch check,
allocator tuning or image change. Existing operation/program ownership and
the bootstrap's guest-lifetime holder remain. The prior six component roots
are unchanged; pointer_change is the sole additional publication root.

The existing producer preserves the definition preamble so the replacement
can include this existing source-local encoder header under the same build
recipe. Its seven-root command passes dry-run and the owned diff is clean.
Actual emitted body, trusted publication and original scoped execution are
still required. No new measurement or repair-success claim follows from this
source finding, and the previous failed2435 arm is not counted as a result.

Producer2450/trial1795919222686343857 fails in9.217s at the frontend:
the encoder header precedes the source's normal linux/types.h and therefore
lacks bool/true/false (8errors). The replacement now includes linux/types.h
first, matching the existing encoder's caller prerequisites. No guest ran
and no partial producer state is treated as the corrected component.

Producer2451/trial1795919303187264229 ends02:28:37UTC,return0/13.717s,
peakPSS506,960,896B. All seven bound roots retain text_target=true and the
package lists all seven as trusted. The actual pointer-change object is
24BPF instructions: two pointer loads, five-byte E9/rel32 encoding, then
the existing visitor with callback address and size5. Native's matching
ebpfos_ptview_entry is mov-rdi-to-rax/ret, so its inlining to the original
callback address is consistent with the frozen image. The source/pipeline
finding and actual emitted repair are retained in callback-text-producer-
2451/summary.json. The same original40-arm command is dry-prepared again
against this actual seven-root package: four previews and14shells parse
successfully. Independent ordinary/site selection includes seven originals
and seven candidates. None of this is executed publication or timing evidence.

2453/trial1795919454169519122 selects this actual seven-root package for
the unchanged original40-arm scoped command, VERIFY/kvm8GiB reference with
12GiB address-space limit,20GiB available before submission. It starts
02:30:54UTC; selected command/request/workstream/group/memory are read back.
2454/trial1795919455295317736 independently queues the14 ordinary/site
requests with the same resources. Their outputs are respectively
raw/realtime/20261129-verify-ros2-scopes-shared-data and
raw/ptview-callback-text-sites-20261129 under the same persistent tree.
The actual bootstrap shell publishes globally, reaches its ready child
before starting after-bootstrap.sh, and keeps its owner alive until guest
shutdown. Selection is callback-text-scoped-start-2453/selection.json.
The package stays unchanged while these jobs read it. No new deadline,
execution p99, completion interval or TPS has yet been produced.

2453 ends02:42:01UTC,return1/666.812s,peakPSS1,968,619,520B without
exceeding its8GiB reference. Only00-native-workloads is attempted and no
arm completes. Its260,998B/3,973-line compressed transcript reports514
linked loop entries/686.529759ms publication, then the same
__get_pfnblock_flags_mask+0x44 -> free_pcppages_bulk+0xe2 fault. Two retained
fault-register groups again identify pgd_list as the selected node; repeated
RIP/register records are not counted as independent faults. The interrupted
context is default_idle+0x12. No realtime-start or completion marker and no
bootstrap final receipt are exported, so there is no new scoped metric or
recovered seven-root load verdict. The small terminal result is
callback-text-scoped-run-2453/summary.json; full compressed raw stays in the
original store.2454 ordinary/site remains independent and is not a gate.

Actual frozen-machine-code inspection now identifies the helper-only
repair's missing coverage. CONFIG_LTO_CLANG_FULL is enabled. Native
bpf_operations_visit_changes+0x48..0x6b directly forms the data-slot address,
sets its visitor size to8 and calls the visitor register. There is no call
to ebpfos_ptview_pointer_change: its old body was inlined. Replacing that
helper's text entry therefore cannot change this caller. In contrast,
Native bpf_kernel_rule_link_create still directly calls the standalone
bpf_operations_visit_changes symbol. Replacing that visitor as another root
of the same component, with the proposed pointer_change imported into it,
repairs this concrete frozen-LTO caller gap. The underlying data-page alias
finding remains, but2453 does not establish that its correction executed.
No unchanged timed arm or guest observation replay follows this failure.

operation-text.c now supplies the same operation visitor body as the frozen
source, as a fourth source unit in the existing component producer. Its
selection loop, program ownership and error propagation stay unchanged;
the component's existing provider importer brings the proposed pointer
helper into this root. This addresses Native's inlined old implementation
without rebuilding Native or adding another compiler path. The actual
emitted visitor must establish five-byte text-address visits before another
scoped run. The existing seven-root package remains untouched while2454
reads it; the next producer is scheduled after that reader terminates.

2462/trial1795920402632366651 selects the existing producer on7600fa3ac3,
VERIFY/heavy8GiB reference/12GiB address-space limit,19GiB available before
submission. Its selected request and actual dependency2454 are read back;
the queue reports Queued at02:46:43UTC. This preserves the single persistent
output and prevents changing the package while the ordinary/site reader
still uses it. The eight-root/four-source-unit dry-run passes. A host source
comparison confirms the new visitor body is identical to the original after
its explanatory comment; only the component's proposed-callee composition
changes its behavior. Actual emitted closure and any next scoped launch
remain pending. No new guest is submitted in this step.

2462 ends02:52:56UTC,return0/33.268s,peakPSS410,856,448B. All eight
publication roots have text_target=true and trusted package rows. Actual
bound-7.o defines both bpf_operations_visit_changes (48instructions) and
the proposed pointer helper (24instructions). The visitor's instruction32
calls that in-object helper; the helper loads the original callback and
proposed target, constructs E9/rel32 and invokes the visitor with size5.
There is no unresolved old Native pointer-helper import. This closes the
specific emitted-callee gap identified after2453, but is not yet executed
publication or a repaired timed result. The small producer record is
callback-visitor-producer-2462/summary.json; full producer raw stays in the
one persistent store output.

2454 ends02:52:22UTC,outer0/620.735s but inner guest1. The33-line/1,226B
uncompressed transcript has13load starts and10progress completions. All
seven candidate progress codes appear (retain/decision_put0, the other
five-13); original retain0/mm_free-13/allocator-22 also appear. They lack
final verifier logs and submitted-input captures, so remain progress rather
than complete verdicts or named rejection causes. Retained collect/review
both return0 and leave14incomplete/14open. No new guest is used for this
readback. Full compressed raw and selected trial remain at their original
paths; callback-text-sites-run-2454/summary.json records the compact result.
These results never gate trusted publication. The next ordinary/site request
covers only the newly added visitor's original/candidate objects; unchanged
seven-root requests are not repeated to fill missing records.

Original scoped preparation against the actual eight-root package returns0:
40plans/four previews/14actual generated shells all parse. Bootstrap's
global image-link runs a ready child before after-bootstrap.sh and its
background holder remains alive through guest shutdown. The independent
visitor-only ordinary/site dry-run returns0/two requests/no missing inputs.
The original1640commands,1000us period,60s duration,5s warmup,10pairs,
4CPUs/4096MiB and existing host contention policy stay unchanged. Only the
named LTO-caller repair and fresh raw destination differ from2453. No new
execution or deadline/p99/interval/TPS result follows from preparation.

2467/trial1795921646390627126 queues03:07:26UTC on02a1968d43 with the
actual eight-root package and unchanged original40-arm command. Independent
2468/trial1795921647423287198 queues03:07:27UTC for the two new visitor
original/candidate ordinary/site requests. Both selected live queue commands
resolve to the exact retained requests, VERIFY/kvm8GiB reference and12GiB
address-space limit;19GiB was available before submission. Neither has yet
established executed publication or a scoped metric. The single package
stays unchanged while these readers use it. Selection is
callback-visitor-scoped-start-2467/selection.json. Next work consumes their
actual terminal outputs; no unchanged guest observation is queued.

2467 ends03:25:29UTC,return1/660.939s,peakPSS1,787,028,480B without
exceeding its8GiB reference. Actual bootstrap receipt now establishes all
eight roots loaded trusted and text-published: return0/linked8/restored0,
publication/restoration errors0 and pipeline_bugs0. Its ready child runs
and the global holder persists through guest shutdown. The subsequent loop
loads1,020trusted programs but publication returns-EFAULT(-14),linked0/
operations0 and pipeline_bugs150. No ROS2 controller or workload starts.

Unlike the preceding failed arms, this guest reaches its completion/export
marker (export0/594.024s). The retained kernel log has297lines/16,604B,
no BUG/Oops and one CPA warning at __cpa_process_fault+0x503/RIP+0x50c,
called from ebpfos_ptview_prepare+0x1c5. CPA reports a zero PTE for a
noncanonical address. The old PCP/PGD allocator failure is absent from
this log; that observation is not proof of its absence under the intended
workload, which has not run. The report then fails on missing controller-
manager.txt.gz, so there are no new deadline/execution/interval/TPS numbers.
Full raw stays in the original store; the compact result is callback-visitor-
scoped-run-2467/summary.json.2468 ordinary/site is still independent.
The next step diagnoses this actual publication-address defect from retained
output and source; neither this timed arm nor an unchanged observer guest
is repeated.

2468 ends03:31:59UTC,return0/389.467s,peakPSS6,542,903,296B. Both
original/candidate final records and submitted-input captures exist, but the
direct normal load has no diagnostic, syscall_executed/load_error null and
load_infrastructure status (candidate child status9). No rejection cause or
acceptance is inferred. Retained collect/review return0/two open. Candidate's
actual72-instruction capture has the internal helper at48, its call at32,
original/target loads53/54, size5 at69 and callx70. It agrees with the emitted
closure but does not expose the actual2467 callback addresses. The small
record is callback-visitor-sites-run-2468/summary.json; full raw stays in the
original store. These results never decide publication.

Host inspection of the retained candidate's operation requests and the frozen
Native ELF finds all527selected original callback slots initially canonical.
The four x86_topology slots resolve exactly to tl_smt_mask/cpu_smt_flags/
tl_pkg_mask/x86_sched_itmt_flags. This is a static input observation, not a
read of their2467 runtime values. CPA's noncanonical primary address remains
unattributed; its reliable stack is __change_page_attr_set_clr+0xa61 ->
change_page_attr_set_clr+0x123 -> ebpfos_ptview_prepare+0x1c5. The intervening
question-mark vmap frames are not promoted to callers.

A separate concrete source defect is now established in the proposed path:
pointer_change passes its five-byte stack instruction to collect_change,
which stores the pointer without copying. rule_prepare_view consumes it only
after both operation/task visitors return, after that stack lifetime ends.
The corrected collector copies every page-sized part into the same owned
changes allocation. Contiguous metadata still has the frozen consumer's
layout; payload slots follow its capacity. At existing capacity growth,
memmove relocates previous payloads before their pointers are rebased. The
unchanged rule_prepare_view frees that whole allocation after prepare. The
existing allocation failure branch remains the only allocation error branch;
no address predicate, admission gate or call-path check is added.

Frozen Native inlines rule_prepare_view into bpf_kernel_rule_link_create and
takes collect_change's address. This unchanged link caller is therefore the
ninth root of the same existing component producer, compiled with the owned
collector and proposed operation/pointer closure. This repairs a definite
buffer-lifetime error, but is not claimed as the unique cause of2467's
noncanonical address. Producer dry-run passes; actual closure compilation,
trusted publication and scoped completion remain to be established. No new
image, Native, kernel, benchmark setting, paper edit or observation guest.

2474 completes03:48:07UTC,return0/23.217s,peakPSS442,237,952B against
the8GiB reference and12GiB address-space limit. The existing single-component
producer replaces the same persistent output with nine trusted text roots.
Its actual link object contains the120-instruction owned collector,290-
instruction link root,48-instruction operation visitor and24-instruction
pointer helper. Link relocations0x318/0x380 take the proposed collector's
address for both visitors;0x328/0x390 call those visitors before0x3c8 calls
prepare. Collector stride4120 includes24-byte metadata and4096-byte owned
payload, with the emitted move/rebase/copy loops. This establishes compiled
closure, not successful execution or attribution of the noncanonical address.
Full producer output stays in the store; owned-changes-producer-2474/summary.json
records the compact result.

Original1640scoped preparation against that actual package returns0 with
40plans/four previews/14generated shells parsing successfully. The bootstrap
is global, signals ready before after-bootstrap.sh and keeps its holder for
the guest's lifetime. Original commands,1000us period,60s duration,5s warmup,
10pairs,4CPU/4096MiB and host contention policy remain unchanged. Independent
ordinary/site preparation covers only the new link root's original/candidate
objects (two requests), beside publication. No new metric or runtime repair
claim follows from these host preparations.

2475/trial1795924216544727608 queues03:50:17UTC on8f7c800e69 for
that repaired original40-arm command; independent2476/trial1795924217574147242
queues03:50:18UTC for the two new link-root diagnostic requests. Selected
live queue commands resolve to the exact requests, VERIFY/kvm8GiB reference,
12GiB address-space limit and shared checkout;21GiB was available before
submission. The one package stays fixed while these readers use it. No
nine-root execution or new metric is claimed from selection. Small evidence
is owned-changes-scoped-start-2475/selection.json. The next step consumes
actual publication, fault/completion and scoped output, without replaying an
unchanged failure or treating standalone diagnostics as a publication gate.

2475 ends04:02:04UTC,return1/336.517s,peakPSS1,786,226,688B without
exceeding its8GiB reference. Bootstrap actually publishes all nine trusted
text roots with return0/linked9/pipeline_bugs0, and its global ready holder
persists through guest shutdown. The subsequent loop loads1,020trusted
programs but publishes none: return-ENOMEM(-12),linked0/operations0,
pipeline_bugs150. No ROS2 controller or workload starts. Guest export reaches
the completion marker and returns0/298.292s; the report fails on missing
controller-manager.txt.gz. All requested new metrics remain absent.

The295-line/16,402B kernel log has no BUG/Oops and one allocation warning,
__alloc_frozen_pages_noprof+0x161: order11. The actual caller chain reaches
collect_change+0xa4 through krealloc_node_align_noprof and the large kmalloc
path. This is a concrete defect introduced by the owned-buffer repair:
capacity1024 times4120bytes requests4,218,880physically contiguous bytes,
which requires order11 and exceeds the frozen allocator's supported order.
The former PCP/PGD and noncanonical CPA faults are absent in this log; no
workload execution follows, so neither absence establishes complete repair.
Full raw stays in the original store; owned-changes-scoped-run-2475/summary.json
and the CSV retain the compact result immediately. The next source change
uses existing kvrealloc and its matching kvfree in the same collector and
consumer closure. No image, allocator budget, benchmark setting, paper or
publication predicate changes; independent2476 still reads the current package.

The collector now uses existing kvrealloc for the same owned metadata/payload
allocation, and the source-local rule_prepare_view releases it with kvfree.
The existing root imports this consumer together with its collector. The
frozen Native already supplies both allocation APIs; their signatures and
Native-callable symbols are present. Payload relocation/rebasing, visitor
order, allocation-failure return and deferred preparation are unchanged.
This repairs the observed contiguous-allocation limit without tuning a
budget or adding a check. The single output remains unchanged until2476
finishes reading it; the next producer is queued after that reader.

2478/trial1795925122664533882 is selected VERIFY/heavy8GiB reference,
12GiB address-space limit with actual queue dependency[2476], on7e2398001e.
Producer dry-run returns0; source splicing contains each proposed definition
once, and rule_prepare_view differs from its original body only in the
matching free API.16GiB was available before submission. Small selection is
noncontiguous-producer-start-2478/selection.json. The next step verifies the
actual emitted kvrealloc/kvfree calls before preparing one scoped run after
this named allocation repair. No new guest is submitted from preparation alone.

2478 ends04:10:27UTC,return0/25.314s,peakPSS601,678,848B against its8GiB
reference. It replaces the same single output after2476ends. All nine roots
remain text targets and packaged trusted. Actual emitted-4.o contains the
120-instruction collector and290-instruction link root: allocation relocation
0xf0 calls kvrealloc_node_align_noprof; consumer cleanup relocations0x348,
0x3e0 and0x558 call kvfree. Both collector address relocations and the deferred
prepare call remain present. This proves the compiled allocation/free closure,
not runtime success. noncontiguous-producer-2478/summary.json and the CSV
retain the compact result; full raw remains in the store.

2476 ends04:09:59UTC,outer0/474.800s,peakPSS6,537,327,616B. Its retained
old candidate actually executes normal BPF_PROG_LOAD and is rejected-22 at
instruction229: bpf_unspec#0, from percpu-refcount.h:333 in the link root's
generation-release path (109processed instructions,stack80+32+24+8). Original
has no direct-load diagnostic and remains load_infrastructure. Inner replay
return137 coexists with export0/completion-marker469.595s and both final
records; it does not erase the candidate's captured rejection. Retained
collect/review return0,originalsiteopen/candidatesiterejected. These verdicts
belong to the prior component, never gate publication and are not transferred
to the new allocator version. No unchanged diagnostic guest is repeated.
Small result is owned-changes-sites-run-2476/summary.json.

The repaired package passes original1640scoped preparation:40plans/four
previews/14generated shells parse successfully. Global bootstrap ready/owner
lifetime and original commands/settings remain unchanged. This named
allocation repair is ready for its single scoped run; no new execution,
deadline,p99,completion interval or TPS result follows from preparation.

2481/trial1795925601357328503 starts04:13:29UTC on4dc77dfd93 with this
named allocation repair and the unchanged original40-arm command. Its actual
selected queue request,VERIFY/kvm8GiB reference,12GiB address-space limit
and shared checkout are confirmed;21GiB was available before submission.
Output is20261129-verify-ros2-scopes-noncontiguous. The single package stays
fixed while it runs. No actual corrected publication or new metric is claimed
from selection. Small evidence is noncontiguous-scoped-start-2481/selection.json;
the next step consumes this job's real publication and workload output.

2481 ends04:18:45UTC,return1/316.272s,peakPSS1,876,784,128B without
exceeding its8GiB reference. Bootstrap publishes all nine trusted text roots
with return0/linked9/pipeline_bugs0. The loop loads1,020trusted programs but
publishes none: return-EFAULT(-14),linked0/operations0/pipeline_bugs150.
Its291-line/16,146B kernel log records one CPA zero-PTE warning at
__cpa_process_fault+0x50c, through ebpfos_ptview_prepare+0x1c5 and the proposed
link root+0x248. The requested address is0x1c200007000. No order11 allocation
warning, PCP unlink fault, BUG or Oops appears in this log. The allocation
repair therefore clears the observed allocation warning but does not repair
the publication-address failure. Guest export completes0/263.153s; ROS2
never starts and controller-manager.txt.gz is absent. Every requested new
metric remains missing. Full raw stays in the original store; the compact
record is noncontiguous-scoped-run-2481/summary.json. The next step inspects
the retained input and emitted address/metadata transport before any further
guest; this unchanged component is not repeated.

The retained emitted component and frozen Native agree on the operation-set,
operation-field, binding_changes and24-byte change-record layout. The emitted
link root still calls Native ebpfos_rule_task_visit_changes with the address
of its component-local collector. Native then invokes that collector through
an indirect call. The operation visitor already resides inside the component;
this task visitor is the remaining Native-to-component callback boundary in
collection. The next candidate imports the unchanged task visitor into the
same component through the existing producer. Its source body is identical
to the frozen source, including selection, null handling and error propagation.
This removes that boundary without adding a predicate, changing inputs or
changing the collector algorithm. It is a transport repair candidate for
the named2481address failure, not proof that this boundary caused the failure.
Actual compiled closure must precede any guest; no unchanged observation or
timed replay is submitted. The existing one persistent output is reused.

2485ends04:30:55UTC,return0/13.065s,peakPSS545,888,256B without exceeding
its8GiB reference. The same persistent producer output now contains ten
trusted text roots across five source units. emitted-4.o defines the
25-instruction task visitor alongside the120-instruction collector and the
290-instruction link root. The existing link relocation0x390 resolves to
that in-object definition; collector-address relocations0x318/0x380 and
prepare0x3c8 remain. The source definition equals the frozen original after
excluding its explanatory comment. The first comparison included the new
comment and returned false; comparing the actual definition returns true.
Allocation/free remain kvrealloc/kvfree. Full raw stays in the store;
task-visitor-producer-2485/summary.json records the compiled closure. This
does not establish runtime correctness or identify the bad address's origin.

The actual ten-root package passes original1640scoped preparation with
40plans/four previews/14generated shells parsing successfully.2487/trial
1795926784283407137 starts04:33:04UTC on4304b50597,VERIFY/kvm8GiB reference
and12GiB address-space limit;20GiB was available before submission. Its
actual live queue command resolves to the exact trial request and unchanged
original40-arm CLI. The first queue lookup mistakenly selected adjacent2486;
the subsequent lookup explicitly selects2487and confirms its real request,
workstream,group,memory,cwd and Running state. No execution claim uses2486.
Global bootstrap ready precedes scoped publication and its owner remains
through guest shutdown. The one package stays fixed while2487reads it.
No standalone diagnostic guest is repeated. This is the changed component's
single scoped attempt after the named publication-address failure, with the
callback-boundary attribution still explicitly hypothetical. No new
publication success, deadline, p99, completion interval or TPS is yet claimed.
Small selection is task-visitor-scoped-start-2487/selection.json; full raw
stays in20261129-verify-ros2-scopes-task-visitor.

2487ends04:38:37UTC,return1/332.566s,peakPSS1,881,111,552B without
exceeding its8GiB reference. Bootstrap publishes all ten trusted roots with
return0/linked10/pipeline_bugs0. Loop publication again returns-EFAULT(-14)
after1,020trusted loads,linked0/operations0/pipeline_bugs150. The290-line/
16,091B kernel log records one CPA zero-PTE warning at the same prepare and
proposed-link offsets as2481, this time with address0. There is no BUG/Oops.
Export completes0/291.636s; controller-manager.txt.gz is absent and no ROS2
workload starts. The callback-boundary hypothesis is not supported by this
result. No requested deadline/p99/interval/TPS metric exists. Full raw stays
in the store; task-visitor-scoped-run-2487/summary.json and the CSV retain
this result. No unchanged component or observation guest is repeated.

Source review identifies an address-origin defect in the proposed operation
visitor: it rereads the live original data slot during collection and treats
that mutable value as the immutable executable to patch. This differs from
the component's stable source identity already used by the method loader.
The CPA observations establish invalid requested addresses, but do not trace
the exact earlier read that produced either value. The next correction uses
the existing component.entry/ declaration tag from the program's root BTF,
resolves its existing Native symbol, and passes a local copy of that address
to the same pointer-change encoder. Selection, proposed target bytes,
ownership, errors and collector layout are unchanged. No validation branch,
fallback, admission decision or ordinary call-path operation is added.

Parallel inspection of the actual retained operation objects finds339distinct
object/program records in53objects; each has exactly one component.entry/
tag and it equals the logical callable name. All268distinct names resolve to
unique nonzero canonical Native FUNC symbols. These are input/transport facts,
not coverage or execution results. bpf_method_program_address already reads
the same root tag for source callable identity. This correction removes the
mutable-slot reread generically for this C-version producer; the next actual
emitted closure and scoped run must establish whether it clears the observed
CPA failure. The hypothesis is not promoted to an observed first bad read.

2491ends04:46:26UTC,return0/10.664s,peakPSS559,684,608B without exceeding
its8GiB reference. The same persistent package contains ten trusted text
roots. Actual emitted-4.o now has a65-instruction operation visitor: its
0x4b8/0x4e8/0x500 relocations call the existing BTF root/tag/symbol resolvers,
and0x548passes the resolved source address's local stack slot to the existing
pointer encoder. The visitor no longer loads the live original data slot.
The unchanged collector/link/task visitor/pointer helper remain120/290/25/24
instructions. These are compiled closure facts, not successful publication.
Full raw stays in the store; source-export-producer-2491/summary.json retains
the producer and parallel retained-input findings. No extra image, Native,
kernel, check, timing setting or paper change is made.

The actual package passes the original scoped preparation:40plans/four
previews/14generated shells parse successfully. The plan equals2487's after
normalizing only its raw output destination.2492/trial1795927662075196788
starts04:47:42UTC on1b405a0667,VERIFY/kvm8GiB reference and12GiB address-space
limit;14GiB was available before submission. Its actual live queue command,
request,workstream,group,memory and shared cwd match the original40-arm command.
The ten-root global bootstrap is ready before scoped publishers, and its
owner remains until guest shutdown. The one package stays unchanged while
this reader runs. Small selection is source-export-scoped-start-2492/
selection.json. No new verifier/site verdict is transferred from prior
components or used as a publication gate. The source-address correction's
actual publication/workload result is still pending; no new metric is claimed.

2492is still Running at05:13:20UTC. Its first three original arms export
complete ROS2 results:00-native-workloads,00-native-process and
00-aot-workloads. Each actually publishes all ten trusted bootstrap roots,
then links/restores853loop entries and53operation tables, with publication
and restoration errors0. Loop return-2 and150pipeline findings remain;
these are partial-package executions, not completely successful publication
of every requested entry. The exported bootstrap ready marker and restored0
agree with its holder remaining through the guest's lifetime.

All three kernels record zero warnings,BUG,Oops and CPA zero-PTE records.
Each arm observes joint position[1.0] and produces every requested timing/TPS
field. Native-workloads and AOT-workloads have all command statuses0;
Native-process retains controller-manager status1 and all other statuses0.
Its controller log contains one error and a SIGINT/shutdown sequence but no
termination exception; no unobserved cause is assigned to its exit status.
The corrected source-export transport therefore passes the former
publication/startup failure in these finite runs. It does not identify the
historical first corrupting write, prove execution of every bound entry or
establish a performance gain. Timing values remain in the actual per-arm
metrics until this original40-arm cohort finishes. Raw and scripts are
unchanged;00-aot-process is active and no arm is repeated. The compact
checkpoint is source-export-scoped-run-2492/progress.json.

At05:27:45UTC the same2492cohort has five completed exports out of40;
01-aot-workloads is active. Newly completed00-aot-process and01-aot-process
both export0, observe joint position[1.0] and retain all requested metric
fields. Their bootstrap and loop publication/restoration match the preceding
three arms; their kernel logs have zero warnings,BUG,Oops and CPA records.
Both retain controller-manager status1 and all other command statuses0.
Thus all three completed process-scope arms have that nonzero status, while
the two completed common-workload arms have all statuses0. This association
is retained without assigning an unobserved cause or repeating an arm.
The one original cohort continues unchanged; timing comparison remains
pending its completion. The existing progress record now retains all five
completed arms, with raw results and per-arm timing values in the store.

2492ends05:40:12UTC,return1/3150.096s,peakPSS2,516,856,832B without exceeding
its8GiB reference. Six original arms complete. Newly completed01-aot-workloads
exports0/739.526s with all command statuses0,joint position[1.0],all requested
metric fields and zero kernel warnings,BUG,Oops or CPA records. Publication
and restoration match the preceding five arms. The seventh attempted arm,
01-native-process, fails in host pin_vcpus while reading the qmp_capabilities
reply: TimeoutError. Its retained serial is264B/eight lines with no application,
timed-workload or completion marker. The callback stops serial consumption;
this prefix does not establish everything the guest did before termination.
No metrics or guest export exist for that attempt. Full host traceback and
raw serial stay in the original store; the existing progress record and CSV
retain the interruption. The failed arm is not repeated.

The driver defect is that a single infrastructure exception exits the whole
scope loop, leaving33original arms unattempted. The existing scope runner now
retains an exception separately, emits missing observations for that arm,
continues the original remaining plan and reports infrastructure failure
after writing the final tables. --resume-after-arm reuses existing completed
metrics and skips every previously attempted arm, including the failed one.
Only the original33unattempted arms follow01-native-process. QMP timeout,
pinning, guest commands, period, duration, settings, component and frozen
artifacts are unchanged. No new publication predicate or timing definition
is introduced. The continuation is part of the original cohort, not a replay.

Committed runner preparation passes AST and the actual existing dry-run:
the original40plans remain identical, six completed metrics are reused,
the attempted incomplete seventh arm is retained, and33remaining plans start
at01-native-workloads. All14preview shells parse. Retained incomplete rows
are labelled retained_incomplete, rather than attributing a synthetic replay
exception to the original guest; the original TimeoutError remains in its
queue traceback and progress record. No synthetic metrics file is written
for the failed attempt. These are host preparation facts, not guest proof.

2508/trial1795931645186978480 starts05:54:05UTC on144c2be259,VERIFY/kvm8GiB
reference and12GiB address-space limit;19GiB was available before submission.
The actual live command names the exact trial request and original CLI plus
--resume-after-arm01-native-process. It reuses the same raw destination and
fixed ten-root package. Its sole timed work is the33unattempted original
arms. The underlying QMP latency remains unexplained and its timeout is not
changed. There is no new guest result or final performance conclusion from
selection; continuation-2508.json retains the compact request evidence.

## Original scoped cohort final observations, 2026-11-29

The named earlier malformed removal is __rmqueue_pcplist+0x7eb; the
post-mutation state at+0x7f2 retains a stale head, followed by another
removal of the poisoned node at+0x7eb. This precedes the decision-put/kfree
failure and does not prove a decision double free. The source defect is
the operation-slot whole-page view alias: x86_topology and pgd_list share
the same Native data page. The corrected component visits callback text
instead, includes Native's frozen-LTO visitor callers, owns collected
change payloads, and resolves immutable source callables from the existing
component.entry tag rather than rereading a mutable live slot. These
source/emitted defects and their repairs are described above. The actual
first corrupting writer has not been traced.

2508/trial1795931645186978480 ends10:52:23UTC,return1/17,898.137s,
peakPSS2,878,726,144B without exceeding its8GiB memory reference. All40
original arms have now been attempted once. It reuses2492's six completed
arms and retained failed seventh attempt, then attempts only the33original
remaining arms:30 complete and three fail. Final scope-windows.csv has40
unique rows and scope-pairs.csv has20 rows. The final RuntimeError follows
table writing and reports the retained infrastructure failures, as intended
by the continuation fix; it is not an early cohort abort. Nothing is left
unattempted and no arm is repeated.

The four missing arms are01-native-process,01-native-workloads,
03-aot-process and08-native-workloads. All fail in host pin_vcpus/QMP
qmp_capabilities reply reading. Each retained serial is264B/eight lines,
with no application, timed-start or completion marker; no metrics or guest
export exist. Serial consumption stops in the host callback, so these
prefixes do not establish all guest progress. Missing results stay missing.
The QMP delay is not diagnosed or repaired by continuing the other arms.

All36 completed guests publish the same ten bootstrap roots as trusted,
return0,linked10/restored0,publication/restoration errors0 and findings0.
The existing global shared-entry owner encloses both nested publishers with
keep_published=True until guest shutdown. The exported bootstrap.ready is
an empty signal file: its presence, not nonempty contents, records readiness.
All36 loop receipts retain1020trusted/0verified,853/853entry publication/
restoration and53/53operation tables,publication/restoration errors0,
outerreturn-2 and150pipeline findings. This is partial-package execution;
it is not a completely successful binding of every requested entry.

All36 guest exports complete0. Their retained kernel logs total505,454B/
9,085lines with zero WARNING/BUG/Oops headers or CPA records. This is finite
evidence that the corrected component clears the previous publication/
startup fault, not a proof of absence of allocator corruption or execution
of every bound function. All18workloads arms have command statuses0.
All18process arms retain controller-manager status1 and other statuses0;
in process mode that command includes the scoped publisher wrapper. No
unobserved controller exit cause is assigned.34arms return joint position
[1.0];09-aot-workloads and09-native-workloads return[0.0], despite their
zero command statuses. These two observations are not removed or rerun.

Duration correction: the existing ROS2 interference branch requests
pgbench10s and stress15s; all36 metrics record requested_duration_seconds10.
The generic config's duration_seconds60 is used by the cyclic workload,
not this ROS2 branch. Earlier descriptions here and in the notebook calling
the scoped ROS2 workload60s were inaccurate. Its original commands and
settings are unchanged. Controller statistics cover the existing signal-
marked interval, including the commands and waits within those marks.

The requested observed measurements, alongside the retained comparisons,
are below. For each new group, misses/samples are summed over available
arms; execution p99,completion p99 and TPS are medians of per-arm values;
completion max is the largest observed value in the group. These are not
pooled percentiles or a paired estimate. Times are microseconds. The old
three rows are individual retained runs with differing host conditions.

| job / image / scope | observed arms | execution >1000us / samples | execution p99 | completion p99 / observed max | pgbench TPS |
|---|---:|---:|---:|---:|---:|
|1704 global Native|1|20/15394|258.286|1311.389/6195.458|748.833055|
|1725 Native control|1|143/18849|873.789|3781.700/896456.400|265.190000|
|2009 Debian PREEMPT_RT|1|20/18555|189.990|1244.530/130784.665|962.421830|
|2492+2508 Native workloads|8/10|496/138505|467.779|2924.035/1182667.144|343.353524|
|2492+2508 Native process|9/10|941/160379|428.201|3439.693/4764790.301|391.087071|
|2492+2508 AOT workloads|10/10|723/177060|426.575|2975.566/2186679.251|395.544851|
|2492+2508 AOT process|9/10|588/166086|484.293|3278.202/673936.619|370.079179|

There are642,030observed execution samples,2,748over1000us and634,367
observed completion intervals. Statistics also report43,628missing attempts;
neither these nor the four missing arms count as meeting a deadline.
Execution is the existing controller_manager.total_time read/update/write
steady-clock measurement excluding sleep; source Statistics header stamps
measure observed completion intervals. Host load1 maxima range4.26–26.35,
and summed vCPU runnable wait ranges1,726.080–123,800.541ms. No host wait is
subtracted and no quiet-host selection is made.

The original cohort is finished with all available observations reported.
The 2026-11-30 instruction removes the former timing filter; statuses,
publication findings and positions remain independent observations. Verifier/site results stay independent, and old
component verdicts are not transferred to the final ten-root component.
The frozen kernel,Native,images,benchmark commands and paper are unchanged.

The final compact record is
[summary.json](component/recording-results/source-export-scoped-run-2492/summary.json),
with all40[window rows](component/recording-results/source-export-scoped-run-2492/scope-windows.csv),
all20[pair rows](component/recording-results/source-export-scoped-run-2492/scope-pairs.csv)
and2508's request/receipt beside it. The earlier progress.json remains the
historical interruption checkpoint, superseded by this final summary.
Full compressed guest output,statistics,host tracebacks and queue resource
records stay in the original store. No additional guest,build or timing
cohort is needed to finish this collection.


2026-11-30 retained-row recomputation, without a guest run: all 40 arm
rows and 20 pair rows remain. Native has 8 paired timing/TPS observations;
AOT has 9. The median of each pair's process/workloads ratio is:

| Image | execution p99 | execution max | completion p99 | completion max | pgbench TPS |
|---|---:|---:|---:|---:|---:|
|Native|0.912700|1.621073|1.023316|0.672688|1.047597|
|AOT|1.103749|2.266645|0.614015|0.490165|0.941760|

Native's process scope has 8.73% lower execution p99 and 4.76% higher
pgbench TPS in these paired medians. AOT has 10.37% higher execution p99,
38.60% lower completion p99 and 5.82% lower TPS. These are paired
observations under the reported shared host load; every arm's numbers,
including the two zero-position observations, remain in the CSV. The
summary retains all original diagnostic and resource fields. No status,
position or publication result filters a timing or chooses publication.
