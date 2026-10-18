# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

**Whole image: 3,089/20,965 functions linked in place.** ≥217 witnessed at real entry across waves. Cost: 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured; prctl 1.02–1.04× syscall; binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured; dup3 task-view 1.04–1.73× syscall (file/pipe); binding unmeasured; dup3 global-direct 1.02–1.11× syscall (file/pipe); binding unmeasured; old graphs retained.

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 289/827 | ≥73 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured |
| VFS core fs/*.c | 186/1,684 | ≥19 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured; dup3 task-view 1.04–1.73× syscall (file/pipe); binding unmeasured; dup3 global-direct 1.02–1.11× syscall (file/pipe); binding unmeasured; old graphs retained |
| BusyBox paths | 157/1,012 | ≥135 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,518 +571 distinct scoped lane names;scheduler +17 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,518,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Per-process:[15-export/two-group task-field policy](../rt-live/personality-analysis.md);[ledger readback](../../docs/history/wk-runs/wk-resident-personality-20261018/analysis.md):25 graphs,266 personality calls,+1 witnessed name,0new links. Memory specialization below. **PoC8 stopped/unaccepted** ([gaps](../eval/agent-evolution/acceptance/analysis.md)).

Earlier [SQLite](../eval/sqlite-agent-loop/analysis.md),[pipe/exec](../eval/pipe-exec-global/analysis.md),[accounting](../eval/accounting-agent-loop/analysis.md):4 rejections each;pipe0compiled hits;accounting1.1–2.5%slower than native. Inner per-process publication remains ENOENT. RT's [conflicting policies](../rt-live/policy-conflict/analysis.md):5.58%/6.35%pair benefit.

[Memory per-process specialization](../eval/mmap-offset-specialization/analysis.md):4 KVM boots/600 SQLite jobs,100642 compiled calls,zero peer/native hits. SQLite1.1% faster forward/1.7%slower reverse;**no repeatable gain**. Common static-alloca repair passes11 host tests;all6 graphs retire,0new names.

[Memory-policy agent loop](../eval/crypto-agent-loop/analysis.md):984 libsodium jobs;unlocked36.5%/40.8%faster than matched native,2keeps;locked2rejections.200 future jobs proposed/200native. Guest-only qualification paid;end-to-end payback unproved. Global switch API1.38ms/restore40.8ms;pause/binding unmeasured,0new names.

[File/pipe costs](../eval/dup3-direct-costs/analysis.md):global direct unchanged dup3 **1.022–1.111×native**;select/restore API+journal1.223/105.835ms,not pause.6 graphs deliberately retained. Earlier [task route](../eval/dup3-entry-costs/analysis.md):1.038–1.731×;its separate direct-retirement preflight stays failed. Binding/pause unmeasured;0new names.

[Peer disruption](../eval/dup3-switch-disruption/analysis.md):4 KVM boots;32 priced transitions. Activate/restore API1.28–1.48/120–124ms;largest three-peer interval inside requests1.225ms. Controls/tails retained;isolated pause unmeasured;0new links.

[Round delta](../../docs/history/wk-runs/wk-round-20261018T054700Z/analysis.md):**+50 linked/+2 witnesses** (3,039→3,089). First6,528 matched:compiled3871→3964,own1958→2052;106gains/12losses. [Every loss/owner](../../docs/history/wk-runs/wk-round-20261018T054700Z/regressions.csv);5 recovered in scoped variants.

[Open entry wave](open-entry-wave/analysis.md): **10 new checked links,0 witnesses**;31 source-admitted/22 emitted/12 entry-body admitted/10 complete loads. Three KVM arms,100 entry-byte checks,rollback0errors. Largest gap:7 unregistered KOperation IDs(P);9 preparation/12 entry-load refusals retained. Cost/application benefit unmeasured.

[Local atomic authority](local-atomic-authority/analysis.md): **3 own/full-load gains,0 losses;1 new checked PMU link,0 witnesses**. Same bytecode;5 source-derived write rows;3 fresh loads/55P9 reuses. All26 authority failures tested;23 remain. Entry retry passes native/compiled/rollback;initial incomplete attempt uncredited;cost unmeasured. Earlier [NULL repair](null-adapter-repair/analysis.md) recovers3 already-linked names.

Completed **prediction-interface** census: **11,094 compiled /4,362 own /4,294 full loads of20,965**;[328 batches replayed](../../docs/history/wk-runs/wk-open-image-completed-20261018/analysis.md). Historical [hint ceiling](../../docs/history/wk-runs/wk-open-image-hint-triage-20261017/analysis.md):2,740 additional,conditional (142 literal-NULL corrections). Refreshed source-interface counts below;all-eBPF closure unmeasured.

Open-boundary whole image: **2,124 own admitted /4,133 compiled /6,848 completed of20,965**;14,117 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261018T032107Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

All-eBPF closure-complete: **unmeasured** in this open-boundary census.

[Caller repair](caller-input-replay/analysis.md):+26 own/full-load admissions of106,+3 checked links(+1VFS);10 BusyBox stops advance,0new/0regressed. [Image-variant ABI](entry-abi-refresh/analysis.md):+5links(+1VFS);3missing sites. Neither adds execution witnesses.

unverified: hint-able 835 / not hint-able 1,114 / unknown 60; hint ceiling 835 additional (conditional upper bound; later stops censored; 6,848/20,965 measured). [Classification](../../docs/history/wk-runs/wk-open-image-20261018T032107Z-hint-triage/analysis.md).

Target **kernel/sched**: strict827-function cut **814 compiled /366 own /82 closure-complete**,declared native boundary satisfied. [Actual counts/kinds/delta](scheduler-bulk-bindings/analysis.md). Own gain/loss:21/1 logic,0/0 trace wrappers (compiler/image changed). **525 compiled/unlinked:330 rejected /87 not checked /108 admitted.** [Current source/entry causes](scheduler-bulk-bindings/gap/analysis.md).

| Normalized compiled-gap cause | Functions | Owner |
|---|---:|---|
| Native argument pointee restriction | 88 | P / V |
| Admitted; no checked link receipt | 82 | RT |
| Reference size unknown (not checked) | 57 | P / V |
| Must be referenced/trusted | 34 | U / V |
| btf_metadata: pointer store: stored value is not a BTF pointer | 19 | U / V |
| Variable BTF-pointer offset | 19 | U / V |
| Destination not writable | 18 | U / V |
| pointer_provenance: # invalid mem access 'scalar' | 18 | U / V |
| Dependency not compiled | 6 | P / U / V / SC |
| Inline assembly | 0 | P |
| Unimplemented opcode | 0 | U |

[Whole-image cause-only frontier](open-image/wk-open-image-20261017T055349Z/frontier-analysis.md); [native blocker ranks](open-image/wk-open-image-20261017T055349Z/scheduler/native-targets.csv). Classes retain source/entry contexts and owners; native provisions add no eBPF admission.

BusyBox scoped cut: **931 compiled /185 own /19 closure-complete of1,012**, declared native calls satisfied; goal810 closed. First stops:13 newly admitted,2 advanced(kernel-globals),16 regressed. Overlapping blockers:do_no_restart_syscall975;console/semaphore965. [Complete cut](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/analysis.md). Current matched347-member subset:4 newly admitted,0 regressed,73 first-stop changes;causal advances unmeasured across changed recipes. VFS one-shot: **1,518 compiled /258 own /94 closed of1,684** ([classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md)).

Cache bound:**190/200GB**,collector active. [Cleanup](open-entry-wave/retirement.csv):163,774,464 allocated regular-file bytes removed after push/readback;26 current/7 older tables reproduced. Ten linked triples reconstruct from the archive. Latest scoped raws:entry wave/atomic;compressed inputs retained. Census plus1MB reader foundation remain. Canonical inputs unchanged;[coverage twice daily](../eval/agent-evolution/cadence.md). Subprogram cap2048 versus upstream256 unchanged.
