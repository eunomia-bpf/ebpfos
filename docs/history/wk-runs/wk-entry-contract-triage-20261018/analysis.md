# Separate caller-contract refusals from original-body failures

At frozen census batch277, **5,668 compiled originals lack own-body admission**:
**2,390 hint-able /2,951 not hint-able /327 unknown**. Before this saved-log
triage the same functions were2,370/2,729/569. [Same-prefix counts](snapshot.csv),
[group partition](groups.csv),[each changed cause/owner](changes.csv),
[all three groups' top ten causes and owners](top10-causes.csv).
The source run is `results/wk-open-image-20261017T055349Z/`;the compiler remains
`d3897b148618d797a1f1fd06f23584cb01192fb6`. This analysis executes no compiler
or KVM call and adds **zero admissions or linked functions**.

The generic “Caller passes invalid args” summary hid263 immediately preceding
checks at actual executed BPF calls. Every record retains that original
summary,the specific detail,the raw archive/member and the separate load PC.
All263 originals remain **not checked**,with no own-body PC.
[Every recovered detail](caller-details.csv),[cause-only ranks](caller-causes.csv):

| Actual caller check | Functions | Group | Owner |
|---|---:|---|---|
| User-address representation |106|not hint-able|WK/V|
| Required BTF object/offset |103|not hint-able|WK/V|
| Nonnegative scalar range |15|hint-able,conditional|V|
| BTF candidate matching error |11|unknown|V|
| Ambiguous BTF candidates |10|unknown|V|
| Address-space mismatch |8|not hint-able|WK/V|
| Context extent/permission region |5|hint-able,conditional|U|
| Global signature exceeds argument ABI |5|not hint-able|U|

Thus222 unknowns become representation/ABI work,20 become conditional fact
obligations,and21 retain type/producer triage. A map value cannot become user
address bits,a per-CPU object or a containing kernel object merely by a field
hint. Conversely,a genuine bound or legal permission region is a fact that
must be established before the caller can pass. These are current **caller**
obligations;clearing them supplies no evidence about the unvisited original
body. Ambiguous names are insufficient to choose a BTF type,so those21 are
not assigned a speculative repair.

The122 `type=scalar expected=fp` stops already belonged to the not-hint-able
group,but incorrectly went to callback laneSC. Linux's register spelling is
`PTR_TO_STACK = "fp"` in `kernel/kernel/bpf/log.c`;the correct owner isP/V for
frame/native-argument transport. The14 actual “expected pointer to func”
stops remainSC. The exec application candidate is among the frame cases:
`__x64_sys_execve` stops atPC13 calling `__ebpfos_native_abi_do_getname`.
This is not evidence that a NULL/type annotation repairs the native ABI.

**Conditional hint ceiling:0..2,390 additional own admissions**,or at most
6,293/9,571 compiled originals including the3,903 already admitted,if every
frontier fact is valid and proved and no later non-hint failure appears.
Including all327 unknowns gives a looser2,717-additional scenario. These
frontier scenarios are not forecasts of successful verification after a
caller repair. Proven “blocked only by this group” counts remain
**unmeasured for every group**. First stops censor later obligations;
the historical stop chains in the [continuing classification](../wk-open-image-hint-triage-20261017/analysis.md)
remain separate rather than supplying an invented success rate. The64
own-admitted/full-load-refused originals also remain outside this partition.

The reader requires an executed-call trace and the explanation immediately
before the exact saved terminal message. Listings,stale explanations and
intervening instructions refuse attribution. Seven host test methods pass.
[Independent readback](readback.csv) checks all5,668 identities and14 immutable
saved fields per original,then reopens all263 raw verifier members to match
the detail/call PC. Verdict,own/load PC and source-record changes are0.
Before/after readers,the frozen publication and both sets of small tables
are compressed under the existing source run's
`hint-triage/caller-frame-20261018/`;no canonical IR/BTF/image is copied.

The application result remains one runnable memory component:all four priced
SQLite proposals reject despite the scan's gross benefit. Pipe/exec inner
bodies cannot be published directly in the syscall-only task view. The
architectural route is verified caller composition at an existing task
entry,not granting arbitrary inner functions a syscall-table slot. Pipe's
`do_pipe2` still lacks real storage during compilation;exec's current frame
transport failure remains above. This triage fixes prioritization without
claiming a new application treatment,headline gain or completed3–4-target goal.
