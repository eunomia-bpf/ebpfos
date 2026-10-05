# Product Python findings after the generator removal

Inspected after `bf36c005` and the kernel/toolchain split in `c2f61029`.
Two untracked runtime drafts were found after the removal; neither was used
to publish a unified measurement. Both findings are now resolved:
`share_route_types.py` was removed, and `unified_cohort.py` was ported to
orchestration only. M2 did not overwrite another lane's drafts.

| Retired draft | Previously observed code production | Deleted dependencies |
| --- | --- | --- |
| `runtime/unified_cohort.py` | `prepare()` emits `entry.ll`, `source.ll` and `args.c`; `finish()` rewrites BPF assembly with `re.sub`; `main()` emits `function_stubs_generated.c` | `generate`, `entry`, field/identity/output contract generators, `prune_unused_route_kfuncs` |
| `runtime/share_route_types.py` | `share()` matches and rewrites generated C with regex, then emits typed accessor definitions and BTF kfunc registrations | `share_route_arg_kfuncs` |

The current `runtime/unified_cohort.py` invokes LLVM passes and `llc` through
subprocesses. Its writes are selections, outcome tables, JSON reports and
compiler logs; it does not construct or rewrite source, IR or ELF. Its tests
generate small C fixtures, which is test code. No product Python reappearance
was found among the Python additions since `bf36c005` at `f5c907ae`.

The host inspection in `results/r-unified-direct-20261005/summary.json`
reports 1,013/1,031 entries ready and 18 `native_btf_function_count_0`
failures. Built, accepted, loaded and running are explicitly null. This is
not a completed end-to-end measurement.

The measurement reporter now reads TSV and execution logs without importing
the deleted `runtime/select_verified_routes.py`. Its regular expressions parse
guest log records only. The legacy census reporter writes history, and cannot
update the unified headline. Historical recipes remain archived diagnostics.

No complete C++ unified direct-entry KVM round exists yet. The old separate
route runs and synthetic census admissions are not a replacement for that
result.

Follow-up inspection through `3a0d9cc1`: the new slot-summary Python parses
execution logs only; the component linker and route-entry additions generate
test fixtures only. No product generator reappeared. R still documents the
missing direct-entry guest integration in `runtime/UNIFIED.md`; no new
canonical end-to-end result can be assigned to these host or benchmark tools.

The newer native-ABI host inspection retained in
`results/r-unified-native-abi-20261005/entries.json` reports 991 entries ready;
failures are missing BTF 18, argument count 16, parameter type 4 and return
type 2. This inspection does not establish build/admission/execution counts;
the producer later replaced `summary.json` with its full compiler result.
S's separate slot benchmark has no canonical BusyBox cohort result and is not promoted.

Follow-up through `8fec71d7`: whole-kernel Python now invokes the C++ cut
authority for matching BTF imports. New migration, image-link, discovery and
KOperation scripts invoke C++/LLVM tools and write test fixtures or reports.
R's whole-source preparation launches LLVM passes; native declarations are
emitted by the C++ pass and compiled by Clang. No product generator reappeared.

## Transient restoration observed after `6fdf3106`

The turn's initial `git status` again listed removed paths as untracked,
including `function_route/{entry,generate}.py`, `plan/opcode_koperation.py`,
`whole_kernel/normalize_btf_ext.py` and runtime generator helpers. They were
removed before the subsequent file reads, so they are flagged as a transient
reappearance, not currently active product code. The unified driver still
imports orchestration libraries only. M2 did not delete another lane's files.

`report-python-restoration.py` records future filesystem snapshots under the
measurement raw path. It reports reappearing paths from `bf36c005`, separating
test names from implementation names; presence does not establish execution
or product use. It neither imports these files nor gates a run.

The follow-up report at `ce362c67` finds 0/82 removed Python paths present;
raw `results/m2-unified-restoration-20261005/python/`. The full unified
compiler table now has 524 link failures, 464 codegen failures, 42 entry
failures and one object pending guest load. No admission or execution count
is inferred from that object.

## Restoration captured at `659bebb4`

The next initial snapshot captured all **82/82** cleanup paths present in
their original checkout locations: 65 implementation names and 17 test
names. Raw path list: `results/m2-unified-next-20261005/python/restored.tsv`.
These include restored code producers:

| Restored path | Observed code production |
| --- | --- |
| `tools/componentizer/function_route/entry.py` | `build_entry()` parses source IR with regex and constructs an entry |
| `runtime/generate_native_objects.py` | `generate()` emits native C accessors and BPF declarations |
| `tools/componentizer/whole_kernel/normalize_btf_ext.py` | `normalize()` rewrites ELF BTF.ext data |

