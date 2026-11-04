# Closed migration of the Linux exec component's owned container

The runtime now switches `bprm_stack_limits` between **408/416-byte owned
containers**, with BTF-generated migration, cancellation and rollback compiled
to verified eBPF. Each primary guest executes **160** original Linux calls,
eight switches with an old call held in flight, eight copied cancellations,
eight partial-registration rollbacks and eight valid interior-pointer refusals,
with zero failures. All **twelve** separate native/eBPF KVM guests pass.
Three earlier preparations fail before KVM and remain retained. A completed
pair also exposes a planning/emitted BTF mismatch; the final recipe repairs it
and refuses the original incompatible schemas before contract output.

## State and type boundary

The chosen original remains WK184705Z **id13026**, closure-complete with no
callee, indirect call or assembly and seven canonical BusyBox exec events.
The [preceding selection analysis](binprm-component-analysis.md) explains its
`do_execveat_common`/`kernel_execve` callers and ownership of `argmin`.
No new component or admission is counted in this step.

The old `rt_binprm_record` contains the complete 408-byte `linux_binprm` at
offset zero. The new `rt_binprm_record_v2` adds a zero-valued eight-byte
`reserved` prefix and places that same inner record at offset eight. The
changed type is the **owned container**; Linux's argument record and original
function body do not change. Each compiled entry initializes caller inputs
and passes `&container.state` directly to the original Linux subprogram.
There is no per-call record copy or source-body relayout. The inner record's
integer fields, six bitfields, nine pointers, nested limits, buffer and padding
are retained. Nonzero unused integers/flags and `"retained exec state"` in the
buffer make lost fields visible. Source statuses and `argmin` retain their
original meaning, including 60 errors among 160 calls.

[binprm_layout_types.h](binprm_layout_types.h),
[binprm_layout_schema.c](binprm_layout_schema.c) and
[binprm_layout_storage.c](binprm_layout_storage.c) declare the actual layouts
and one-object private inventory. The existing C++ BTF tool generates the full
inner declaration from canonical BTF; Python only runs tools and reports.
Each version is one object with direct original-source subprogram calls.
The two component contracts retain the same entry prototype, request and hold
versions, but different actual owned-container versions. All migration,
source-entry and ledger users in this private inventory are prepared before
drain and republished in the same closed epoch. No Linux caller, external
alias or full-kernel layout-user discovery is implied.

## Generated migration and refusal domain

`typed_migration.cpp --require-null-pointers` supplies each ELF input's actual
pointer ABI to the shared BTF model, requires unchanged retained field types
and nested layout, and walks actual member names. It generates **28** retained
leaves: nine pointers, six bitfields and thirteen integer/array leaves.
Before any destination write it checks every pointer for NULL. Non-null
references return `-ERANGE`; no pointer bits are copied as integers. Target
zeroing establishes NULL cells and zero padding; named copies preserve
integers/arrays, and C member assignments preserve bitfields. The reverse
also refuses a non-default current prefix before stores. Defaults and member
meaning remain the update's declared contract, not facts inferred from BTF.
Existing pointer-free output and reports remain unchanged.

The source entry can construct a **valid `filename` pointer into its owned
`buf`** for the diagnostic. Both native and eBPF store a real interior address;
there is no forged pointer or imported native object. After this diagnostic
returns, closed migration refuses. Complete source and inactive-destination
bytes are compared before/after in each guest. Clearing the pointer permits
normal retry. Raw `pointer-raw.csv.gz` retains each guest's actual addresses;
[pointer CSV](binprm-layout-pointers.csv) extracts the complete-byte equality
verdicts, presence, result and extents. Those address-bearing raw rows are
checked per guest, not asserted byte-identical across separate address spaces.
All ordinary/source histories compare complete bytes after pointer clearing.
This policy deliberately supplies no non-null reference copying or rebasing.

The existing compiled C journal owns the closed inventory, current/selected
versions, copied count, cancellation, registration publication and removal.
A held source call blocks migration and old retirement. After actual return,
a stale registration inverse refuses removal without clearing either route
or closing code. Reopening old entries permits another original call, and a
fresh close/drain precedes migration. An incomplete inventory, wrong candidate,
stale token and wrong ordinal all refuse before accessing objects.

