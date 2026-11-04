# Cancelled BusyBox publication retains inverse progress

The compiled runtime can now cancel a paused compatible update and return
between inverse operations. The four existing components still contain
thirteen original Linux entries. Eight cancellation trials cover every
unfinished prefix of the eight-entry component. Seven deliberately damaged
inverse descriptors cause real typed update refusals; repairing only the
bad descriptor lets recovery finish. All completed BusyBox file writes remain.
Separate native/compiled KVM passes **409 current checks**: 86 new recovery
checks plus the preceding 323. [The check summary](../../../archive/experiments/rt-component-runtime/native-entry/recovery-data/checks-summary.csv)
retains their scopes.

## Product behavior

`tracing_set_update_cancel` checks the saved transaction token and UPDATING
state before marking RECOVERY with ECANCELED. It changes no binding. A later
forward step refuses; a delayed cancellation cannot affect a newer transaction.
`tracing_set_update_recover_step` checks the same token and reverses one
completed binding, in reverse order, using the saved old descriptor. It
returns 1 with a retained prefix, 0 after recovery finishes, or the actual
inverse error while retaining the prefix and recovery state. Empty-prefix
cancellation also finishes without publishing a target. The group epoch does
not advance on cancellation or recovery; binding epochs retain their history.

The common inverse step also supports failed initial binding. Existing
synchronous recovery drives at most eight such steps. Its C subprogram stays
separate so its syscall argument structure does not enlarge a caller's frame
across another syscall. Runtime records remain 288 bytes; this step changes
neither their layout nor the source component layouts. There is one serialized
cold owner of the journals and all program descriptors. The component source
calls never inspect these recovery records.

## Actual failure and differential controls

Before cancellation, each trial calls the preceding recovery API while the
set is still UPDATING. It correctly returns EBUSY: an unfinished reservation
alone does not authorize an inverse. The new cancel operation records that
choice before any inverse. The test submits 128 actual compiled requests:
eight begins, 28 successful forward entry changes, eight cancellation marks,
29 successful inverse invocations including empty-prefix completion, seven
refused inverses, and 48 stale/state refusal controls. Every recorded request
retains group epoch 1 throughout these additional trials.

The fault is explicit test damage to a cold journal descriptor, using an
already loaded program with the wrong native entry type. The real L1
`BPF_LINK_UPDATE` returns EINVAL. The binding, prefix and entire damaged
journal remain byte-identical on refusal. BusyBox continues through the
compatible partially published graph. The controller then reads current
metadata and repairs only that saved descriptor; it restores no binding epoch,
source state, cursor or pre-update snapshot. The compiled inverse owns the
retry and exact reverse order. This is an observed refusal path, not a claim
that a valid retained descriptor spontaneously changed type.

Each successful inverse returns before the next is requested. The test
checks the exact surviving prefix and all restored target descriptors after
every step. At the end of each trial, the eight predecessor targets are back,
and the other three component journals are byte-unchanged. All 48 refused
state/token requests preserve every journal byte; 16 use stale tokens.

Native and compiled guests separately run 64 BusyBox operations that append a
line to a retained file, copy it, compare it, read its last line and remove
the copy. The compiled operations occur after forward entries, while an
inverse is refused, and after inverse entries. All 64 outputs and the final
64 retained lines match native Linux. This checks completed effects across
these compatible aborts; it does not register or migrate Linux timer/work
sources. The preceding 323 checks also execute on the current run, including
32 held switches, 24 failed-publication recoveries and 116 paused-prefix
workloads, plus the file/type/exec/mapping/allocator/wait differentials.

## Additional original considered

WK's completed `20261014T181433Z` open-boundary result admits
`__zone_watermark_ok` and its closure. It is a small allocator predicate,
without external source callees, assembly or source writes, reached from
real Linux allocation paths. The matching retained `mm/page_alloc.o` body
compiles with the existing pipeline, including its six-argument ABI and
loop representation. The selected source is unchanged.

Actual L1 entry 30957, prototype 16570, rejects after 213 processed
instructions under the unchanged 1,000,000 limit. Instruction 190 adds a
sign-extended, unbounded `highest_zoneidx` to the typed zone address before
accessing `lowmem_reserve`. The exact terminal message is retained in
[the candidate result](../../../archive/experiments/rt-component-runtime/native-entry/recovery-data/zone-candidate.csv):
`math between ptr_ pointer and register with unbounded min value is not allowed`.
The loader reports -22 and never attaches or executes the candidate. Native
BTF describes this index as `int`; it does not provide a bounded caller
contract. Adding a source guard, constraining a private packet, or assuming
that every caller passes a valid index would not establish this actual entry.
RT grants no zone replacement credit. Compiled caller contexts and their
range obligations remain necessary before this candidate can grow the share.

## Measurement and scope

The fresh preceding four-component publication mode passes **323 checks**
in `results/rt-recovery-stepped-regression-20261014-01/`; its five check
tables and per-entry timings use the `regression-` prefix. The shared initial
binding inverse also passes **83 fresh checks** in
`results/rt-recovery-bootstrap-20261014-01/`: actual EMFILE after one bind
reverses to ABSENT/epoch zero, restores its descriptor slot, and retries all
six entries at epoch one while retaining binding history. Its check, journal,
operation and timing tables use the `bootstrap-` prefix. Nested saved
119-check filesystem and 130-check rseq tables remain historical evidence.
The final raw pair is `results/rt-recovery-steps-20261014-02/`.
`results/rt-recovery-steps-20261014-01/` is a preliminary complete compiled
run with the same runtime operations and a single native output oracle;
the final controller expands native execution to all 64 operations and
compares retained operation counts as well as output. The preliminary
323 prior checks pass, but it is not the full new multiplicity differential.
Zone compilation-only preparation is `results/rt-zone-entry-20261014-01/`;
its actual load refusal is `results/rt-zone-entry-20261014-02/`. All raw
outputs and work archives are retained compressed.

The four-vCPU, 1 GiB guests reuse Linux 7.1.8 #6 and LLVM/Clang/LLD 18.1.3.
The L1 source is `afcb9745d94aecc2c106f8908342d2ff27172d3b`; bzImage SHA-256
is `a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`.
It contains the previously landed generic verifier extensions and typed
tracing replacement substrate; it is not an unmodified stock kernel or the
current WK image. Native Linux's original bodies execute separately from
replacement execution. No verifier semantics or budgets, kernel code,
compiler rule, native registration or KOperation change. No whole-image batch
or canonical IR/BTF/image copy is made. Only the active RT L1 input tree stays.

The actual manager admits at **3,031 processed instructions**, with the
unchanged 1,000,000 limit. [Per-request timing](../../../archive/experiments/rt-component-runtime/native-entry/recovery-data/timings.csv)
records a 21.925-microsecond cancellation median and 444.350 ms median
inverse invocation (29 samples, including empty-prefix completion). Successful
forward-entry median is 446.151 ms. These include request transport and
L1 quiescent waits; different source/workload schedules support no causal
speed comparison.

Individual inverses still wait synchronously for their old calls. This adds
re-entry between entries, with no wall-time bound or claimed total speedup.
Fresh records and compatible code are tested; complete source-effect ledgers,
all-user layout migration, independent cross-component call patching, arbitrary
source-frame transfer, owner-death recovery and physical reclamation remain
open. Runtime recovery is compiled C; C++ only drives, damages/repairs the
specified diagnostic descriptor, and observes results.