This is a reappearance flag, not evidence that R's unified driver invoked
these files. Its imports remain standard-library orchestration only. M2
neither imports the restored generators nor deletes another lane's files.
Every measurement now attaches its own non-gating restoration snapshot;
snapshot errors do not suppress the compiler or execution result.

Follow-up at `69176cc3` and the new full-table report finds **0/82** cleanup
paths present. Raw `results/m2-unified-current-20261005/{python,report/python}/`.
The 82-path restoration snapshot remains retained; no restored helper was
imported by M2's reports. I's completed compiler rerun has one candidate,
986 codegen failures, 42 entry failures and two lowering failures, with
admission and end-to-end running still unmeasured.

The next initial snapshot at `ac0362f6` again found 0/82 paths present, but
both completed compiler-arm reports captured another **82/82** restoration
at `6310802d`. Raw snapshots:
`results/m2-unified-round-next-20261005/{python,r-fentry/report/python,i-entry-preserved/report/python}/`.
This changing filesystem state is retained as snapshots; no currently active
product invocation is inferred. The unified driver continues to invoke C++
passes and the native compiler through standard-library orchestration.

The next initial snapshot at `f1c39c38` finds 0/82 paths present; the
combined partial report at `20556063` then captures 82/82 again. Raw
`results/m2-unified-combined-20261005/{python-start,combined-partial/report/python}/`.
The frozen producer orchestration invokes C++ plugins and compiler tools;
its writes remain selections, tables, metadata and logs. The later draft
`entry_abi` addition invokes a C++ validator and does not produce code in
Python. No restored generator invocation is established by either snapshot.

After the coordinator removed the restored files again, the snapshot at
`ef1885b8` finds **0/82** cleanup paths present. Raw:
`results/m2-unified-removal-followup-20261005/python/`. M2 comparisons consume
recorded result tables; no deleted generator is restored, copied or called.
The new `runtime/prepare_unified.py` draft copies complete committed C++ files,
invokes their compiler builds and writes a JSON orchestration recipe. It does
not interpret or rewrite source/IR and is not a restored code generator.

The completed I combined round and its initial follow-up snapshot at
`a7184ead` both find **0/82** restored paths. Raw:
`results/m2-unified-loop-followup-20261005/{python-start,i-combined/report/python}/`.
The measurement compares frozen canonical result tables only. No deleted
generator is restored or invoked for this replication.

The loop-enabled P compiler round and its initial snapshot at `252916c6`
find **0/82** removed paths present; the completed-round snapshot is at
`249018ed`. Raw `results/m2-unified-numeric-loops-20261005/{python-start,p-loops/report/python}/`.
The updated saved-preflight script (`6998fb20`) consumes recorded TSV
classifier metadata rather than calling the removed KOperation classifiers.
No deleted generator is restored, copied or called for this comparison.

The scalar-slot report snapshots find **0/82** removed paths present:
`results/m2-unified-slot-form-20261005/{python-start,i-scalar-slot/report/python}/`.
R's new `entry_steps` and final validator selection invoke C++ LLVM passes;
they do not construct source or IR in Python. The measurement groups C++
error-message codes only and preserves the original diagnostics. No removed
generator is restored, copied or invoked for the entry-profile comparison.

The integrated R slot-form and repaired P native diagnostic comparisons at
`fc320532` find **0/82** removed paths present. Raw snapshots:
`results/m2-unified-validated-slot-20261005/{python-start,r-slot/report/python,p-native-fixed/report/python}/`.
Neither comparison restores, copies or invokes a deleted generator. The
new slot/import-authority recipe prepares complete committed C++ files and
launches their compilers; Python writes only orchestration recipes and logs.
No source/IR regular-expression production was found in that preparation.
The matching native bridge and canonical KVM BusyBox run remain pending.

The current slot/import-authority rerun also finds **0/82** removed paths;
raw `results/m2-unified-validated-slot-20261005/current-slot/report/python/`.
It invokes only committed C++ passes, Clang and LLVM through orchestration.
The compiler source is `fc320532`; shared orchestration integration is
recorded separately. Its 13 pending objects are not admission or execution.
Neither removed generators nor product-path Python code production were
used for this full-cohort measurement.

