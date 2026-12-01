# Repair stale entry layouts through the shared source pipeline

Raw: `results/rt-entry-classes-20261018-02/`.

**Two complete refusal classes add 34 checked links: 3,478 → 3,501 → 3,512.**
These are unions of scoped KVM cohorts, not one jointly active whole image.
The first 23-link result landed in `34b9bfd07`. The later shared readback is
**3,545**, including 33 separate P-workstream additions from `9b98522b4`; RT adds 34.
[Current scopes](../../archive/experiments/rt-live/entry-classes-20261018-02-data/current-scopes.csv),
[concurrent additions](../../archive/experiments/rt-live/entry-classes-20261018-02-data/concurrent-additions.csv).
No whole-image compilation or
admission batch runs here. [Class rounds](../../archive/experiments/rt-live/entry-classes-20261018-02-data/class-rounds.csv).

| Original refusal class | Offered | Compiled | Admitted | Prepared | Linked together | New links | Union |
|---|---:|---:|---:|---:|---:|---:|---:|
| source_prototype_layout | 55 | 54 | 36 | 23 | 23 | 23 | 3,501 |
| logical_argument_layout | 50 | 40 | 15 | 12 | 11 | 11 | 3,512 |

The initial read-only join groups all 663 remaining frozen entry refusals into
22 reasons. Its leading 214 argument-zero failures include 183 trace callbacks
whose compiled payload/lifetime contract is stronger than their native void
pointer. Register width equality cannot supply those facts. The next 83
register-limit cases are independently under P's current rule; RT proceeds
without waiting to both complete layout classes. After the RT and concurrent P
steps, 596 names from that frozen entry-refusal set remain unlinked.
Their [original reasons](../../archive/experiments/rt-live/entry-classes-20261018-02-data/entry-refusal-groups-after.csv)
stay distinct from the [latest measured source attempts](../../archive/experiments/rt-live/entry-classes-20261018-02-data/remaining-entry-names.csv). [All entry reasons](../../archive/experiments/rt-live/entry-classes-20261018-02-data/entry-refusal-groups.csv),
[all frozen classes](../../archive/experiments/rt-live/entry-classes-20261018-02-data/current-classes.csv).

The generic repair is the existing `tools/rt.py source --through run` factory:
replay unmodified, configured C with this execution image's committed source
headers and original declaration types, then use the same named entry service.
The native archive's symbol owner supplies each actual C TU, including
header-defined functions. No function-specific adapter, verifier relaxation,
new native boundary or per-function compiler rule is added. Old retained
producer layouts are not forced to match a different image. The source repair
landed in `c57073389`, `6bf1f4f3b`, `149ac5d67` and `6e42c0680`; these two runs
apply it to every name in the selected classes.

[Configured first sources](../../archive/experiments/rt-live/entry-classes-20261018-02-data/source-inputs.csv),
[configured second sources](../../archive/experiments/rt-live/entry-classes-20261018-02-data/logical/source-inputs.csv).
The system Clang/opt frontend is LLVM 18.1.3; BPF lowering uses the retained
componentizer bpf-codegen, not a claimed stock llc.

Both runs use kernel `ab1a7a3dd`, its existing 31 registered native functions,
and the retained rt-source-refresh image. Framework code is frozen from
`f896b6425e8bbc67a41a1c3d21868a93d477308f`, with entry tools rebuilt from that
committed snapshot; concurrent uncommitted entry-ABI changes are excluded.
The original 55 names resolve to 24 configured TUs, the next 50 to 20.
[First selection](../../archive/experiments/rt-live/entry-classes-20261018-02-data/class-selection.csv),
[second selection](../../archive/experiments/rt-live/entry-classes-20261018-02-data/logical/selection.csv).

