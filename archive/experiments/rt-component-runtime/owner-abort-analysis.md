# Aborting an owner update while old calls finish

The compiled owner entry now exposes the existing C runtime's guarded reopen
operation. A rejected candidate can be discarded and the unchanged old binding
can resume while its old call finishes. Separate native/eBPF KVM executes eight
such aborts followed by eight successful replacements, preserving the child's
pending ticket and all source input. The corrected run and regression pass
180 comparisons.

## Compiled behavior

`RT_RUNTIME_REOPEN` calls `ebpfos_execution_reopen` under the inventory writer.
That existing operation checks the expected current code version and changes
only a closed binding's admission flag. Wrong versions return `ESTALE`; an
already open binding returns `EALREADY`. It does not restore a saved inventory,
publish another version, reset tickets or revoke old frames.

Each test trial loads a candidate, then holds caller A after the current parking
owner reserves a child prelude and writes A's private reply. Caller B receives
the occupied-entry error. The outer owner closes admission; A still blocks old
code retirement and replacement. The diagnostic changes one layout word in the
unpublished candidate's supplied contract. Selection and publication return
`EPROTO`. The compiled candidate bodies and owned layouts themselves remain
unchanged; this is a publication-contract fault, not a new layout migration.

The compiled runtime closes the unpublished candidate, refuses execution on its
retired descriptor and prevents its old handle from closing the current owner.
It then reopens the unchanged old binding with A still active. A second actual
old-owner call inspects the child and finds its reservation still pending.
Entry/exit markers identify the old implementation for both calls. Wrong and
duplicate abort requests cannot change that binding.

After re-closing admission and returning A, the runtime prepares a fresh
candidate, drains the old owner and publishes the new implementation. A delayed
abort naming the retired version returns `ESTALE`. The caller's saved ticket
still completes the child's unexecuted prelude through the new owner. No source
operation ran for that prelude. Accepted Linux operations continue through the
later management and parking replacements.

The test compares the child's entire control prefix before and after reopening,
and again across the successful replacement. It retains complete input records
and full object bytes throughout abort, re-entry, re-closure, publication and
completion. C compiled through the project pipeline makes all load, selection,
publication, close, execution and reopen decisions. C++ prepares objects and
arranges/observes the calls; Python orchestrates and extracts. No new KOperation,
kernel change, verifier rule or native runtime bridge is added.

## Execution and the logging repair

| Raw root under `results/` | Separate native/eBPF outcome per guest |
|---|---|
| `rt-owner-abort-20261013-01` | Execution passes; 17 owner loads but only nine owner load logs retained because a retry reused a filename |
| `rt-owner-abort-20261013-02` | Corrected primary pair; all 17 owner load logs retained separately |
| `rt-owner-abort-regression-20261013-01` | Previous owner replacement remains unchanged, without abort injection |

All three builds and six guests complete with zero unexpected execution errors.
The primary workflow loads/closes 17 owner programs, publishes nine times,
holds eight old calls, discards eight unpublished candidates and re-enters the
old owner eight times. There are 128 expected refusals and 258 whole-call marker
records. All distinct loaded programs retain one shared owner-state map.

The first primary wrote the rejected candidate and its retry to the same
`owner-code-<trial>-<slot>-verifier.log`. Eight earlier admission logs per guest
were overwritten and remain unavailable. The recorded program IDs, verdicts,
state histories and execution results survive; later logs do not reconstruct
the missing ones. The filename now includes the loaded reference's
non-repeating handle. The corrected pair retains a separate actual verifier
log for each load. The existing
[result-path collision lesson](../../lessons/workload-fixture-id-result-collision.md)
records the recurrence. No new lesson or rule is introduced.