The round at compiler source `1b27a3d0` finds **0/82** restored paths in both
initial and final snapshots; raw
`results/m2-unified-post-authority-20261005/{python-start,report/python}/`.
The new measurement hub join consumes C++ TSV reports only and emits TSV,
JSON and Markdown reports. Shared slot preparation launches C++/LLVM and
copies complete source files; it does not parse or rewrite source/IR.
The inspected slot-summary addition consumes benchmark logs; plan's change
updates a report description. No new product generator was observed or
invoked in this full canonical compiler rerun or its recorded comparisons.

The MC round at compiler source `b41c913a` finds **0/82** restored paths in
both snapshots; raw `results/m2-unified-mc-round-20261005/{python-start,report/python}/`.
The native/slot mode selection, guest-error reporting and compiler-entry
report handoff in the inspected runtime updates remain orchestration:
C++ emits the program contracts; Python records JSON and passes paths to the
loader. No source/IR regular-expression generator reappeared in those updates,
and no removed generator was restored, copied or called for this measurement.

The BTF/callback round at compiler source `43b8d608` and paired loop-pass
update `5d4bf5c6` find **0/82** deleted Python paths present; raw
`results/m2-unified-btf-callback-20261005/{python-start,report/python,p-loops/report/python}/`.
Both runs use committed orchestration, invoke C++ passes and reuse one IR
work directory. Preparation copies complete committed C++ sources without
parsing source/IR. The new indirect adapter invokes the C++ KOperation data
pass and joins saved report tables; it was inspected, not invoked by M2.
The typed-export/native-binding additions are C++; their Python files create
test fixtures only. No removed generator was restored, copied or called,
and no product Python reappearance was found in the inspected updates.

The latest scalar build and stock-load checkpoint find **0/82** deleted paths
present; raw `results/m2-unified-typed-measurement-20261005/{python-start,python-final,report/python}/`.
The new reporter joins compiler outcomes, stock verdict TSV and guest logs;
its regexes operate on execution logs only. The retained C loader is copied
whole, and the shell/Python harness only assembles rootfs files, launches KVM
and parses its output. No C, IR or ELF is produced or rewritten by Python.
V and I comparisons consume frozen completed records; no deleted generator
is restored or invoked. No product Python reappearance was found in the
inspected compiler/runtime orchestration updates.

The iterator/timestamp rerun at `9c2be1e3` finds **0/82** deleted paths
present; raw `results/m2-unified-iterator-timestamp-20261005/{python-start,python-final,report/python}/`.
The new delta calculation operates on outcome reports only, and the KVM
harness copies the retained C loader whole, invokes compilers and parses
execution logs. No source/IR regex producer or ELF rewriting is introduced.
The kernel/image is not rebuilt by M2, and no deleted generator is restored,
copied or called. The later typed-export section fix is C++; its Python
changes are test fixtures. No product Python reappearance was observed in
these inspected updates.

The typed-export host-open pair (`5ad7828e`) finds **0/82** deleted paths
present; raw `results/m2-unified-export-open-20261005/{python-start,report/python}/`.
M2 consumes the completed R/I compiler tables and repeats the retained C
libbpf opener on I's exact emitted objects. Python joins diagnostic logs and
TSV tables; the C audit source is copied whole from its committed version,
then compiled normally. The reporter's new `open` stage and complete-audit
delta supply no admission or execution credit. No source/IR regex producer,
ELF rewriting or removed generator is restored, copied or invoked. The
inspected runtime preparation change only adds a C++ pass invocation;
product Python reappearance was not found in these updates.

R's completed `46662a6d` typed-export round was then measured independently:
1,031 rows, 784 objects opened, unchanged compiler and open counts. Its
restoration snapshot also finds **0/82** paths; raw
`results/m2-unified-export-open-20261005/r-current/report/python/`.
The same committed C opener was used without regeneration of provider code.
Admission/publication/BusyBox execution remain unmeasured for both rounds.

The full typed-export KVM stock-load checkpoint (`46662a6d`) finds **0/82**
deleted paths present; raw
`results/m2-unified-typed-load-20261005/{python-start,python-final,report/python}/`.
Python selects the completed compiler objects, copies rootfs inputs, launches
KVM, decodes console gzip and joins actual stock verdicts. New reporting
regexes inspect libbpf/verifier diagnostics only; no source, IR or ELF is
produced or rewritten. The unchanged C loader calls stock libbpf, not a
removed generator. The temporary console-frame recovery is recorded with
its original wire log and gzip CRC checks; no verdict is invented.

