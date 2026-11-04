# Replay the complete historical result-ABI refusal class

Raw: `results/rt-result-class-20261019-01/`. The next class contains120 unlinked
names:91 historical runtime scalar/void-result refusals and29 earlier host
result refusals. All current offers are selected as one scoped class;116 have
current WK complete-admission receipts andmaterialize through shared intake.
The four unavailable names(exact_match,m_next,r_next,stat_seq_next) retain
explicit `no current complete-admission offer` refusals. They are not called
verified on the current image. An initial host assertion requiring120 current
offers fails before preparation;the corrected request retains those four
unavailable outcomes. No whole-image compiler batch runs.
[Every final outcome](../../archive/experiments/rt-live/result-class-20261019-01-data/outcomes.csv).

The same shared prepare uses compiler/header snapshot7637663b8,LLVM18.1.3,
actual71-declaration image/kernel ed435a749,andthe argument-contract matcher
landed df47772b5. Five prepare;two actually link. This is fresh linking with
already-landed generic rules/current WK units,not a causal compiler gain from
the new host argument check. No native permissions,return ownership contracts
or verifier budgets are relaxed.
[Identities](../../archive/experiments/rt-live/result-class-20261019-01-data/identities.csv),
[every preparation](../../archive/experiments/rt-live/result-class-20261019-01-data/preparation.csv).

The leading retained preparation refusal is93 non-scalar/void results. Other
stops are12 register-ABI obligations,4 unavailable current offers,2 entry sites,
1 task_struct storage-layout mismatch,1 missing source/native entry,1 pointer
argument mismatch,and1 added requirement on argument2. Returning a pointer
requires its representation/lifetime obligations;an erased scalar is not a
substitute. The five prepared objects are offered together to the actual
current-image loader. handle_irq_event_percpu andirq_forced_thread_fn fail
native-call permission;umount_check fails actual BTF prototype admission.
[Preparation classes](../../archive/experiments/rt-live/result-class-20261019-01-data/preparation-classes.csv),
[actual refusal classes](../../archive/experiments/rt-live/result-class-20261019-01-data/refusal-classes.csv).

A separate native/replacement KVM pair links apply_microcode_late and
zstd_get_error_code **2→0→2→0** through the common named service. Ten entry-byte
checks pass andboth original prefixes restore. Six foreground workload windows
match native;310 native plus2,219 compiled BusyBox process-census checks pass,
covering all five compiled command phases. Both new entries have sampled calls0.
This is entry-binding andworkload-stability evidence,not individual differential
execution,a two-entry atomic transaction,shared mutable-state compatibility,
effect rollback or per-call timing.
[Bindings](../../archive/experiments/rt-live/result-class-20261019-01-data/live/functions.csv),
[checked readback](../../archive/experiments/rt-live/result-class-20261019-01-data/live/readback.csv),
[CPU counters](../../archive/experiments/rt-live/result-class-20261019-01-data/call-counts-cpu.csv),
[process checks](../../archive/experiments/rt-live/result-class-20261019-01-data/background-summary.csv).

**New links2;checked union3,540→3,542/260 witnessed.** The union uses the corrected
context-receipt policy snapshot documented in the
[preceding+4 argument class](erased-entry-20261018-01-analysis.md);it is not
simultaneous whole-image activation. The
[50-name register class](register-class-20261019-01-analysis.md) between them
adds0. This turn's measured sequence is therefore+4,+0,+2,with no new witnessed
functions. Final118 refusals remain110 emission,4 unavailable offers,2 actual
native-call permissions,1 image link and1 actual BTF prototype. The matched
guest interval is24.357s,295.6 new bindings/hour within staging/boot/execution/
export only;preparation anddifferential readback are excluded. It is not a
sustained throughput measurement.
[Headline](../../archive/experiments/rt-live/result-class-20261019-01-data/headline.csv),
[throughput](../../archive/experiments/rt-live/result-class-20261019-01-data/throughput.csv).

PoC5,broad mutable-state PoC6 andcomplete pipe/allocation functional units remain
open. The previously passed bounded immutable two-algorithm case retains its
separate scope. No new per-process compatibility or component-unit acceptance
is claimed here. Runtime only gains the observed all-refused-catalog repair;
source/native safety refusals remain visible. Current build/raw inputs are
retired after this analysis andall extracts are pushed.

Landed result: `7141892cb`;all-refused framework/KVM: `d7afc1192`;argument-contract rule/KVM: `df47772b5`. After all three were pushed,40,617 additional inactive own build/raw files were retired(1,086,313,860 logical bytes). With the preceding19,503-file retirement,this turn removes60,120 files/1,415,944,782 logical bytes. One698MB RT image tree remains because a running KVM guest still references it;the compiler/runtime scratch tree is gone. All four retained common readbacks still validate(4/4/0/2 bindings,20/20/0/10 entry checks). [Final retirement](../../archive/experiments/rt-live/result-class-20261019-01-data/retirement.csv).
