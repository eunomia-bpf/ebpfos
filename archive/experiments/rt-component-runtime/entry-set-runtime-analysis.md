# Independently loading and retiring the compiled runtime

The runtime that owns the complete allocator entry set now has a separate,
admitted handover and actual independently loaded program references. Separate
native/eBPF KVM runs match **nine runtime loads/closes, eight replacements,
four held runtime calls and four saved migration continuations**. Every old
call or continuation finishes through its original runtime before publication
and descriptor retirement. The allocator retains **152 accepted/completed inputs
and 304 original Linux calls**. Live BusyBox replacement remains zero.

## Target and preparation

This step continues the admitted `pcpu_block_update` component and its
[complete-entry input and layout protocol](entry-set-arrivals-analysis.md).
The replacement target is its entire compiled manager closure: loading,
execution/drain inspection, typed selection, registration journals, generated
32/40-byte migration, cancellation/publication and arrival handling. Previously
that manager remained loaded by bootstrap libbpf for the whole test. This step
owns its actual loaded descriptors through product C and closes every superseded
manager graph while source data and pending input remain live.

Each runtime version is one independently prepared BPF object with one actual
root, `rt_entry_set_manager`, and its direct subprogram closure. Both implement
the same policy and unchanged metadata layouts; diagnostic before/after tags
identify which actual runtime executes a command. The source allocator objects
and both layout-specific providers remain byte-identical to the preceding
pushed run. No ordinary Linux call acquires a runtime switching lookup or counter.

The C++ BTF contract tool gains `--storage-type TYPE` for explicitly exported
storage outside a callable prototype. The runtime root's real symbol and BTF
prototype are combined with versions of `rt_entry_set_data`, `pcpu_block_md`,
`pcpu_block_md_v2` and the diagnostic hold record. This makes reuse of those
actual maps a type-version obligation. Names are supplied by this complete
private fixture; they do not discover general owners, aliases or users and
supply no verifier authority. Equivalent named definitions from linked C units
produce one canonical version; absent or conflicting definitions refuse.

Host diagnostics demonstrate the distinction: two equal-size globals with
reordered fields have the same entry prototype and the same old contract when
storage is omitted, but different layout contracts when the owned type is
included. A missing type refuses. These fixtures are never executed as Linux
replacements; they are evidence about the C++ contract tool, not KVM admission.
The actual runtime versions have matching callable and all supplied storage
contracts before their real publication.

## Independent compiled handover

[entry_set_runtime.c](entry_set_runtime.c) has separate stable storage and calls
only the already landed product `load`, `program`, `execution`, `drain` and
`link` C. It has no call or data relocation into the changing manager, allocator,
journal or migration code. The changing manager has no call/data dependency on
the handover. The extractor checks both lowered IR closures. Storage record
layouts in the handover stay unchanged, and it is retained for this whole run;
replacing this handover and its own dependencies is not tested.

Stock program-load helpers admit each complete runtime root and return its
owned descriptor. A monotone load handle, separate admission binding, two
execution slots and fresh complete scans control publication and retirement.
Saved handles distinguish ownership from a reusable descriptor number. The
serialized owner supplies the complete runtime entry/actor and future-command
membership. Prepared instruction/function buffers are test transport resources,
not product verifier budgets or runtime capacity limits.

The diagnostic C++ entry boundary reserves a selected runtime segment through
the independent compiled handover, runs its actual root, and feeds back a scalar
continuation disposition produced by that root. It keeps no native replacement
policy. Each command returns with either no unfinished runtime work or the
existing typed migration cursor/journal at a defined restart point. The latter
retains the same slot as a saved return; subsequent commands resume that slot
through the old descriptor even when new runtime admission is closed. The
independent handover does not inspect the migration cursor, journal or source
storage. It clears the holder only after the old runtime's actual abort or
publication returns with no continuation.

This is typed migration-command re-entry, not movement of an arbitrary saved
stack/register frame to new code. The L1 task dispatcher, complete kernel
continuation/producer discovery and live caller binding remain open. The native
guest executes the same policy as native C and original allocator algorithm;
the compiled guest executes all policy as verified eBPF. Native/eBPF coexistence
routing is not introduced.

## Actual KVM schedule

Eight trials alternate runtime variants and allocator layouts under the same
128-request BusyBox workload:

- Even trials start a real old runtime syscall that holds before returning.
  An old allocator call is also actually held and another input is waiting.
  The independent handover closes runtime admission. The executing record
  makes scan/publication return `EBUSY`; closing the current descriptor refuses;
  a new runtime entry returns `EAGAIN` without changing its slot. Release and
  join the old syscall before dropping its execution holder. Its before/after
  tags and result identify the old version throughout.