A new untracked `experiments/lk-component-linker/build-component.py` appeared
in the shared checkout. Read-only inspection found compiler orchestration:
C++ emits membership/entries, Python passes their tables to LLVM and invokes
libbpf through its C API for a host open check. No source/IR regex producer
or product Python generator was found in that inspected helper. M2 neither
invoked nor modified it. No deleted generator was restored, copied or called.

The current-L1 canonical re-pin and exact-object compatibility reload find
**0/82** removed paths present (`results/m2-repin-de109-20261005/{python,report/python}/`).
Upstream prepare.py orchestrates git archive/Kbuild/LLD; repin-cohort.py reads
the matching C++ inventory and KVM trace, hashes persistent inputs and publishes
report tables. reload-pinned.sh builds the C loader and copies existing objects;
stock-load.c uses the libbpf C API. The Python case index and new import-hub
patterns inspect console diagnostics only. No source/IR/ELF Python producer,
removed generator invocation or provider object rewrite was introduced.

The 4a73 current-L1 refresh and both KVM reloads find **0/82** removed
paths present (`results/m2-repin-4a73-20261005/{python,python-final}/`).
refresh-pin.py orchestrates committed git archive snapshots, upstream
Kbuild/LLD and artifact copies; its symbol comparison reads native nm output,
not source or IR. Code production and BTF parsing remain C++/C. The new
runtime/build_native_cohort.py was inspected read-only: it copies whole native
source files and launches Kbuild with C++ passes; no source/IR producer was
found. The reload harness only selects exact emitted object paths and
hardlinks their unchanged bytes. No removed generator was restored or called.

The c58 refresh and exact 779-object compatibility reload find **0/82**
removed Python paths present (`results/m2-repin-c58c-20261005/{python,projection-r-de109/report/python}/`).
Python only launches the existing git/Kbuild/LLD and C/C++ tools, retains
artifacts, and joins report tables/console frames. The new native-control
parser reads execution logs only: cmp exit zero means output equality, while
zero bindings supply no compiled execution count. Source/IR/ELF are neither
produced nor rewritten by this reporting change. The inspected runtime
manifest freezing and non-sleeping import-report paths remain orchestration;
C++ produces their code and tables. No removed generator was invoked/restored.

The 6506 minimal-image refresh, matching trace join and frozen R/P reloads
find **0/82** removed paths present (`results/m2-repin-6506-20261005/python-final/`).
The serial-drain change affects only shell guest shutdown after tracing stops.
The scoped pipeline-failure addition reads reporting JSON and preserves native
boot evidence alongside function outcomes without inventing a source cause
or running count. C++/C/upstream Kbuild still produce all code and parse BTF;
Python neither produces nor rewrites source, IR or provider ELF. R's new
native-cohort and target-attribute updates are C++; inspected Python preparation
remains compiler orchestration. No deleted generator is restored/called.

The d93 minimal canonical refresh and exact R/P loads find **0/82** removed
paths present (`results/m2-repin-d93-20261005/{python,python-final}/`).
The new explicit projection joins compiler-report TSV names to the canonical
report table, retaining excluded/missing roots; it produces no source/IR/ELF.
The completed OPEN_FAIL classification reads libbpf console diagnostics only,
without altering compiler or provider bytes. The inspected runtime preparation,
load launch and component-linker helpers remain C++ compiler orchestration;
the planner diff changes a report description. No product Python producer
was observed, and no removed generator was restored/copied/invoked.

The first fresh d93 matching-source full round finds **0/82** deleted paths
present (`results/m2-fresh-d93-bf607-20261005/{python,python-final}/`).
All C++ production sources come from bf607796. The copied orchestration
integration adds a complete committed header and a C++ pass to the recipe;
Python neither parses nor rewrites source/IR/ELF. The new frozen-manifest
report option selects a retained TSV cohort and records its label without
inventing a binding or execution count. Existing R orchestration drives one
real-entry compilation per root and M2 loads those exact objects in KVM.
No removed generator is restored/copied/called or new product Python
producer observed in the inspected preparation/measurement changes.

The 5ed minimal-image refresh, lossless matching trace and exact-object reload
find **0/82** removed paths present (`results/m2-repin-5ed-20261005/python-start/`
and both report/python/ snapshots). Python refresh/report/join code only
orchestrates upstream Kbuild and C++/C tools or consumes tables/logs. The
inspected prepare_native_runtime.py orchestrates metadata tools and structured
recipe updates; it neither parses nor rewrites source/IR/ELF. No removed
generator was restored/copied/called or product Python producer observed.

