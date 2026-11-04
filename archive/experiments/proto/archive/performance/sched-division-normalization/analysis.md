# Smaller normalization, unchanged frame size

Counting leading zeros in the upper32-bit word removes four64-bit threshold
constants from the accounting divider. The same retained `cputime_adjust`
body drops eight instructions and43 bytes. It needs two fewer stack accesses,
but still has ten spill slots. This answers the narrow compiler question;
it does not establish a per-call speed or the few-nanosecond target.

Raw: `results/proto-sched-division-normalization-20261016-01/`.
[Identities](identities.csv) record the RT `20261015-07` component, native ELF,
image and actual outputs. The baseline composes the prior two-digit divider
and complete unsigned product; its1309B/402 instructions/28 stack operands
reproduce the last published result. LLVM18.1.3 emits BPFv3 for both forms.
The current P BPFv4 and U typed-global image are not substituted into this old
cohort. WK's latest completed scheduler table remains253 own-admitted/83
closure-complete of827; this source member is admitted, closure incomplete.

| Body/code | Before | After |
|---|---:|---:|
| JIT bytes |1309|1266|
| Static instructions |402|394|
| MOVABS constants |7|3|
| Stack operands / spill slots |28 /10|26 /10|
| Source native calls / static word DIVs |2 /5|2 /5|
| Protected-read / NULL-check instructions |26 /6|26 /6|
| Whole component BPF slots |3737|3726|
| Whole component processed instructions |47873|44953|

The wide-divisor branch already establishes divisor>=2^32, so its upper word
is nonzero and `clz64(divisor)=clz32(divisor>>32)`. Compute the count using
32-bit steps16,8,4,2,1 and shift the full divisor once. The original code
repeatedly shifts64-bit values and materializes thresholds2^48,2^56,2^60,2^62.
Those four MOVABS instructions disappear. See [arithmetic argument](arithmetic.md)
and [exact compiler shape](handoff.md). Both quotient-digit corrections and the
old fallback outside `divisor!=0 && high<divisor` remain. No new error policy,
instruction contract, access permission or verifier assumption is introduced.

[Every emitted instruction](instructions.csv), [all machine edits](machine-edits.csv)
and [source-line attribution](source-lines.csv) show changes in order, including
register-allocation changes elsewhere in the body. JIT line addresses come from
the ordinary program-info API, not an instruction trace; scheduling and spills
can inherit nearby source locations. All141 non-source/non-driver functions
have identical normalized code; driver differences are map-address relocations.
All source effects remain six loads/four stores/two assembly blocks/two native
calls. The two-digit returning-route syntactic bound changes310→302 instructions,
ignoring branch correlations, excluding callee bodies and the old fallback.
This is not a measured retired-instruction count or a time estimate.

The native body, its lock/unlock callees and complete actual caller functions
were dumped from the same ELF. Call-site bytes match the prior census. The
source call reaches the existing ENDBR+patched JMP and JIT entry directly, with
no new argument adapter, per-call lookup or lock. Required protected reads,
NULL guards, word-DIV register saves and the source native calls remain. There
are still repeated comparisons for a normalization step's count and value;
this experiment does not eliminate them or the ten-slot frame.

Separate KVM native and new compiled arithmetic agree on all65,536 full
quotient/remainder records, including50,686 normalized cases and every shift
0–31. The first4096 records systematically cover those shifts. Three invalid
controls reject while retaining both sentinel outputs. A million host pairs
also match, including767,856 normalized cases and explicit leading-bit edges.
These are scalar arithmetic differentials, not real Linux scheduler-state
execution. Both old and new BPF forms match every native record. The standalone
full-result fixture uses Clang's default BPF target, without an explicit CPU:
new/old are544/879 processed instructions,234/223 slots and973/932 JIT bytes.
Unlike the explicit BPFv3 quotient-only component, this full-result fixture
gets larger. Its code size does not support a universal saving; native timing
was not measured. Three invalid controls pass in both BPF forms. Neither
checksums alone nor timing are used as a correctness claim.

Two complete-object dump loads and the controller's two copies admit, each
with143 functions and372 writer rows. The new component has23991 JIT bytes.
RT's existing BusyBox controller publishes the same135 bindings(93 logic/42
stubs) with one journal, zero observers/errors and540 matching entry records,
then restores native. No source hit, active-set growth, whole827 switch or
per-call cost is claimed; RT owns that milestone.

The retained image still contains its historical2048-subprogram compare;
upstream parent256. [Binary evidence](verifier-limit.csv) preserves that limit.
No check or limit is changed here, but these loads remain diagnostic pending
a coherent256-cap replay. The complete native/compiled speed goal stays open.

Finished raw output was retired after analysis/CSV push and zero readers;
[retirement record](cleanup.md). Owned `.build` trees remain0.