- Odd trials begin actual allocator migration, then return with the runtime
  segment saved and its cursor/journal unfinished. Closing runtime admission
  again refuses drain, publication and retirement. The saved segment resumes
  the old runtime for candidate-close refusal, incomplete-publication refusal,
  generated copying and cancellation. The actual copied cancellation preserves
  completed allocator state and waiting input. Only its terminal return clears
  the saved runtime holder.
- A complete fresh runtime scan follows actual completion. A legal resume with
  a stale incarnation refuses under the writer and expires that zero result;
  publication must refuse `ESTALE`. A fresh scan permits the next typed runtime
  descriptor to publish. A new pending runtime entry invalidates the previous
  old zero. Fresh old-version inspection permits closing the entire old manager
  while preserving that replacement prelude. Descriptor queries confirm each
  old close; saved old ownership cannot close the replacement reference.
- New commands enter the replacement runtime on the same actual metadata and
  both allocator storage maps. The source protocol continues independent
  loading, migration/inverse refusal, cancellation, partial journal rollback,
  complete publication, old component retirement and exact input completion.
  Final removal closes the last runtime descriptor after all source component
  references and accepted operations have finished.

There are nine loaded/closed runtime roots including bootstrap, nine runtime
publications including bootstrap and 64 explicit runtime refusal controls.
The unchanged allocator protocol retains 26 loaded/closed source entries,
nine source publications, eight copied cancellations, eight partial-publication
rollbacks, four refused reverse migrations, 32 stale/wrong-set migration commands,
150 stale input claims and 300 stale completion commands. No residual target or
unexpected failure remains. Every normalized runtime control byte matches,
including 34 complete 584-byte control states; only owned numeric FDs are zeroed
in that control extract. Actual FDs, program IDs, code sizes and raw logs remain
in descriptor observations. Source input/object/journal/transaction streams
are compared without normalization.

## Evidence and admission

Successful raw: `results/rt-entry-set-runtime-20261013-03/`. Both controllers and
BusyBox producers exit zero. Native and compiled streams match 152 unique
operations, 304 source calls, 696 arrival records, 58 complete objects,
44 migration transactions, 36 journals, 34 source set/inventory states and
34 runtime control states.

The independent compiled handover processes **1,391 instructions**. The two
actual runtime closures process **10,225 / 10,227 instructions** and have
5,066 / 5,067 final slots, 38 functions and 28,396 / 28,401 JIT bytes. Nine real
runtime load logs per guest remain. Source roots still use 498/500 submitted
instructions, 516/518 kernel slots, four functions and 2,138/2,150 JIT bytes.
The diagnostic loop expansion accounts for 18 additional source slots. All
verifier limits stay unchanged, including the 1,000,000 work limit. Descriptor
close is an executable-reference observation, not proof of physical JIT reclaim.

Both guests have four CPUs and 1 GiB on the existing L1 Linux 7.1.8 SMP PREEMPT
image built with Clang/LLD 18.1.3. Image SHA256:
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
The retained packed-layout compiler is used through the project pipeline.
No new KOperation, declared-native entry, kernel/verifier change or whole-image
batch is added. Canonical IR, BTF, image, headers and libbpf are read in place.
Complete source snapshots, objects, contracts, generated migration, commands,
serial logs and verifier output are compressed under each run.

Actual filtered Linux traces contain 12,866 native / 13,385 compiled allocator
calls, including 8,862 / 8,767 BusyBox calls, without a recorded `LOST`. Those
native workload paths are distinct from the 304 private component source calls.
WK's completed report at the start of this step had 55/1,012 admitted
BusyBox paths; it establishes no live replacement share here; real allocator caller/context and per-CPU placement remain open.

## Observed timing

Medians below include the test-run boundary and manager metadata observation.
Native and compiled guests run separately on a shared host; these numbers supply
no causal cross-run optimization claim.

| Phase | Native median | Compiled median | Samples |
|---|---:|---:|---:|
| Runtime preparation, actual admission and descriptor acquisition | 166.3033565 ms | 143.657596 ms | 8 |
| Runtime publication command | 1.370 us | 6.655 us | 8 |
| Old runtime descriptor retirement command | 85.697 us | 89.3775 us | 8 |
| Allocator migration begin command | 4.7155 us | 25.2105 us | 8 |
| Allocator actual one-object copy command | 3.445 us | 18.885 us | 8 |
| Complete allocator publication command | 3.855 us | 24.8505 us | 8 |
| Allocator closed interval through publication | 959.938 us | 1,943.0415 us | 8 |
| Accepted ordinary source entry | 80.0865 us | 420.216 us | 128 |

