# Word extraction is an instruction-selection cost

Selecting ordinary BPF MOV32 removes seven instructions from cputime_adjust
and 13 from vruntime_eligible; the latter loses one spill slot. This answers
one compiler question on current RT inputs. There is no new per-call time or
whole-set speed ranking, and no inference from instruction counts to ns.

Raw: `results/proto-sched-word-extraction-width-20261016-01/`.
[Identities](identities.csv) record current RT independent objects/native ELF/
image and LLVM 18.1.3 BPFv4 outputs. These four names remain own-admitted in
WK's completed 032528Z table: 562 compiled /209 own-admitted /75 closure-complete
of 827; all four are closure incomplete. RT prepared the retained205136Z
source artifacts independently; this is not a fresh whole-scheduler compile.
[Exact cohort](cohort.csv). No canonical IR, BTF or image is copied.

| Body | Native instructions | BPF JIT before→after | JIT bytes | Spill slots |
|---|---:|---:|---:|---:|
| cputime_adjust |61|177→170|614→580|7→7|
| vruntime_eligible |32|189→176|707→656|2→1|
| post_init_entity_util_avg |49|168→168|632→632|0→0|
| effective_cpu_util |44|165→165|615→615|1→1|

A plain truncation/extension, explicit +alu32 and the stock passthrough
intrinsic all leave the two shifts in LLVM 18. A true 32-bit arithmetic consumer
uses the narrow register form, but inserting a dummy consumer is unnecessary.
The C++ machine pass selects a real MOV32 for this exact projection. It finds
five/four sites in the first two bodies and none in the controls. [Exact shape](handoff.md).
All four baseline restarts reproduce RT's actual executable sections, so this
is a paired code-generation change on the same graph, not changed inputs.

All embedded source IR stays identical, as do other machine opcode counts at
the insertion point. Nine left/right shift pairs disappear. In final JIT code,
cputime loses ten 32-bit shifts, gains five 32-bit moves and has two fewer other
integer/copy instructions: net−7. Its14 stack accesses remain. vruntime loses
eight such shifts, gains four moves, loses two stack accesses and seven other
integer/copy instructions: net−13. Its frame falls 16→8B. Branch, condition,
trap, call and frame/save instruction counts remain unchanged in both bodies.
[Origins](origins.csv), [every instruction](instructions.csv), [all ordered edits](machine-edits.csv).
No source check, field access, native lock or saved loop state is deleted.

The complete matching native bodies and actual native callees are dumped.
A streaming read of the native ELF finds 20 direct incoming calls/tail jumps
from 14 callers; both complete caller CSVs retain all their instructions.
This is native code inspection, not a whole-image BPF batch. Native cputime
still needs one wide MUL/DIV; expanded arithmetic, including its old divider
loop, remains the largest gap. Both source lock calls stay. The two controls
retain two bpf_per_cpu_ptr calls apiece and their checked reads/NULL handling.
No blanket removal of these source/context operations is justified.

Twenty-four compiler controls pass: v3/v4 selection; disabled alu32/v1 refusal;
no redundant selection for an actual 32-bit consumer; shared-left-result,
signed-right,31-bit and unequal-shift refusals. The prototype uses ordinary
LLVM/BPF instructions before stock verification, never a private JIT or
post-verification bytecode editing. Ordinary source safety checks stay visible.

Final native/base/move KVM guests match all 8,192 records/65,536 full 64-bit
outputs per form. Eight operations cover nonzero upper input bits, low-word
addition, full products, comparisons and preserved arithmetic right shifts.
Final BTF IDs are nonzero; scalar proof work 65→59, BPF slots 51→48 and JIT
224→202B. This tests scalar projection semantics, not scheduler state or a
function-by-function Linux differential. An anonymous C++ map initially
refuses before verification. Unnamed context parameters then trigger optional
BTF rejection despite ordinary scalar execution. Named map/context repairs
preserve executable bytes and are the final evidence. The initial C helper
header error and all superseded outputs remain raw. A report regex initially
misses mixed-case machine opcode suffixes; corrected exact shift-count deltas
agree with the selector. No execution/code-generation changes from that fix.

The retained RT controller and a byte-reporting copy each publish/update/
restore these four native replacement-context objects under BusyBox with
CPU hotplug/RR work, one journal and zero errors. The reporting copy captures
all 8 compiled targets/four restored prefixes. Its only controller changes are
switch-time output, not source-call instrumentation. Both versions' native
entry E9 displacement resolves to the actual JIT target. The 20 native calls
remain unchanged and reach that entry, then one binding jump. Thus one extra
jump remains; this is not an exact direct-call or near-native timing claim.
The binding recipe retains old graphs; stop-machine publication confirmation
is not proof of no suspended old frame. Nine guests include diagnostic and
superseded scalar attempts. Main readback: 8 dump loads plus 8 switch copies.
An earlier retained-controller wave separately loads 8 copies. All24 scheduler
loads admit, each with two functions. No new hits or growth of RT's then-135 count. RT has since reported 139 linked entries in a separate run; this trial adds none to that count.

The initially selected dl_clear_root_domain fails its unmodified machine-file
restart with an unresolved may_goto label, before optimization output. Its
branch and exhausted successor are preserved; another admitted body replaces
it in the cohort. [Observed compiler transport limit](../../../../../archive/lessons/mir-roundtrip-inline-branch-labels.md).
The future rule belongs in the normal backend pipeline, not a serialized
machine-file product path. No product/kernel change was made. The image's
historical 2048-subprogram cap remains unchanged, upstream parent 256; these
loads are diagnostic, not upstream-cap replay. U/P receive the exact backend
shape, V the retained pointer/context obligations, RT the four-object recipe.
Near-native latency and complete compiled closure remain open.

[Finished raw output retired after push](cleanup.md); canonical inputs remain,
and PX2 owns no `.build` tree.