M2's independent read of R's completed c58 native oracle reports ten running
functions while keeping the new canonical cohort distinct. The denominator
and composed permission-count fixes consume logs/outcome classes only;
44 host reporting tests pass. No code generation or source/IR/ELF rewriting
is added; the real KVM provider bytes remain those R already executed.

The 6566 minimal pin, lossless matching trace, exact 147-object reload and
independent I composed-round report find **0/82** removed paths present
(raw results/m2-repin-6566-20261005/). Python consumes console/BTF-inventory
tables only; it does not produce or rewrite C/IR/ELF. The inspected new R
run_native_round.py invokes C++/C tools, native Kbuild and guest orchestration.
No removed generator was restored/copied/called or product Python producer
observed. Concurrent optional-counter reporter edits were not staged by M2; their
reporting scope also consumes execution records only. 45 reporting tests pass.

The a306 minimal refresh, lossless exact trace join, unchanged-object stock
load and independent completed R/5ed native report find **0/82** removed
paths present (raw results/m2-repin-a306-20261005/). Python only orchestrates
C++/C/upstream Kbuild and consumes TSV/JSON/guest records. No deleted
generator is restored/copied/called; no product Python producer is observed.
The concurrent reporter's optional-counter and combined stock/composed-log
edits are consumed for reporting but not staged by M2. They preserve the
actual workload fallback: twelve admitted/substituted is eleven clean running.

4bce pin and unchanged 730-object stock reload: 0/82 removed paths present;
no restored/copied/called generators. Publisher copies the validated raw
trace to the PVC and reports exact joins; it emits no source, IR or BPF code.
The I global-variable BTF wrapper is native pahole, not Python. Raw snapshot
and reports: results/m2-repin-4bce-20261005/. All 48 reporting tests pass.

12cafe refresh uses committed I 3be0319b's native pahole encoder wrapper and
normal upstream Kbuild. Python generates no code or ELF metadata. Matching
trace, structured BTF kind counts and unchanged 730-object KVM reload are
reports/orchestration. Removed paths 0/82; none restored/copied/called.
Concurrent plan.py changes inspected are report wording, not production.
Raw results/m2-repin-12cafe-20261005/; current stock admissions are 14, but
running remains unmeasured on this pin. Latest completed native count is 11.

260 pin/730-object load and owned disk cleanup: 0/82 removed paths present;
no restored/copied/called generators. Successful rootfs/initrd removal is
shell orchestration; code production remains C++/C/native Kbuild. Current
metadata/reporting snapshots and every case are archived as
results/m2-repin-260-20261005.tar.gz. Forty-nine reporting tests pass after
another lane corrected a transient NameError in its new test; those edits
are not staged by M2. No new composed execution is claimed.

983 refresh / current 758-object reload / independently decoded completed
a306 oracle: **0/82** deleted generators present, none restored/copied/called.
Python orchestration invokes upstream Kbuild, C++ inventories and C/libbpf;
reports consume structured tables and guest logs. Concurrent native-driver
changes invoke C++ authority generation and copy complete outputs, with no
Python source/IR/ELF production observed. Reload basename resolution is file
orchestration, verified by all 758 real KVM cases. Raw snapshots and 49 passing
reporter tests: results/m2-repin-983-20261005.tar.gz. RCU warnings in the prior
completed round remain retained; new stock console needs no recovery.

c775/scoped-static-BTF refresh: deleted generators present 0/82; none restored,
copied or called. The new measure-pin.py is orchestration only: upstream
KVM/C++/C/libbpf tools produce all code; Python copies complete logs and
metadata, counts BTF kinds and publishes/reports structured outcome tables.
Reader stderr is separated from the numeric ID table, correcting the prior
observed mixed-table failure without rewriting source/IR/ELF. Actual native
pahole emits I dc2288d2's static storage records. Concurrent runtime summary
and resume options consume structured recipes and logs; no product Python
producer was observed. All 49 reporting regressions pass. Raw snapshots and
full KVM outcomes: results/m2-repin-c775-20261005.tar.gz.

R260 completed while M2 finalized the pin. M2 independently decodes its
143 stock cases and composed workload (18 clean running), then reloads the
same143 objects on c775. Reporting and orchestration only;0/82 restored
paths, no removed generator copied or called. New current and projection
reports stay in results/m2-current-260-20261005.tar.gz. The runtime authority
handoff consumes stock outcome tables and invokes C++ cut tools; it generates
no source/IR in Python. Frozen producer scopes remain separate.