The first named switch performs 23→0→23→0, with 115 matching entry-byte checks,
46 decoded replacement targets and all normal entries restored. The second
performs 11→0→11→0, with 55 checks, 22 decoded targets and complete restoration.
Both have zero controller errors. Twelve entries are prepared in the second
run; generic_llseek_cookie refuses at cold link with execution_context/-95.
Each run has six separate-native/replacement BusyBox windows with identical
425-byte output. The legacy four-column workload counter extracts zero rows
from this text workload; the six exact-output comparisons are the differential
evidence. [First readback](../../archive/experiments/rt-live/entry-classes-20261018-02-data/live/readback.csv),
[second readback](../../archive/experiments/rt-live/entry-classes-20261018-02-data/logical/live/readback.csv),
[first workload](../../archive/experiments/rt-live/entry-classes-20261018-02-data/live/named-workload.csv),
[second workload](../../archive/experiments/rt-live/entry-classes-20261018-02-data/logical/live/named-workload.csv).

Sixteen first-run temporary counters sample actual callers: rw_verify_area
executes 13,365 compiled calls; the other 15 have zero calls. All 11 sampled,
linked second-run entries have zero calls. A link is distinct from execution
or an individual differential. Per-call cost remains unmeasured for every new
entry. [First sampled calls](../../archive/experiments/rt-live/entry-classes-20261018-02-data/sample-coverage.csv),
[second sampled calls](../../archive/experiments/rt-live/entry-classes-20261018-02-data/logical/sample-coverage.csv).

The first class retains 32 refusals: 13 missing registered callees, 11 pointer
or nonscalar results, two pointer-store authority failures, and one each missing
patch site, register ABI lowering, nullable access, member-boundary access,
nonscalar verifier return and source snapshot header. The second retains 39:
19 missing registered callees, five aggregate-return backend stops, four invalid
memory accesses, three current_task initializer obligations, two pointer-store
field-authority failures, and one each unresolved indirect call, snapshot
header, pointer result, missing source/native entry, logical argument layout
and execution context. The remaining tty_port_link_wq layout check stays in
force; generic_setlease has missing_source_or_native_entry. All outcomes and
raw failures stay explicit; earlier own-body admissions are not reclassified
by this changed compilation context. [First outcomes](../../archive/experiments/rt-live/entry-classes-20261018-02-data/outcomes.csv),
[first normalized refusals](../../archive/experiments/rt-live/entry-classes-20261018-02-data/normalized-refusals.csv),
[second outcomes](../../archive/experiments/rt-live/entry-classes-20261018-02-data/logical/outcomes.csv),
[second normalized refusals](../../archive/experiments/rt-live/entry-classes-20261018-02-data/logical/normalized-refusals.csv).

The first pair of 4-GiB guests takes 28.92 seconds (2,863 new links/hour for
staging, boot, execution and export); compile through guest completion takes
201.43 seconds (411/hour). The second pair takes 23.32 seconds (1,698/hour),
or 139.10 seconds from source compilation (285/hour). Neither includes the
initial host tool builds. These are batch throughput, not per-call timings.

Host preparation initially used relative native archive member names without
the retained-build root and an absent inventory module column; both were fixed
before compilation. The two remaining source snapshot failures are missing
native_rcu_requirements.h and ../mm_internal.h, not kernel verifier failures.
They earn no link credit. Full diagnostic stacks remain in the extracted
outcomes; normalized tables name the terminating causes.

After `34b9bfd07` was pushed, the first run's own build intermediates and raw
outputs were retired: 3,544 files / 146,055,008 logical bytes. Compact named
receipts still validate all 23 links and 115 entry checks. Active second-run
inputs were retained. PoCs 5/6 remain unaccepted, with their timeboxes closed;
this work establishes no shared-state compatibility, effect rollback,
per-process algorithm or usefulness result.

Twelve shared report/source/environment/handoff host checks pass. They are
diagnostics; the KVM receipts above supply the execution evidence.

After `5c848f34a` was pushed, the remaining completed RT build tree and
raw run directory were retired: 13,509 files / 234,020,585 logical bytes.
[Retirement record](../../archive/experiments/rt-live/entry-classes-20261018-02-data/retirement.csv). Both compact
receipt sets still validate 34 links and 170 entry checks after retirement.
No RT build tree or active run from this step remains.