Every workflow completes 153 inputs through 354 calls to the original Linux
`vm_stat_account` body, including 128 BusyBox-generated requests. Sixteen
private reservation tickets remain correct. Source programs load/close 17
times with 16 publications; management and parking each load/close/publish nine
times. Eight held replacements of each still preserve registration rollback
and storage-reference rotation. Final fields remain 226/13/17/144 in the
complete 1,216-byte private object.

[The extractor](extract_owner_abort.py) passes 71 fresh complete native/eBPF
stream comparisons, 34 preceding owner-replacement streams, 30 unchanged
child/source histories through abort, eight unchanged child executable-section
controls and 37 complete first/final histories after the logging repair.
Seventy-two abort records, 48 complete input/object snapshots, 32 child control
snapshots and 43 outer control records retain each trial individually. All 258
markers agree at entry and return. Each rejected candidate closes, each old
owner resumes, each pending child ticket survives and each later replacement
finishes. Both original Linux provider objects stay byte-identical.

The image is read in place from
`.build/p-native-source-prototypes-20261013/image/arch/x86/boot/bzImage`,
SHA-256 `533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
The four-CPU, 1-GiB guest reports Linux 7.1.8 #6 SMP PREEMPT with Clang/LLD
18.1.3. The retained compiler and seven lowering stages are unchanged. Twenty-one
adjacent `owner-abort-*.csv` files retain outcomes, traces, metadata, contracts,
complete source/input histories, timings and the missing-log limitation; each
is below 1 MB. All three raw roots remain compressed. Canonical IR, BTF and
image are reused in place; no whole-image batch runs.

## Measured costs and scope

| Corrected primary median, us | Native | Compiled |
|---|---:|---:|
| Reopen unchanged old owner | 1.540 | 7.055 |
| Discard unpublished candidate | 70.776 | 12.927 |
| Owner code publication | 1.440 | 6.545 |
| Owner code retirement | 9.691 | 14.931 |
| Whole ordinary source entry | 47.466 | 131.328 |

Reopen, discard, publication and retirement timings include the test-run
boundary and controller transport; they exclude candidate preparation and the
intentional hold. Candidate preparation in this mode sums both candidate loads.
Whole-entry timings and shared-host scheduling do not isolate source-call cost
or a causal performance delta. Source calls remain directly bound with
unchanged provider and child executable bytes; this step adds no lookup on
those calls.

The owner entry now has 1,295 bytecode slots, eight function records and 2,976
processed verifier instructions, compared with 1,247 slots/2,892 processed before
the reopen command. Management and parking remain 11,074/1,663, source roots
371/359. Every retained admission uses the unchanged 1,000,000-instruction limit.
The corrected primary retains all 17 owner load logs per guest; the first
primary's unavailable logs are not inferred from these counts.

This abort never makes a candidate runnable and never changes an owned layout
or restores source fields. It establishes no recovery for partial instruction
patches, an escaped published reference or an active migrator still writing
recovered fields. The
[active migration-owner lesson](../../lessons/migration-undo-value-validity.md)
retains the counterexamples for that different boundary. The earlier allocator
layout migration and inverse remain recorded; no fresh layout-change guest is
claimed here.

The outer owner implementation remains fixed, and the inventories and entry
transport are supplied privately. Arbitrary real caller/alias/producer closure,
IRQ/NMI/device participation and all-eBPF boot remain open. Live BusyBox entry
replacement stays zero, and this step adds no original Linux admission. Native
Linux and compiled bodies run in separate oracle and compiled guests.

```sh
python3 archive/experiments/rt-component-runtime/run_load.py --owner-abort --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-OWNER-ABORT
python3 archive/experiments/rt-component-runtime/run_load.py --owner-handover --libbpf .build/v-container-kernel-check-20261012/tools/bpf/resolve_btfids/libbpf/libbpf.a --out results/RT-OWNER-ABORT-REGRESSION
python3 archive/experiments/rt-component-runtime/extract_owner_abort.py --run results/RT-OWNER-ABORT --regression results/RT-OWNER-ABORT-REGRESSION
```