After copying to poisoned inactive storage, cancellation keeps old state and
routes. Old code then executes another original call; the retry copies that
**current post-cancellation state**, preserving progress instead of restoring
an earlier snapshot. Failure on the second registration restores the first,
keeps old type/code live and entries closed, and leaves old data unchanged.
A fresh ledger, drain and copy publish both routes with one migration token.
New source calls then execute before detached old descriptors close.
Non-default reverse input is tested on four new-to-old updates. Final removal
clears both routes and references. Descriptor release does not establish
physical code or storage reclamation.

Each primary guest has nine loads/closes/publications, 160 original calls,
eight held calls, **134** expected lifecycle refusals, eight partial rollbacks,
nine inverse refusals and eight pointer refusals. Pointer setup/clear requests
are diagnostic entries that return before migration; they do not execute the
original calculation and are excluded from the source-call count. The complete
source cases contain **100 successes, 26 negative-count errors, 21 pointer-space
errors and 13 low-stack-pointer errors**. [Ownership](binprm-layout-ownership.csv)
and [migration](binprm-layout-migrations.csv) retain **119** complete observations;
[effects](binprm-layout-effects.csv) retains **476** rows and
[entries](binprm-layout-entries.csv) **320** source entry/return rows. Only physical
descriptor numbers are normalized in the compared control prefix. All old
calls have matching before/after version markers; no call crosses versions.

## Preparation failures and type mismatch

- [rt-binprm-layout-20261014-01](../../results/rt-binprm-layout-20261014-01/):
  generated BTF declarations are included directly and through the layout
  header, producing duplicate records/enumerators. No KVM. The shared C++
  header generator now emits `#pragma once`.
- [rt-binprm-layout-20261014-02](../../results/rt-binprm-layout-20261014-02/):
  nested pointer extent is unknown because the pointer-free planner supplied
  no ABI. The field-specific host retry identifies `linux_binprm.vma`, size
  `-1`, in the 408-byte record. No KVM. Actual ELF pointer width repairs the
  guarded policy without guessing the host width.
- [rt-binprm-layout-20261014-03](../../results/rt-binprm-layout-20261014-03/):
  all eBPF objects emit, then the C++ controller uses an unqualified
  `rt_runtime_owner` type hidden by its global variable. No KVM. The explicit
  `struct` tag repairs compilation; all five emitted executables equal final.
- [rt-binprm-layout-20261014-04](../../results/rt-binprm-layout-20261014-04/):
  both KVM guests pass every execution check. Reporting then refuses because
  the schema's default signed `char` differs from the product's unsigned
  `char` in `linux_binprm.buf`. BTF versions correctly distinguish them; equal
  sizes/offsets and matching finite execution do not close the type contract.
  Original report failure/source, schema and contracts remain unchanged.

The final schema recipe applies the product's unsigned-char/short-wchar ABI.
C++ `runtime_contract.cpp --storage-schema TYPE=FILE` compares supplied migration
schemas against actual exported storage versions before creating a contract.
This catches the observed wrong-plan/type mismatch. [Four host controls](binprm-layout-contract_controls.csv)
refuse both original schemas with no output, and reproduce both preceding
basic contracts byte-for-byte without the optional schema argument. No runtime
primitive, verifier semantics/budget or provenance gate changes.
[Header lesson](../../archive/lessons/btf-fixture-header-repeat-inclusion.md),
[pointer-width lesson](../../archive/lessons/raw-btf-pointer-width-inference.md) and
[character-encoding lesson](../../archive/lessons/migration-schema-character-encoding.md)
record the distinct preparation/type facts. A later report also starts before
failed attempt 03 has its compressed build archive; its file-not-found log
remains there. Archiving the existing failed preparation permits reporting,
without changing any source or guest execution.

## Final evidence and regressions

- [rt-binprm-layout-20261014-05](../../results/rt-binprm-layout-20261014-05/):
  corrected native/eBPF pair passes; planned and actual type versions agree.
  Its seven complete primary streams and all five admitted executable sections
  equal the completed 04 pair. Generated migration C is compiled through the
  project's actual pipeline and runs inside the compiled owner.
