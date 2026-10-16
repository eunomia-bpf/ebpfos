# Non-integer array failure exits

Raw `results/proto-sched-array-terminal-checks-20261016-01/` records the scan,
source changes, before/after preparation, host controls and KVM output. The
existing prototype READMEs were checked first: fixed-array bounds in integer
interfaces and per-CPU instruction offsets were measured, but these skipped
return interfaces were not.

The baseline is the [matched 827-original comparison](../sched-matched-proof-checks/README.md),
not the newer mutable WK compiler. It has 778 compiled units, 150 admissions
without the inserted NULL/backedge passes and 272 with them. The separate
five-rule census has 283 under another preparation; no combined count is
claimed here. The 49 old compilation exclusions remain visible.

## Exact compiler shape

Reuse the earlier IR-array recognition: a zero first GEP index, exactly one
variable index into an actual fixed array, non-stack storage and an ordinary
load/store. Limit extent to 64 and require an index at least seven bits wide;
this prevents treating sign-extended narrow GEP indices as nonnegative case
numbers. Match only interfaces the existing integer-error rule skips. No
function name, invented extent, pointer promotion or guessed CPU count enters
the decision.

Split immediately before the memory access, after every earlier source effect.
Switch on the original unscaled index. Each valid case clones the GEP with
that index constant, then clones the original operation, retaining type,
width, alignment, volatility and metadata. A load's values join with a PHI;
execution resumes just after the old access. Delete the old variable GEP only
when no other user needs it. An escaped address remains unchanged. The default
calls the existing terminal instruction and is unreachable afterward. Keep the
function's original result type and normal returns. Invalidate function effect
attributes that the new failure edge no longer satisfies.

Ten host controls cover void stores, Boolean loads, pointer loads, the unchanged
integer rule, fixed indices, private stack storage, excessive extent, narrow
indices, escaped addresses and repeat stability. The metadata/volatile checks
exercise access preservation; the pointer PHI does not establish verifier
provenance. None of these private host fixtures is loaded or executed.


## Preparation diagnostics

The first after form loads 104 programs before its paired control preparation
stops at raw ELF hash mismatches. The runner had omitted the recorded native
registration list; it is restored byte-for-byte before the paired run. Both
initial hash-refused control attempts have no KVM result. All 104 initial after
loads remain separately recorded and excluded from the final comparison.

Restoring that list does not explain the raw identity differences. Three llc
runs on identical driver bitcode produce two ELF hashes. Their instruction,
relocation and other sections are identical; only `.BTF` differs, with 880
changed bytes of type references/numbering in the examined pair. No whole-type
graph equivalence is asserted from that byte comparison. The original-path
replay also fails to restore the old hash. Keep raw identities as observations,
use the same recorded compiler inputs, and freshly check every affected before
program. Unaffected old programs are retained as earlier witnesses, rather
than re-emitted with new type numbering. The final before statuses must match
the complete prior table. [Repeated emissions](codegen-repeats.csv).

A scratch-archive attempt overlaps an unintended replay and stops when a
transient directory disappears. Its partial archive, persistent command logs,
representative mismatched IR/ELF, complete initial KVM output and scope note
remain under `attempts/`, `path-diagnostic/` and `repeat-diagnostic/`. This host
failure supplies no admission or execution credit. The corrected run has its
own ordinary loads. [Attempts and exclusions](attempts.csv).

## Measured result

**272→272/827 own-body admissions: zero gains and zero losses.** The no-NULL/
backedge-pass reference remains 150. Checked mode retains 351 rejections,
155 unexamined bodies and 49 compilation exclusions. The fresh before statuses
match every original's preceding status. There are 208 corrected ordinary
loads in four KVM groups, 158 retained instruction-stat records at the unchanged
1,000,000 limit, no truncated logs and no complete program loads among this
selected failing set. Independently checked earlier globals still count only
within their declared contracts. Programs have at most 54 functions.

Six changed bodies have different first diagnostics, two keep their earlier
rejections and four remain unexamined. `set_load_weight` reaches a missing
`task_struct` write permission: type68271, offset136, eight bytes. Running the
frozen normal source-write compiler on both original and transformed units
yields zero rows. No new permission is supplied. U needs the original writer
facts carried through this build; current product repairs are not remeasured.
[Writer diagnostic](writer-diagnostic.csv).

`housekeeping_cpumask` reaches the pointer-return restriction;
`housekeeping_test_cpu` reaches another CPU-mask variable offset.
`update_rq_clock` and `dl_task_offline_migration` reach unbounded arithmetic on
a per-CPU pointer. A bounds check constrains which offset-table element is
loaded; it does not constrain that element's scalar value or establish a
valid per-CPU object. P/U's typed instance lowering is the relevant next input.
`wake_up_if_idle` now rejects subtracting a pointer from a scalar. These are
observed diagnostic changes, not six independently priced compiler fixes.

Code grows materially without an admission gain: source-function ELF BPF
slots are 57→510 (`set_load_weight`), 79→169 (`update_rq_clock`), 1035→1305
(`cpu_attach_domain`) and 20→40 (`housekeeping_cpumask`). These are static
slots before verifier expansion, not executed-instruction counts or timings.
Keep this rule diagnostic until the remaining source/type facts and failure
policy are available. The twelve guarded bodies cannot be timed as admitted
functions because they remain refused or unexamined.

The scan finds 18 accesses in 12 units, generating 210 constant access copies.
All 18 source sites are reads: no source store or field permission is added.
There are 119 affected linked roots; each form retains 15 existing
`__sched_setscheduler` ABI stops and prepares 104 programs. Before-program raw hashes are recorded against the preceding receipts.
The same selected source units, native definitions and frozen caller recipe
are retained; each affected control gets a fresh check. Unchanged witnesses come only from complete
programs whose selected units and providers are unaffected. A changed program's
old witness is invalidated even if the credited function itself is unchanged.
The fresh before verdicts must reproduce all 827 baseline statuses.

The ordinary checker still handles every NULL, range, type, source-write and
context obligation. The table separates named original-body checks from whole
program loads, source compilation and bodies never reached. No source function
executes in this experiment. No native differential, workload non-failure,
error propagation, closure or activation is established. Related earlier
array timing fixtures are linked without transferring their price to this
new terminal exit; new code sizes are not time estimates.

For U/V/P: this is the remaining error-interface branch of fixed-array
lowering. Keep original pointer facts and access metadata; guard before the
operation, not merely at a speculatable address calculation. A later trust,
object extent or context refusal still needs its own source/interface fact.
The terminal policy remains diagnostic and must not silently become normal
Linux completion.

The unchanged boot image SHA256 is
`4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a`,
vmlinux `30e391a06231dfe5bf6ee46aaaea9f0346027cc45f8e614d5f73120bdc3442bb`.
Frozen loader/linker/driver and the original field table are WK062409Z's exact
retained artifacts. The image retains approved generic typed-store/argument
checks and a historical 2,048-subprogram cap. No checker/JIT/limit is changed;
the measured objects need no capacity above upstream's 256.


After analysis and CSV push `acaecd780`, the completed raw tree was retired
(5,543 files; 1,268,486,144 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
