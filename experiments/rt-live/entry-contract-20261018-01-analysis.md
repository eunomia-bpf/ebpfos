# Scalar storage views close an entry-contract subset

Raw: `results/rt-entry-contract-20261018-01/`.

The historical709-entry `entry_check` class has220 argument-zero stops;one was
already linked elsewhere. This scoped replay offers the remaining219 original
source bodies,without a whole-image eBPF batch. There are216 compilations and214
complete KVM source admissions. Three compiler assembly requirements and two
admission failures remain explicit. On the same214 admitted objects,the strict
entry ABI refuses all214;the scalar-span rule prepares five.
[All219 outcomes](../../archive/experiments/rt-live/entry-contract-20261018-01-data/all-219-outcomes.csv),
[exact type-chain comparison](../../archive/experiments/rt-live/entry-contract-20261018-01-data/abi-comparison.csv).

The generic cold contract accepts a compiled fixed byte-array pointer only when
its span fits entirely inside a known native scalar-only storage graph. It
rejects native pointer fields,unknown or flexible storage,qualifiers,type and
field tags,and oversized spans. It applies to inputs only;pointer results are
unchanged. Host emission and the actual L1 cold linker use the same rule.
Eleven positive/negative controls exercise both implementations;configured
function_entries compilation passes. Kernel `5e3a59431` and parent `a22214629`
landed this rule. No verifier semantics,budget,KOperation or per-call instruction
changes. [Controls](../../archive/experiments/rt-live/entry-contract-20261018-01-data/controls.csv).

The largest remaining subset is183 trace callbacks whose native argument is
void* while the compiled argument requires a specific pointer-bearing record.
The native prototype alone does not establish that stronger requirement. They
remain refused;matching register width is insufficient. Other residuals include
oversized byte views and erased/changed typed pointers. The CSV retains every
native/compiled type chain rather than treating them as harmless spelling
changes. A different old entry-tool binary sometimes chooses a different first
refusal;the controlled comparison uses matching diagnostic-tool sources on both
sides and compares the same214 objects.

A fresh L1 image contains the cold rule and the already-landed task support.
Retargeting all five newly compatible original bodies against this image yields
four complete admissions:fixup_vdso_exception stops on a real task_struct layout
mismatch. lockref_put_return admits but has no usable native entry trace site.
The other three prepare and are offered together by the documented shared
`tools/rt.py batch --interface named --guest-jobs 2 --sample-size 3 --count-only`
interface. is_endbr fails replacement loading at an existing instruction's
syscall-only registration filter;that class is handled in the
[separate runtime repair](runtime-refusal-20261018-01-analysis.md).
[Every outcome](../../archive/experiments/rt-live/entry-contract-20261018-01-data/outcomes.csv),
[image identities](../../archive/experiments/rt-live/entry-contract-20261018-01-data/identities.csv).

Two functions link together:chacha_permute andtty_termios_encode_baud_rate.
Their actual native entries point directly at the checked compiled bodies.
One common journal switches2→0→2→0,with ten decoded entry-byte checks and exact
restoration. Five workload windows in the replacement guest match the separate
native boot byte for byte,including CPU offline/online,scheduler worker checks
and ordinary BusyBox file/shell operations. The removable observer records634
compiled chacha_permute calls and zero tty calls. Zero is retained explicitly;
linking the tty body does not establish its execution.
[Functions](../../archive/experiments/rt-live/entry-contract-20261018-01-data/live/functions.csv),
[commands](../../archive/experiments/rt-live/entry-contract-20261018-01-data/live/named-commands.csv),
[workload hashes](../../archive/experiments/rt-live/entry-contract-20261018-01-data/live/named-workload.csv),
[entry bytes](../../archive/experiments/rt-live/entry-contract-20261018-01-data/live/entry-bytes.csv).

The frozen whole-image source union grows3,418→3,420 (+2 own-entry names).
This is a union of scoped KVM cohorts,not3,420 functions simultaneously active
in one kernel. Guest staging/boot/execution/export takes16.709s:431 new links/hour
within that stage only,excluding image build,compilation/admission and readback.
Per-function differential equivalence and per-call median/tail remain unmeasured;
no timing study was added. The six workload windows establish only this bounded
joint differential. PoCs5/6 remain unaccepted;no new shared-state compatibility,
layout migration,state/effect rollback or usefulness result is claimed.
[Headline](../../archive/experiments/rt-live/entry-contract-20261018-01-data/headline.csv),
[throughput scope](../../archive/experiments/rt-live/entry-contract-20261018-01-data/throughput.csv),
[common checked readback](../../archive/experiments/rt-live/entry-contract-20261018-01-data/live/readback.csv).

The historical338 missing-entry names are reported separately. One now has
own-entry evidence elsewhere;seven have a direct caller in the checked linked
union according to the original static source call graph. That establishes a
caller dependency connection,not retained inlined-body execution. The other
331 have no linked direct caller in this graph. No missing-entry name is added
to the own-entry or witnessed count on this basis;inlined-body retention and
execution are unestablished for this report.
[Per-name caller connections](../../archive/experiments/rt-live/entry-contract-20261018-01-data/missing-entry-caller-coverage.csv),
[separate summary](../../archive/experiments/rt-live/entry-contract-20261018-01-data/missing-entry-summary.csv).

After KVM evidence commit `a2f1b0218` was pushed,retirement removed30,493 files
and1,249,472,512 summed allocated path bytes (not net freed). The completed
owned image build,compiled objects and raw run outputs are retired. Active
compiler/runtime tools,the frozen shared framework and native-unit metadata
remain for the next scoped runtime repair;the small source-union input remains
until its caller-connection extract is pushed. Two RT build roots remain,each
under3GB. [Retirement](../../archive/experiments/rt-live/entry-contract-20261018-01-data/retirement.csv).

The209 residual ABI refusals on the matched214-object host comparison separate
into192 native void pointers requiring stronger compiled pointer contracts
(including183 trace callbacks),ten incompatible/oversized fixed views,and seven
compiled void-pointer erasures. These remain refusals rather than widening
entry contracts from register width alone.
[Residual classes](../../archive/experiments/rt-live/entry-contract-20261018-01-data/residual-abi-classes.csv).