Runtime publication excludes old work's prior drain time. Preparation includes
BTF/maps, actual stock verification and log collection. Source command timings
now include the runtime entry or saved-continuation boundary; the closed interval
also includes cancellation, failure controls and, on odd trials, runtime
publication. Accepted ordinary timings include input, stale/replay checks,
runtime boundary commands, transport, target checks and CSV writes; compiled
maximum is 9.887399 ms. These are not bare-call or zero-overhead measurements.
Original Linux bodies and direct calls are byte-identical to the prior run.

## Failures and regression

`results/rt-entry-set-runtime-20261013-01/` is host-only. The first explicit
storage collector calls strict `oneLayout` and aborts on equivalent declarations
of `pcpu_block_md` in linked fixture/generated units. Merging identical canonical
versions as the function-interface collector already does repairs preparation;
missing/conflicting definitions still refuse. No guest ran. The existing
[BTF record lesson](../../lessons/signature-btf-records.md) records the trap.

`results/rt-entry-set-runtime-20261013-02/` runs native only. The expired-zero
control uses unsupported saved-return→empty, which returns `EINVAL` before
writer acquisition. Its scan is still fresh and publication correctly succeeds;
a second publication then returns `EINVAL` because the reference is published.
Eight such three-error sequences produce 24 diagnostic failures. Nine runtime
loads/closes and all 152 input completions still finish, but controller exit 12
causes producer cleanup (143); no compiled guest runs. The repair uses legal
saved-return→executing with a stale incarnation, preserves the slot and expires
the scan under the writer. Runtime semantics and verifier budgets are unchanged.
The [phase-specific oracle lesson](../../lessons/protocol-oracle-phase-state.md)
retains this distinction.

The host-only contract fixture first fails because its global symbol `license`
collides with the `license` section. Its failed `compile1.log.gz` and work remain
under the successful run's `storage-contract-tests/`; renaming the diagnostic
symbol gives `storage-contract-tests-02/` with all three checks passed. No guest
or runtime object changes. This is the existing
[license-symbol trap](../../lessons/px2-bpf-license-symbol.md).

The unchanged `--arrivals` regression runs under
`results/rt-entry-set-runtime-regression-20261013-01/`. Both guests pass, and all
11 complete source/input/set/object/journal/transaction/verdict streams equal
`results/rt-entry-set-arrivals-20261013-02/`. No broader test is repeated after
these required checks pass. Expanded failed work is compressed after this
analysis and CSV are pushed; raw output remains retained.

[Results](entry-set-runtime-results.csv), [runtime state](entry-set-runtime-runtime.csv),
[actual programs](entry-set-runtime-programs.csv), [admission](entry-set-runtime-verifier.csv),
[operations](entry-set-runtime-operations.csv), [inputs](entry-set-runtime-arrivals.csv),
[objects](entry-set-runtime-state.csv), [journals](entry-set-runtime-effects.csv),
[transactions](entry-set-runtime-migrations.csv), [source sets](entry-set-runtime-sets.csv),
[outputs](entry-set-runtime-cases.csv), [contracts](entry-set-runtime-runtime-contracts.csv),
[contract checks](entry-set-runtime-contract-checks.csv), [attempts](entry-set-runtime-attempts.csv),
[timings](entry-set-runtime-timings.csv), [medians](entry-set-runtime-measurements.csv),
[traces](entry-set-runtime-trace.csv), [metadata](entry-set-runtime-metadata.csv),
[schema](entry-set-runtime-schema.csv), [context](entry-set-runtime-context.csv)
and [regression](entry-set-runtime-regression.csv) retain small committed data.
Every CSV is at most 1 MB. General direct-call patching, all kernel execution
contexts/aliases/producers, source effects/continuations, runtime record layout
migration, physical reclamation and live BusyBox binding remain open.

```sh
python3 archive/experiments/rt-component-runtime/run_entry_set.py --runtime-handover --out results/NEW-RUN
python3 archive/experiments/rt-component-runtime/test_runtime_storage_contract.py --run results/NEW-RUN
python3 archive/experiments/rt-component-runtime/run_entry_set.py --arrivals --out results/NEW-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_entry_set_runtime.py \
  --run results/NEW-RUN --host-failure results/rt-entry-set-runtime-20261013-01 \
  --native-failure results/rt-entry-set-runtime-20261013-02 --regression results/NEW-REGRESSION
```