- [rt-binprm-layout-regression-20261014-01](../../results/rt-binprm-layout-regression-20261014-01/)
  and [02](../../results/rt-binprm-layout-regression-20261014-02/): both fresh
  basic exec-limit pairs pass; all six complete streams and five executable
  sections equal `rt-binprm-component-20261014-02`.
- [rt-binprm-layout-wheel-regression-20261014-01](../../results/rt-binprm-layout-wheel-regression-20261014-01/)
  and [02](../../results/rt-binprm-layout-wheel-regression-20261014-02/): both
  preceding wheel recovery pairs pass; all thirteen complete streams and five
  executables equal `rt-wheel-prepared-abort-20261013-01`. Final generated
  pointer-free copy C, migration report and BTF contracts remain exact.

[extract_binprm_layout.py](extract_binprm_layout.py) checks **107** comparisons
and emits **nineteen** adjacent CSVs, largest **791,993 bytes**. It checks full
owned bytes/unused fields, original scalar behavior and error carry, all
closed/refused/cancelled/copied/rolled/published/removed states, publication
incarnations, complete entry returns, actual program/map IDs, source/native IR,
unchanged source code/executables, prior regressions and all failures. The
final tested C/header/controller/orchestration and three changed C++ tools
match committed sources. Raw source, commands, logs and build archives remain
compressed; failed expanded work is byte-verified against its archive and
retired only after this analysis/CSV push. Canonical IR, BTF and images are
read in place and never copied. No whole-image batch runs.

The retained final extraction command is:

```sh
python3 experiments/rt-component-runtime/extract_binprm_layout.py --run results/rt-binprm-layout-20261014-05 --regression results/rt-binprm-layout-regression-20261014-02 --first-regression results/rt-binprm-layout-regression-20261014-01 --wheel-regression results/rt-binprm-layout-wheel-regression-20261014-02 --first-wheel-regression results/rt-binprm-layout-wheel-regression-20261014-01 --counterexample results/rt-binprm-layout-20261014-04 --attempts results/rt-binprm-layout-20261014-01 results/rt-binprm-layout-20261014-02 results/rt-binprm-layout-20261014-03
```

## Admission, timing and remaining scope

All twelve guests use four-vCPU/1 GiB KVM, the same existing Linux **7.1.8 #6
SMP PREEMPT** L1 image in place, Clang/LLD **18.1.3**, SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
Runtime C uses the retained project compiler/lowering recipe from
`rt-vm-registered-direct-20261013-02`, not the concurrently changing compiler.
[Verifier CSV](binprm-layout-verifier.csv) retains actual logs: compiled owner
**13,585** work, components **1,602/1,599**, **163/164 slots**, four function
records and unchanged **1,000,000** limits. Nine distinct program IDs per
primary guest use two owned map IDs. No new KOperation, native-set entry,
L1 primitive or verifier rule is introduced.

Final primary medians over eight switches:

| Operation | Separate native oracle | Compiled runtime |
|---|---:|---:|
| Preparation/loading/selection | 66.944 ms | 65.277 ms |
| Successful typed copy | 1.505 us | 8.720 us |
| Layout/entry publication | 2.100 us | 11.045 us |
| Resumed close through publication, including rollback/retry | 636.315 us | 747.720 us |
| Detached descriptor retirement | 75.927 us | 86.828 us |
| Ordinary source fixture entry, 128 calls | 0.760 us | 1.685 us |

Timing retains clock, transport and scheduling costs, and ordinary compiled
timing includes `BPF_PROG_TEST_RUN`. The closed interval includes fault
injection, observations and retry, not just successful copy/publication.
Publication is measured before its following observation. Source calls gain
no switch lookup, scan or counter; fixture diagnostics and boundary accounting
remain separate from original source code. These are finite observations,
not isolated call cost, a speed ranking, a latency bound or a general proof.

The final BusyBox kernel traces observe **1,223/1,359** original limit calls,
separate native workload-kernel activity from the private component entries.
RT's privately exercised BusyBox originals stay **five**, live replacement
**zero**. WK's measured headline remains **60/1,012**, 80% target 810, gap 750;
this step earns no admission or live-route credit. Full Linux exec caller/
argument-copy/reference closure, original source-layout relayout, non-null
pointer rebasing/aliases, source effects, conserved arriving work, executing
continuations, bootstrap/runtime self-replacement and physical reclamation
remain open. No per-process view work is undertaken.
