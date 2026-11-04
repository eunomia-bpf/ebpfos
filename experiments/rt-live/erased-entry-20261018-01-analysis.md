# Argument-zero refusal class and native argument-contract parity

Raw: `results/rt-erased-entry-20261018-01/`. This scoped replay selects every214
unlinked name in the saved entry_check argument-zero class,not a whole-image
compiler run. All214 fresh WK complete-admission offers materialize through
`tools/rt.py intake`;the same shared `prepare` and named `batch` commands run
entry checks,actual-image stock verification and the ordinary switch journal.
The producer is WK runtime358;the complete compiler/header snapshot is7637663b8,
LLVM18.1.3,and the separate native/replacement KVM guests boot the existing
71-declaration image at kernel ed435a749. No kernel/verifier/budget change.
[Input snapshot](../../archive/experiments/rt-live/erased-entry-20261018-01-data/refusal-snapshot.csv),
[identities](../../archive/experiments/rt-live/erased-entry-20261018-01-data/identities.csv).

Fresh source/native pointee recovery,using the existing checked generic rule,
prepares12 entries before the host repair. Four actually link:
find_equiv_id,is_rlimit_overlimit,linked_regs_pack,pid_nr_ns. Six objects still
fail actual memory bounds,one exceeds the existing verifier work limit,and
maximum_alignment reaches L1's cold entry_check refusal(-91). Its emitted
argument1 adds `arg:max:65535` absent from the native declaration. Matching
register types alone cannot justify publishing that stronger interface.
[Every before outcome](../../archive/experiments/rt-live/erased-entry-20261018-01-data/before/outcomes.csv).

The host entry matcher now mirrors the existing L1 argument-requirement matcher:
additional bounds/size contracts must already hold at the native interface;
nullable/trust relations and forbidden ctx/arena requirements retain the same
rules. This moves the observed L1 refusal into preparation as
`emitted_native_contract_argument_requirement_1`. It adds no callable permission
or runtime-path work. Twenty-four real-BTF host controls compare directly with
that pinned kernel header;all pass. Thirty-five existing native-pointee controls
also pass. Paired real-object checks change only maximum_alignment's decision;
all11 retained candidate executable sections and field-authority tables are
byte-identical. A complete current-HEAD host build retains all11 decisions.
[Controls](../../archive/experiments/rt-live/erased-entry-20261018-01-data/controls.csv),
[entry decisions](../../archive/experiments/rt-live/erased-entry-20261018-01-data/entry-contract-comparison.csv),
[object comparisons](../../archive/experiments/rt-live/erased-entry-20261018-01-data/real-object-comparison.csv).

The complete214-name replay now prepares11 and refuses203 before the guest.
The remaining preparation classes are178 argument-zero type mismatches,16
register-ABI lowering refusals,6 image-link failures,1 source-field failure,
1 absent trace site and the1 added argument requirement. Pointer-contract
mismatches remain refusals;they are not erased to obtain a count.
[Every preparation](../../archive/experiments/rt-live/erased-entry-20261018-01-data/preparation.csv),
[classes](../../archive/experiments/rt-live/erased-entry-20261018-01-data/preparation-classes.csv).

A separate native/replacement KVM pair repeats **4→0→4→0**,with20 entry-byte
checks and every original prefix restored. Six foreground workload windows
match native. Ordinary BusyBox ps/procfs traffic on CPU1 continues through all
five compiled command phases:304 native plus2,899 compiled process-census checks
pass;the earlier pair passes3,234. All four linked entries have sampled calls0.
This establishes bindings and workload stability,not witnessed execution,
individual function equivalence,an atomic four-entry transaction or effect
rollback. Per-call median/tail are unmeasured.
[Bindings/readback](../../archive/experiments/rt-live/erased-entry-20261018-01-data/after/live/readback.csv),
[actual CPU counters](../../archive/experiments/rt-live/erased-entry-20261018-01-data/after/call-counts-cpu.csv),
[workload summary](../../archive/experiments/rt-live/erased-entry-20261018-01-data/background-summary.csv),
[phase coverage](../../archive/experiments/rt-live/erased-entry-20261018-01-data/background-phases.csv).

**New own-entry links4;checked union3,536→3,540;witnessed260 unchanged.** This is
a union of scoped bindings,not simultaneous whole-image activation. Its baseline
uses the current WK reader,which now withholds historical unproved execution
context receipts(46 unique names across overlapping sources);it must not be
compared as a causal drop from the earlier3,572/274 policy snapshot. The exact
read-only collector output and reader are retained in the raw directory.
Final refusals210 classify as196 source emission,6 image link,6 actual memory
bounds,1 verifier limit and1 field authority. Guest staging/boot/execution/export
takes32.652s,or441 new bindings/hour within that bounded interval;compilation,
preparation and differential readback are excluded,so this is not sustained
throughput.
[Headline](../../archive/experiments/rt-live/erased-entry-20261018-01-data/after/headline.csv),
[all outcomes](../../archive/experiments/rt-live/erased-entry-20261018-01-data/after/outcomes.csv),
[refusals](../../archive/experiments/rt-live/erased-entry-20261018-01-data/after/refusal-classes.csv),
[throughput](../../archive/experiments/rt-live/erased-entry-20261018-01-data/after/throughput.csv).

Initial host build setup failed first because relative kernel headers were
flattened,then because inherited LLVM flags disabled exceptions used by the
existing entry parser. Restoring the frozen relative tree and its required
exception flag produces both successful builds;failed commands remain raw.
These are host preparation failures,not KVM/verifier results. PoC5 and broad
mutable-state PoC6 remain unaccepted;the previous bounded immutable distinct
implementation case retains its separate acceptance. Complete pipe/allocation
units remain open. Two active RT build roots remain below3GB;their live inputs
are retained until the next refusal-class replay completes.
