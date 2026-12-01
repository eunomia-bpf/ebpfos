# Guarded joins of typed callback targets

## Question and generic repair

Can an own-body callback retain its original typed field/formal protocol
when the source joins several NULL-checked targets? clockevents_switch_state
selects four separately checked callback fields through one PHI. The previous
owner predicate recognized a directly called field load and missed this form.

Extend the existing callback-owner/input derivation across PHI and select
nodes. Each selected source alternative must retain a NULL proof from its
actual incoming edge, selector or the joined target's original NULL guard.
Use the existing branch-condition helpers; a reload cannot borrow another
load's guard. A literal NULL alternative contributes no target when that
selected value is ruled out by the source guard. Cycles, integer encodings
and unknown or incompletely typed alternatives supply no inferred contract.

Every surviving leaf must be an original typed callback formal or a bounded
callback field in an incoming source record. Owner derivation still requires
an actual field of that owner and its existing bounded-access/owner-guard
proof. Data arguments forwarded to a joined callback must match the identical
complete source record at that parameter in every surviving prototype.
Scalar-only buffers and explicit roles retain their existing contracts.

The output is the existing checked source-B typed-object requirement.
It adds no LLVM nonnull assumption, field non-NULL invariant, writer/lifetime
grant, target enumeration, Native effect or ordinary-path instruction.
The compiler still emits every function for the compiler/verifier/JIT to
decide. This is C only: own-body indirect calls and callbacks passed to
direct callees. No deeper callback target chain, T or variadic work is taken.

## E9 first, then the whole C cohort

E9 finishes first with **3 -> 3 verified / 250**, no newly verified or lost
functions. All 271 configured loads per arm have receipts; emitted objects
are byte-identical. The sample retains 211 trusted and 36 pipeline failures,
including its seven callx target refusals. The extra 25 targets retain
21 trusted and four absent definitions.

The fixed whole C cohort contains all 212 original unsized callback roots
and 98 original callx-target roots. All 620 canonical attempts have fresh
receipts, including pipeline failures.

| Fixed 310-root outcome | Before | After |
| --- | ---: | ---: |
| Callx target refusal | 73 | 72 |
| verified | 7 | 7 |
| trusted | 268 | 268 |
| pipeline_bug | 35 | 35 |
| native | 0 | 0 |
| Field-authority refusal | 4 | 5 |
| Pointer-bearing-record buffer refusal | 4 | 4 |

**Newly verified: 0; lost verified: 0.** This is scoped compiler feedback,
not a new whole-image M2 share. All 310 executable section sets match;
308 whole objects match.

clockevents_switch_state replaces generated arg:nonnull with arg:trusted
on argument 0 and clears its deciding callx refusal. Its next rejection is:
pointer store: field authority missing for func#0 type=35908 off=76 size=4.
That W-owned check remains intact; changing an earlier barrier is not proof
that every later call, write or publication obligation passed.

cpupri_find_fitness likewise gains the exact data-object role on argument 1,
through a joined callback protocol. Its pipeline failure remains in both
arms and earns no verifier or admission credit. These are the only two
objects with changed metadata. The other deciding categories remain
unchanged: Native call contracts 120, pointer provenance 50, ownership six,
BTF prototypes seven and the remaining small classes recorded in config.json.

## Focused validation

The existing host harness passes **68 controls**, with instructions, existing
roles, descriptor idempotence and LLVM nonnull facts preserved. New controls
cover guarded PHI/select joins, a guarded NULL alternative, a missing edge
guard, a guard on a different reload, an integer alternative, a cyclic PHI,
data forwarded through a joined prototype, and an erased data-pointer arm.
The previous 59 controls pass; no new host pytest item is added.

The existing KVM callback-owner check passes **30 load controls**:
16 preceding Native-entry controls, four joined-owner caller controls and
ten joined-data caller controls. The accepted literal-NULL owner caller
changes from a callx target refusal to a successful ordinary program load.
Valid current-task producers change from the byte-view boundary refusal
to successful loads with a joined callback/data protocol. Scalar addresses,
NULL data and an incompatible Native callback retain rejection. Native-entry
EOPNOTSUPP controls remain unchanged.

Only the original accepted NULL/early-return fixture executes: **256**
synthetic runs retain results zero and 17. Joined data callers remain
load-only. No Native target executes, nothing attaches, and ordinary
program loading does not establish component publication. Fixture loads
and executions are not Linux-definition admission gains.

## Setup, limits and cleanup

Both compiler arms share a current committed-main SDK at
ad64203336a05f1b5cab5f4044e36fbee3753dea, the same preprocessing capture and retained modified
LLVM 18 BPF backend. The baseline restores the preceding owner/input
predicate from its saved header; the candidate contains this join repair.
The source Native49 load IR, real provider objects, frame/pool preparation
and original verified-then-trusted loader route remain common.

The common retained kernel is the preceding callback-data image with
repair b063a45c7 and its recorded shared-source overlay. Its established E9
BTF encoder/completer describes 3436 original storage views. Ablation and
PLT are disabled. These paired inputs are pinned; no fresh complete
current-main Native49 build, full make test or tools.eval measure was run.

Config.json records images, source/header captures, actual frontend/link
commands, source selection and every replay recipe. Raw load receipts are
under results/vabi-callback-joins-2026-11-04. No separate verifier,
binding pipeline, manual production annotation or function/type-name rule
was introduced. Field authority and the Native/provenance workstreams remain
separate obligations.

Cleanup reclaimed **3403460608 allocated bytes**:
60698624 from finished unreferenced owned
IR compression, 3314679808 from
byte-identical immutable C artifacts while preserving named paths, and
28082176 from finished scratch. No owned
job remains; no peer scratch was removed.

The target rejection count falls, so continue C protocols for the remaining
72 direct callx target refusals. Keep T and variadic work stopped.
