# TREE triage, 2026-11-03

## Question and setup

Which drafts can enter reproducible main without taking active workstreams' work?
This inspection runs in the original yunwei356/ebpfos-dev shared checkout.
The initial observation was main at 2f6a2eedad. No branch, worktree, clone,
design edit, whole-image run or coverage measurement is made by TREE.

decisions.csv records each observed dirty entry, filesystem time, recent path
commit and inferred owner. Directory-level recent history is a fallback for
untracked files, not proof of authorship. Many tracked files were refreshed
around 07:22 UTC; their mtime does not establish when their draft originated.
TESTCUT subsequently began a large deletion: the inventory includes those
active deletions as protected entries, rather than treating them as orphans.

## Completed focused steps

REVIEW-038 shares the two identical runtime patch-group predicates within
tools/aot/replace.py. Its three existing host cases passed (0.73 seconds);
3a9231db34 is pushed. This is host ELF relocation behavior, with no kernel
or whole-image execution change.

The old scope_results module is imported by the current whole-image runner
at recovery and compilation invalidation. Three existing host controls pass:
unchanged-unit recovery retains proof status, mismatches or truncated data
require new inspection, and terminal recovery needs its matching unit set and
readable table. This is persistence bookkeeping, not verifier acceptance.

The old bisect_inputs and bisect_imports modules are named by the current
AOT README. Their three existing host controls pass: input ownership survives
producer retirement and repinning; missing imports retain native callers in
diagnostic records. These are after-emission diagnostics, not a pre-compiler
function exclusion. No runtime checks or current image recipe are added.

## Active-owner handoff

RUNG2/RUNG3/LIVE own the recently modified AOT/source-image drafts; LINK and
VPOINTER own publication/source population dependencies; VERIFY/VABI own
current contract and BTF changes; ADMIT/CODEGEN own current refusal/export
drafts; REPRO owns image recovery/report drafts. TESTCUT owns active test
deletions. Paper/UC1/UC2 and shared lessons have their recent owners.
Please commit the actual drafts used by passing rungs through your own
verified small commits; TREE preserves these files and their shared index.

REVIEW-039's existing host diagnostic passed. Before publication TESTCUT
rewrote the same file. TREE stopped its dependent commit, left all current
bytes intact, and records this as active-owner work. OM2's assigned
REVIEW-053/056/057/054 are excluded from duplicate implementation.

## Limits

The tree is not clean while active workstream drafts remain. Focused host passes do
not establish a clean-commit rung result. Existing raw records may have been
retired by other workstreams; absence is recorded rather than replaced by invented
execution. Final numbers still need the owning rung/measurement workstream to run
from one clean commit after the owner handoffs close.

## Source population dependency closure

Ten existing static-root and source-population host controls pass (2.97s).
The source reader preserves symbolic dimensions and layout/lifetime obligations;
the static-root compiler binds original allocations, and the runtime enumerates
those spans through the existing epoch. The shared source_identity header is
already included by current layout_flow/source_population drafts.

These old untracked files are committed as one dependency closure, without
staging the recent LINK caller edits. Historical source-populations results
record Native and verified KVM passes on 2026-10-30. Its prepared layout-inputs
and source image are absent today; TREE claims no fresh KVM execution and no
whole-image or live-heap result. The same real KVM test/preparation sources are
retained for the owning workstream's existing mechanism path.

## Kernel linker draft already consumed by rung builds

The sole old kernel draft extends the existing .ref.rodata input pattern to
its section family. Generated arch/x86/kernel/vmlinux.lds in the retained
rung1/build and rung2/3 build/kbuild outputs already contains the exact wildcard
and dates to 2026-11-01 05:14 UTC. startup-source's retained paired KVM records
describe that ordinary Kbuild route and matching BusyBox/virtio behavior.
TREE commits this consumed input, pushes the kernel's existing pinned
ebpfos/v7.1.8 branch first, then advances the parent gitlink. This stages no
other kernel file and starts no new build or guest.

## Historical record completion

The missing cold-view lesson is already linked from the recent catalog; its
text records an executed failure and explicitly pending retest. LNK takeover,
source population and W6 entry records accompany the general mechanisms whose
existing host controls passed here. Their JSON and rectangular CSV data parse;
W6 results only change CRLF to LF, preserving decoded cells. They retain dated
failures and unresolved work. Old input/raw absence is not a current pass.

## Unverified orphan archive

The remaining old untracked sources/records lack a completed current focused
check or a demonstrated passing-image dependency. Their complete original
additions are saved under patches, checked in reverse before removing the
untracked file and checked forward afterward. No tracked or recent-owner path
is restored. This keeps unfinished A3b/minimal/L9/refusal claims and standalone
capture/constant-pool drafts recoverable without presenting them as accepted
current mechanisms. INDEX's recent source-inputs row and historical PCTX/
refusal references still name some archived drafts; those owners should use the
archive and their existing active route rather than assume the draft is live.

## Retired module deletion

tools/componentizer/component_link/test-parameter-debug.cpp was a diagnostic
helper for test_scalar_arg_packets.py. CLEANC commit 30d105c9b8 deleted that
test's explicit helper build. Current exact-name scanning across Makefile,
tools, runtime, tests and .github finds no caller. Pytest collects Python
files; lit selects explicit cases.json sources; toolchain.build compiles
explicit source arguments. No running command names the helper. Only static
historical snapshots and modules.csv's no-direct-caller row refer to it.

The file is clean and last changed October11. TREE deletes this single orphan
helper, retains parameter_debug.h and live production code, and makes no
rename or module move. The current area-based code map remains accurate.
No runtime or KVM behavior is reached by this deletion, so reachability and
diff checking are the relevant validation; no new test is added.

## REVIEW closure and remaining owner work

All 47 approved IDs are reconciled against current code and history in
decisions.csv: 24 already landed (including TREE's 034 and 038), one superseded
(001), one withdrawn (008), and 21 open or partial. Existing owner handoffs
remain in force; active TESTCUT/lesson files are preserved. REVIEW-044's W6
lesson is present only in the dirty owner text, and must be retained in its
owner's commit.

036, 041, 051 and 058 remain genuinely open in old clean kernel source. They
need a changed kernel build and matched focused KVM checks; this inspection
does not establish that they require full whole-image evaluation. They are
handed through this commit to LINK, along with the current TESTCUT fixture
changes. TREE does not claim these fixed or use an old image as acceptance of
new kernel code. 042/043 also overlap active fixture changes and retain their
existing module owners.

The final observation before this record has 1443 foreign dirty entries,
including 1287 active deletions. None is restored or staged
by TREE. All 43 original old entries (including the kernel/gitlink pair) have
a retain/commit or reversible archive decision; 14 archive patches pass a
forward apply check. New recent entries are included as protected. The shared
tree therefore remains unclean until owner commits close. Final rung numbers
still require one clean commit; no new numerical result is claimed here.

## Support left behind by the approved TESTCUT

TESTCUT d5724826bb removed test_results.py, test_symbols.py and
test_recover_constants.py, including their last explicit builds of
tools/aot/test_result_driver.cpp and test_symbol_driver.cpp. Both remaining
helpers are clean, older than 24 hours and have standalone diagnostic main
functions. No current Makefile, tools, runtime, tests or .github source names
either driver; build() requires an explicit source, and pytest/lit do not
discover these C++ files. TREE removes just these helpers, retaining the
production headers they exercised. No executable behavior is reachable by
their deletion and no additional tests or modules are added.

The transient stale staged test entries observed after TESTCUT have cleared
through the owner path without TREE altering any foreign index entry. The
current working-tree difference is back to the active workstreams' recent drafts.

## Further retired compiler fixtures

Four additional standalone C++ fixtures lost their final explicit with_name
build calls in TESTCUT d5724826bb: idioms/test_local_suffix_sets_native.cpp and
native_set/test_runtime_capture_storage.cpp, test_scalar_linker_aliases_image.cpp,
test_direct_storage.cpp. Current executable/config sources and command
registrations contain no references; pytest, lit and toolchain.build do not
discover them automatically. All four are clean and last changed October16-29.
TREE deletes only these 8,046 bytes of orphaned support, retaining the
production headers. Static reachability and diff checking are the relevant
validation; no behavior test or implementation is added.

## Remaining confirmed standalone executables

Eleven more old, clean executables lost their explicit callers in TESTCUT
d5724826bb. decisions.csv records every source/caller pair. Filename and stem
scans include current sources, config, registrations, tracked and untracked
test inputs. None is discovered automatically by pytest/lit/toolchain.build
or named by a running process. These 69,200 bytes are standalone diagnostic
main programs, not production passes or include-only source snippets.
Historical lesson references to asm-memory/mc-form probes remain historical.

The deletion explicitly excludes test_static_storage_vars.cpp (current
documented compile command), test_ops_bindings.cpp (command documentation),
test_flexible_kernel_uses.cpp and test_retained_storage.cpp (config stems).
All production headers remain. No current module was renamed or moved.

## REVIEW-051 completed with real focused execution

Kernel 4ec1d9d8fb618a6249daa8e417b355b8e5fe0be3 is pushed before this parent
pin. task_view_prepare retains task_view_slot's checked result in the existing
binding, discovers all bindings against one Native snapshot, then writes from
those slots. The second NR_syscalls-by-bindings mapping is removed. Scope,
uniqueness and protected-control decisions remain in their original owner;
no ordinary Linux call path changes. Two files change by 5 additions/7 deletions.

The full existing test_kernel_rule_decisions passed: 1 passed in37.28s, raw
results/tree-triage-20261103/review-051/kvm-libbpf-convention/. It covers actual
task-rule creation, protected bpf slot, overlap rejection, disjoint/composed
syscall selection, rollback, fork inheritance, sleeping-frame updates and
subtree behavior. No new test or assertion skip was used.

Four prior real failures are preserved under the same review-051 raw directory:
missing fixture VAR from an older encoder; a dynamic bpftool missing its guest
loader; the explicit-cache L6 assertion under AUTOBIND=y; then a stale raw -1
expectation after the target syscall checks had already passed. Existing
REPRO-maintained pahole, statically linked real bpftool and fresh module/Core
resolve the first two. The matching L6 profile differs from the seeded profile
only by AUTOBIND=n; ENTRY_LINK/PTVIEW and other options are unchanged.

Current libbpf bpf_link_create returns negative errno, not raw syscall -1.
The two old controller expectations now require -EOPNOTSUPP while retaining
the errno EOPNOTSUPP checks. fba3b4efa4 pushes that two-line fixture repair
separately; every existing KVM check still executes.

Heavy compilation/linking followed the maintainer's memory condition. The
existing TREE process paused only its own make schedulers when shared memory
fell below12GiB, then resumed at20GiB; no other workstream was interrupted. All build
and fixture outputs are private scratch, not new retained runtime configuration.
Concurrent CODEGEN JIT draft bytes are recorded. This focused result does not
establish a clean-commit final measurement or validate AUTOBIND=y's old cache
assertion; final numbers still require owner commits and the measurement workstream.

## REVIEW-058 completed with the same real fixture

Kernel d10a192db409545cc726e7ea699cfe5cc8f68d6d is pushed before this pin.
ebpfos_module_symbol owns one module kallsyms walk; the existing function
entry reuses it with the same GLOBAL/WEAK, defined FUNC and resident MOD_TEXT
rules. Storage reuses it with the same OBJECT/minimum-size rule, then the
existing operations_storage_range alone owns its resident data bounds. The
change is 10 additions/21 deletions, confined to the original two modules.

The complete existing L6 KVM passed again: 1 passed in30.71s; raw
results/tree-triage-20261103/review-058/kvm/. Fresh module BTF identifies Native
canaries as ELF GLOBAL HIDDEN FUNC and l6_original as LOCAL OBJECT16B.
The current controller loads both canaries with the module BTF FD and creates
the operations map with that FD and l6_original VAR. These execute both
function and named storage lookup paths, plus all existing rule/task/syscall,
lifetime and rollback controls. No new fixture, test or assertion change.
Weak-function and duplicate-name negatives were not newly executed; their
predicates are preserved by direct code review.

Memory was checked before object and global build phases. One interrupted
SSH wait was recovered only after checking actual source, cache and process
state; it caused no duplicate build. A diagnostic shell initially matched
its own process pattern, which was corrected before any restart. No OOM was
attributed from that transport failure. The same AUTOBIND=n scope and
concurrent CODEGEN draft limits apply; this is not final clean-commit coverage.

## REVIEW-036 safe client migration completed; decoder still pending

a5856a026f pushes the five positive-client migrations and the existing contract
paragraph before retiring the decoder. The original REVIEW listed three source
files; current generated_operations_check and NativeABI stack_link_driver also
used positive bare arrays. All now use the already-supported scoped records.
The malformed old-format negative remains deliberate. Current image_link.c,
stack.c and recent Python wrappers are untouched. Six owned files change by
21 additions/14 deletions; stack members are reused instead of a new helper.

Six component-version host tests pass. All changed C paths have real linked
controller builds, including the existing generated/autobind static recipe with
-Wall -Wextra -Werror. The complete existing L6 client KVM passes in36.54s under
the current dual-decoder Core; raw review-036/client-kvm validates migration
through the existing scoped path. This is not yet acceptance of decoder removal.

Independent source review finds no blocker across all clients and proposed
decoder/UAPI removal: Core/module scope, descriptor lifetime, copied control/
disjoint targets, cleanup and knownflag behavior remain; the layout is unchanged.
The combined proposed change is net-8 lines without new tests or helpers.

The new Core build is paused when shared memory is below12GiB. Extra complete
integrations are not claimed: the NativeABI isolated baseline/current attempts
both fail on the preexisting _Bool declarations, and current module_rules lacks
legitimate renamed-scoped.o/renamed-step.o. No compatibility shim, fabricated
alias, changed assertion, source checkout or foreign-output mutation substitutes
for these. Decoder validation and the final kernel pin remain pending.

## Shared-memory link termination during REVIEW-036

At12:11UTC the native ld.lld process was killed: make137/build rc2.
The new decoder had compiled; this is not a compiler/verifier/JIT rejection.
The observed cgroup counters were oom_kill4/oom_group_kill0; denied dmesg means
no per-PID OOM attribution is available. Other source/opt workloads were active.
The Workspace and compiled cache survived. Older complete image artifacts
remain the prior058 result and are not evidence for the new decoder.

Only TREE's own make schedulers were paused/resumed as memory changed; no
other workstream process or resource setting was altered. One same-command cached
link retry began after a fresh17GiB headroom observation. Initial and retry
logs remain separate. An absent optional /usr/bin/time launcher started no
build; it was removed without installing anything or changing compiler flags.

Resource-owning workstreams: please use this same-window evidence when coordinating
ongoing heavy work; no new concurrency policy or forced interruption is added.
Final decoder execution and pin remain pending until the new build and KVM
actually complete. This record does not promote the previous image or a
successful trigger into acceptance.

## REVIEW-036 decoder completed

Kernel771829d85356573050785c889c30af5af76d7dc0 is pushed before this pin.
The kernel has one function-record decoder; function_prog_fds must be zero.
The function_flags name, accepted flags and physical UAPI layout remain;
the reserved2 source alias and raw-ID/program-FD decode are removed. All five
positive clients migrated first in a5856a026f. The existing malformed negative
remains. Kernel6+/21- and clients/docs21+/14- combine to net-8 lines, with no
new test, helper, source checkout or active foreign-file edit.

Independent source review found no blocker, including descriptor lifetime,
Core/module scope, reused stack members, copied control/disjoint targets,
known flags, cleanup and count0 behavior. Six existing producer host controls
pass; all changed C clients have linked static builds. The complete existing
L6 passes both before retirement through scoped records (36.54s) and after
fresh Core/module/controller regeneration (25.87s). Raw decoder result:
results/tree-triage-20261103/review-036/decoder-kvm/.

The first killed link was preserved; the same-command incremental retry
completed with fresh headroom and no configuration/source workaround. OOM
counter4 did not increase during retry/final KVM. No per-PID OOM attribution
is claimed. The final image is the new completed decoder build, not the older
058 image left behind by the killed link.

Validation limits remain literal: full NativeABI integration was not executed;
its isolated baseline/current setup both reject existing _Bool declarations.
AUTOBIND integration and the renamed-module full case are unexecuted; the
latter lacks legitimate renamed input objects. No shim/alias or skipped check
substituted for these. This is focused shared-tree evidence with concurrent
CODEGEN draft captured, not clean-commit final measurement.

TESTCUT d5724826bb supersedes REVIEW-039 by removing the duplicate guest
test (the helper-only source still exists), and059 by removing its old file. Other recent workstream drafts remain owned and protected.

## Final observation and handoff

At2026-11-03T12:51:31.896462+00:00, 147 parent dirty entries and 1 nested dirty source
remain. They are preserved and individually recorded in the final observation
rows; no new old non-directory orphan was found. The14 archive patches all
passed a fresh forward apply check. No TREE job remains running.

All47 approved review IDs were refreshed against current source/history:
27 landed,3 superseded,1 withdrawn,16 still open. No additional closure among
those16 was found at12:45:47UTC (parent8d0b34bf93/kernel771829d). The canonical
CSV gives exact current code and owner constraints. In particular, clean recent
files are described as clean/recent, old clean ABI/backend work is not falsely
called dirty, source-identity header retention is not adoption completion, and
the W6 paragraph is still only an owner draft. No demonstrated safe old-clean
small candidate remains; broader shared mechanisms keep their existing owners.

TREE saved83small source/config/build receipts under results/.../build-receipts
and removed only the inactive private kbuild directory after exact-path and
active-writer checks:1,167,773,696 allocated tree bytes. All KVM raw outputs and
failed-run diagnostics remain. No source, retained foreign input, weight, data
volume or active process was deleted.

The shared tree is NOT clean. Existing owners must commit the actual drafts
used by passing rungs; final numbers must then come from one clean commit.
Focused host/KVM passes here are not final whole-image or coverage acceptance.


## Maintainer follow-up: REVIEW-047/048/049/055

The maintainer approved these four candidates after the initial triage. LIVE owns
045, 046 and 050; TREE leaves them alone. TESTCUT has stopped. This follow-up
preserves the existing collected cases and the 300-host-test ceiling.

REVIEW-047 still holds: the CFG reader emits `atomic` for AtomicExpr but not the
other source spellings. Its file and the source-obligation fixture contain the
VERIFIER parameter-VLA work, modified at 11:00 UTC on November 3 (about two hours
old at inspection). Their diff changes CFG construction and pointer traversal;
TREE leaves those bytes unchanged. Owner handoff through this commit: extend the
same CFG event classifier for AtomicExpr, __sync builtins and atomic-qualified
accesses, and run the existing atomic consumer controls. Approval does not make
that overlapping recent draft an orphan.

REVIEW-048 removes SourceDomains::cell's second offset/stride calculation. The
source access now matches the concrete slot path already derived by SourceBindings;
anonymous member ordinals are transparent while array indices remain explicit.
The table size/address space, exact definition, constness, volatile/pointer/cast,
prototype and unique-target requirements remain. The complete existing
`test_immutable_source_callback_dispatch` passed in real KVM in 32.07 seconds using
the retained AOTDEMO image. This exercises source metadata and its context
certificates, not a newly built image or final measurement. Independent diff
review found no blocker. Additional scratch-only diagnostics cover anonymous
members, anonymous arrays, multidimensional arrays, packed/nested storage and
out-of-range/unknown/pointer/cast/mutable/volatile cases. Perturbing redundant
binding offsets does not affect results. No collected test was added; code +20/-13.
Raw: results/tree-triage-20261103/review-048/.

REVIEW-049 landed as 7bda2bf3d795a50d2475535c4e6cfd7fbab9726a. The existing pytest
case now compiles/runs the existing C++ harness; its duplicate stubs and generated
checker are gone. All native-sequence/trust/callx restrictions moved to that
harness beside its existing RCU/pure/graph controls. The same one host case passes
in 4.64 seconds; two files +44/-86. Independent diff review found no blocker.
No production or kernel code changed, so no new KVM execution is claimed.
Raw: results/tree-triage-20261103/review-049/pytest.log.


REVIEW-055 landed as e17bf8ad34. `--resume-extracted` and the scratch-TSV resume
branch are removed. Normal runs retain the existing content-keyed source/result
cache. Explicit backend repair uses the same `--reemit-codegen` route with either
the final manifest or completed partial journal rows; unfinished units use the
ordinary unit cache and pipeline. A partial row reuses the existing CompileResults
source/pass identity, excluding the backend being repaired, rather than selecting
old lowered IR by ID/name alone. Old rows without this identity safely replay the
pipeline. Earlier source errors remain source errors. Existing full-manifest
lowered-input fallback is preserved; no additional resume helper remains.

Final reduced host run: all 7 existing controls passed in 16.33 seconds, including
same-ID/name changed-source invalidation and interrupted/multiple-module outcomes.
The original focused header-layout KVM passed: 1 test, 474.91 seconds wall time,
including the resource pause; this is not guest execution latency. Both export
and execution raw guest outputs remain under review-055/kvm/header-layout/.
Production +28/-30; existing test/fixture changes +58/-25, no new test functions.
Independent review found and required the source-identity correction, then found
no remaining blocker on the reduced version. The tests supply the real empty
feature-bits input for these no-alternatives fixtures; compiler checks remain.
Initial host runs (2 failed/5 passed, then 1 failed/6 passed), assembly feature-input
failure and checkpoint timing failure remain in raw logs. Final host and guest
passes follow those repairs. When available memory fell below 12 GiB, only the
same owned pytest scheduler was paused with a PID/start-time receipt; it resumed
at 16 GiB and exited zero. No duplicate guest or foreign process was started/stopped.
Raw: results/tree-triage-20261103/review-055/.

### Test budget and remaining ownership

Collection only, without executing the suite or root conftest's unrelated tool
builds: pytest `--noconftest --collect-only -m 'not guest'`, excluding the same 47
Python-driver paths in tests/compiler/cases.json, collected 230 host cases. The
compiler directory contains 57 lit cases, giving 287 total, below 300. The raw
collection header originally mislabeled the ignored-driver count as 57; that
explanatory header is corrected to 47 (pytest output is unchanged). Relative to
the maintainer's 286 baseline, the extra case is the preserved VERIFIER
`test_variable_parameter_extents_preserve_entry_effects` draft. None of the three
landed candidates adds a collected case or changes lit registrations. The full
suite was not run, and this count is not a claim that all tests pass.

The follow-up lands 048, 049 and 055. 047 remains with the recent VERIFIER source
owner, via the committed handoff above; 045/046/050 remain LIVE's work. Shared
foreign drafts remain in place. No clean-tree final measurement or new whole-image
execution is claimed.


## Continued clean-tree work after e593f81c91

The fresh status snapshot expands untracked directories and includes dirty kernel
sources: 137 files, all modified within 24 hours, with no newly old orphan. Each
path's mtime, last path commit and owner inference is appended to decisions.csv.
Recent mtime is the maintainer's preservation boundary, not proof of original draft
age. Where current authorship cannot be established, the recorded last path owner
is historical evidence, explicitly distinct from a confirmed current writer.
PERF, REPRO and paper artifacts use their owning path; remaining owners should
commit their validated drafts through their own workstreams. TREE does not alter these
recent foreign files or claim that the shared checkout is clean.

REVIEW-005: the old /var/tmp/orgt-test-tools/whole_kernel-split no longer exists.
The three existing ladder recipes still reference it, in eleven inventory_tool
fields. TREE built the existing whole_kernel/split.cpp with the existing test
builder and retained its regular executable at
/workspaces/measure-inputs/compiler/split. All eleven fields now name that durable
input. No wrapper, parallel reader or implementation was added. The existing
measure.py protocol is unchanged: --input MODULE --out DIR --selection-file
/dev/null, reading DIR/functions.tsv. The real supplied gdt_idt.pi.bc and
map_kernel.pi.bc inventories completed, with source paths and no unit bitcode
emitted. Three existing ladder/supplied-input host controls passed in 4.49 seconds;
independent review found no blocker. Only the eleven paths change in the recipes.
This repairs retained-input durability; it neither reruns the whole ladder nor
establishes new KVM/measurement results. A future final measurement still requires
one clean source commit. Raw: results/tree-triage-20261103/review-005/.

REVIEW-040 landed as daa246d28d: the constant-empty object_tables output field had
no current consumer; its old assertion driver was already removed by TESTCUT.
Delete only that field. The complete existing immutable callback KVM passes in
95.31 seconds. REVIEW-037 landed as c496b18b3e: remove the unused Graph::report
closure and reachable_contexts, retaining SourceDomains' shared propagation and
Python discovery's actual worklist. Concrete callback graph facts and the existing
Python consumer output are unchanged except the removed field; the same complete
existing KVM passes in 21.51 seconds after the required memory wait. These are
separate small commits; no tests were added. Raw: review-040/ and review-037/
under results/tree-triage-20261103/.

Dead-code follow-up eeca5a2fbd removes three clean, roughly 299-303 hour old manual
harnesses: component_link/test_native_query_scopes.cpp (94 lines),
test_native_reader_scopes.cpp (67), test_opaque_source_identity.cpp (73).
Filename/stem and dash/underscore scans across tools/runtime/tests/scripts/current
docs find no caller, command or config. Only archived onecode inventories and
October27 compiler-source snapshots name them; the current code map explicitly
marks those inventories historical. Pytest discovers Python only, lit uses its
explicit manifest/.ll/.test route, and the C++ builder requires an explicit input.
No running command names these harnesses. They were unregistered October24 manual
controls; no TESTCUT caller deletion is claimed. Their live production headers
and consumers in batch_driver.cpp/compiled_imports.cpp remain. The deletion is
234 lines / 17163 source bytes, with no registered-test or runtime change, so no
unrelated KVM run was added. Raw reachability and input metadata:
results/tree-triage-20261103/deadcode-followup/.


REVIEW-042 landed as 8d9d509b6f using the maintainer-approved saved-export
alternative. Current jit.finish calls merge_native, which consumes the actual
native payload and marks its section kind zero. Final relinking now retires the
transport section by its whole name regardless of legacy PROGBITS contents.
Existing host and KVM cases carry a nonempty legacy note, rather than requiring
an empty spelling; the KVM case also checks current export consumption before
adding that legacy form. Two existing host parameter cases pass in 1.41 seconds;
the original focused runtime-immediate KVM passes in 17.30 seconds, with export,
native and JIT return codes zero and equal native/JIT output. Three files +7/-9;
no new test functions. Independent final-diff review found no blocker. Raw:
results/tree-triage-20261103/review-042/.

A second ownership snapshot at 14:02 UTC includes 140 expanded dirty sources,
all still under 24 hours, including new VPOINTER storage tests and LIVE private
holder records. Some earlier drafts have meanwhile been committed by their
owners. All recent foreign sources remain untouched. Collection-only budget
refresh: 230 host pytest plus 57 lit cases = 287, unchanged; 47 Python lit-driver
paths excluded as in the normal conftest. This executes no full suite and makes
no suite-pass claim. Raw: results/tree-triage-20261103/refresh-final/collection.log.

Owner handoffs remain concrete: REVIEW-024 repeats callback FUNC/layout selection
in operations.c and function_entries.c; LIVE changed the latter in kernel
0bd8f9552 at 13:30 UTC, so TREE preserves it. Its eventual validator merge needs
the existing generated_operations[unions] control (and prototype/null boundaries),
not only the L6 rule check. REVIEW-047 remains with the recent VERIFIER CFG/VLA
work; REVIEW-044 is the recent REORG/shared lesson draft and remains in place.
045/046/050 stay LIVE-owned. REVIEW-019's third reader actually consumes LLVM DI
annotations rather than BTF, so a BTF-only helper is not a drop-in replacement;
its common-reader feasibility is being checked separately without touching
current sources. Clean approved compiler/layout items are being implemented in
their existing modules, rather than treated as owner-blocked solely because they
need coherent multi-file changes.


REVIEW-043 landed as c8c6f1cb9d. The existing component_link/unit_types.h now
owns complete source-record enumeration; source_ownership and migrate/layout_types
reuse it. The helper preserves record order, duplicates, zero-sized records and
forward-declaration exclusion. Each caller keeps its original schema and filters:
source ownership includes anonymous structs/classes/unions/inheritance, while
migration keeps its named-struct policy. local_layouts remains unchanged because
it walks local-variable/BTF relations, a different population. No CLI substitution
or new module is introduced. The existing registered source-ownership driver
passes with added checks for these differing record populations and the actual
layout-types classifier's existing side/epoch behavior. The original header-layout
refresh KVM passes in 24.91 seconds using a freshly built existing exporter and
retained SECTION image/UNITS compiler/asm codegen. Production +19/-16; existing
fixture +37/-1; no new registered case. Independent diff review found no blocker.
Raw: results/tree-triage-20261103/review-043/. Two terminal private test/exporter
directories, 25554944 allocated bytes, were removed after retaining receipts;
shared caches and input trees remain.

REVIEW-014 landed as 6b10f641b986d4060892c8931b98f7b829cdd406. Native sequence
and named-register lowering now share the existing nativeRegister/bpfRegister
parser and mapping. The parser also returns alias width; LLVM chooses GPR/GPR32
and resolves the physical register by encoding, rather than confusing encoding
indices with LLVM enum values or adding another native mapping table. The existing
reserved stack/frame registers and all supported aliases retain their behavior.
Unmapped names are still decided by actual backend emission, without a preflight
filter. Two authoritative patch files change, +57/-30 patch text; actual target
source grows by 23 lines for shared width decoding and safe LLVM register lookup.
This growth is needed to replace the private six-name list with the common rule.

The existing build-native-backend route rebuilt only the modified BPF target
(47 steps) against the installed LLVM SDK, with a private output and read-only
pinned upstream inputs, no clone or modification of active REPRO products.
52 real 32/64-bit read/write objects pass; nine unsupported/unmapped names match
the baseline backend's body-error exit 8, diagnostic and zero-byte output. Initial
probe setup errors (missing required DataLayout; an incorrect expectation that
fatal emission unlinks its empty output) are retained as preparation errors, not
compiler regressions or native-tier results. The unchanged existing native-sequence
KVM driver passes all 368 return/memory/saved-register/IRQ comparison rows, including
eight named-register stack/frame alias/self-write rows. Normal-tier/frame negative
controls and module load/check/unload/launch complete as expected; trusted code
actually executes through the JIT. No test function was added or removed. Raw:
results/tree-triage-20261103/review-014/. No whole-image run or coverage result is
claimed. Private build cleanup follows retained evidence publication.


The remaining unregistered untrusted-address harness was removed in 3478fdd1e6:
tools/componentizer/component_link/test_native_untrusted_address.cpp, 60 lines,
2974 bytes, clean and 374.12 hours old. Filename/stem and registration searches,
full available -S history across code/tests/Makefile/conftest, current process
arguments and current experiment commands found no executable caller. Twenty
experiment references were historical inventories/provenance rather than commands.
Its four-argument invocation also fails against HEAD's five-argument API, identically
in the unchanged baseline; that stale private harness was not repaired or registered.
The production native_untrusted_address.h remains reachable through native entry
ABI/address headers. Raw: results/tree-triage-20261103/deadcode-untrusted/.
Together with the three prior manual harnesses this follow-up removes four files,
294 lines and 20137 bytes, with no change to registered test count.

REVIEW-015 is reconciled as already landed in 81f812260e, rather than partially
open: all five sites named by the candidate now call asmPseudoClobber in the
existing asm_lifter helper. hardware_fences, percpu_local_bits,
percpu_local_effects, percpu_current_offset and whole_kernel/native_sequence_inputs
share that predicate. The current-offset idiom keeps its explicit memory-effect
exception. This is a scope correction from live source/history inspection, not
a new implementation or test result. Unrelated backend internals are outside
that candidate's five-site scope.

REVIEW-031/032 remain with VABI: kernel/kernel/bpf/btf.c has a recent VABI path
commit and a November 3 working edit. The older native_abi.h counterpart cannot
be changed alone to satisfy the coherent shared-reader candidate. REVIEW-016
likewise intersects the recent namespace_private_bodies.cpp draft. TREE preserves
these current owners' edits; the handoff is recorded in this commit.


REVIEW-018/022 landed together as e97546a5bd14f1405b93f2c9609091c49479eeda.
The existing native value-register decoder now carries File/Bits/Count/Fixed
through operand facts; tied operands, transfer keys, modifier printing, carrier
moves and x87 spills consume those facts directly. name() remains presentation.
The changed metadata is private to the existing backend pipeline, not an ELF
interface or another module. Transfer keys still separate x87 source widths.
Two owned paths change +67/-56 patch/fixture text; actual backend source +8 lines.
The existing vector_operands fixture now makes MMX and XMM results observable in
the same C function and registered case; no function/case is added. Correction:
the earlier unchanged REVIEW-014 fixture covered XMM and x87, but did not cover
MMX runtime execution. MMX runtime coverage begins with this fixture extension.

The existing modified-BPF build completed 44 steps. An initial C++ local name
collision was fixed with local scope; its failure log is retained. Twenty-four
actual object controls spanning MMX/XMM/YMM/ZMM/high-EVEX and x87 widths exactly
match the REVIEW-014 baseline's eBPF/native payloads and frames. The entire fixture
is NOT byte-identical: three x87 fragments permute private 16-byte spill cells,
with every access following the bijection and unchanged operations, widths,
registers and frames. A shorter displacement reduces a record by eight bytes,
so following record-offset immediates change consistently. Both objects and
disassemblies, the initial failed parity assertion and the explanation remain raw.
The complete existing native-sequence KVM executes 368 comparisons, all matching
return/memory/saved-register/IRQ state, including eight MMX/XMM vector comparisons.
Module/check/normal-tier-frame negative/unload/launch receipts are all zero.
This is trusted execution on the retained matching image, not a new whole-image
result; YMM/ZMM/high-EVEX object controls were not executed in KVM. Raw:
results/tree-triage-20261103/review-018-022/. Independent final diff review passed.
No Ninja process was actually paused: the attempted pause found no running job.
After preserving inputs/objects/commands and verifying no /proc cwd/exe/fd/maps
users, completed private REVIEW-014/018 build directories were removed, about
124 MiB. Shared compiler/REPRO/image inputs remain.

REVIEW-019 landed in kernel ac5b88ec7a86da2196cb592182b852683dc98e59, pushed
before parent b9f88938a4. The existing portable function_layout.h now owns the
cold decl-tag iterator and length-aware component.target decoder. Kernel argument
and export readers and the libbpf runtime reader share traversal; LLVM retains
its distinct DI tuple traversal and shares the decoder, preserving embedded NUL
bytes and explicit length. All aliases and their order remain available; the
upstream single-value helper would reject duplicate aliases and was not substituted.
The same existing host case checks function versus parameter tags, alias order,
missing-target fallback, other functions and base/local split BTF. Kernel count
semantics include the base BTF. Three kernel headers change +32/-16; three parent
paths and gitlink +55/-10. No new header/module/case or ordinary-call-path check.

The final host case passes in 14.88 seconds. Actual LLVM multi-alias/byte-string
consumer diagnostics pass; existing argument/context header controls pass 24/351
assertions. A private configured Core and matching module exercise the real
contexts KVM (18.77 seconds), and the existing registered source-assumption entry
metadata KVM passes in 29.75 seconds. Main/name/id compositions load two verified,
zero trusted programs with the actual provider IDs 89788/89782 despite opposite
name/cache hints; publication/restoration checks pass with pipeline_bugs zero.
Bad/conflict compositions intentionally fail and retain original behavior.

Preparation failures remain distinct: first stock module modpost lacked
Module.symvers, then stock configured modules supplied it. The initial completed
Core selected system pahole1.25 because an environment PAHOLE did not override
Kbuild's assignment; callback-table VAR was absent and contexts stopped ENOENT
before program loading. A make command-line PAHOLE selected the maintained wrapper
and its 1.31 encoder; actual callback VAR (89781) and FUNC facts were confirmed,
matching modules/expected IDs regenerated, and the unchanged KVM passed. Both
producer configurations and attempts are retained. The existing configured-BTF
lesson records the recurrence. This is not a verifier/JIT refusal or a clean-tree
whole-image acceptance: the private Core also includes preserved concurrent
kernel working edits, including LIVE function_entry_slots.h. Raw: results/tree-triage-20261103/review-019/.

Final collection-only refresh executes no suite: 230 host pytest plus 57 lit
cases = 287, below 300, with the normal 47 Python lit drivers excluded. Raw:
results/tree-triage-20261103/close/collection.log. TREE's changes add no registered
case. The latest expanded ownership snapshot is appended to decisions.csv.
Staged renames can preserve old mtimes: the current array-storage/BTF-storage
header renames are an active foreign index change, not orphaned old edits.
Those entries and every recent foreign draft remain untouched. This shared tree
is still dirty; final paper numbers must wait for the owners' commits and one
clean commit. Remaining coherent owner handoffs include 016, 024, 031/032, 044,
047 and LIVE's 045/046/050; 041 still needs its actual writable-object mechanism.


After evidence commit 7b0ca2d68c was pushed, the terminal REVIEW-019 private
build tree was removed after an empty holder scan: 6230 files, 1183350784
allocated bytes (about 1.10 GiB). Small configs, source/LLVM inputs, expected IDs,
actual module BTF, commands, failure and passing guest receipts remain under
results/tree-triage-20261103/review-019/. Shared callback-context inputs and all
foreign builds remain. No TREE jobs are left running; owned implementation paths
are committed and pushed. The final source state still contains foreign workstream drafts.


The next TREE continuation refresh at 2026-11-03 15:44 UTC finds 135 expanded
parent/kernel dirty entries, down from the prior 165-entry snapshot; 32 prior
entries are no longer dirty and eight entries have new/changed working bytes.
Every remaining edit is under 24 hours old. Current mtime and latest path commit
were checked for every entry; unchanged entries retain their earlier decisions,
and the eight changed/new rows are appended below. New reachable-verifier records
belong to VERIFY by their path and related working source, while unconfirmed
individual writers remain marked as inferred. No older orphan was restored or
archived in this refresh. Raw snapshot: /var/tmp/tree-refresh-resume-20261103.json.
The previous staged live header moves have been committed by REORG; TREE did not
rename or move them.

Four newly approved candidates, REVIEW-060 through 063, still hold and are
handed to current owners through this commit. REPRO: 060 intersects the current
run.py draft; let all consumers use the feature table its environment selected.
061 is a two-line duplicated bpftool build recipe, but capture-features.sh was
just landed by REPRO in 6cef8b8fce; its current producer work remains with REPRO.
LIVE/LINK: 062 needs one coherent retirement of the scoped-functions flag across
kernel and every client; image_link.c is a recent LIVE draft, and changing only
the definition or reserved-field test would break compilation/publication.
CODEGEN/VERIFY: 063 concerns the differing native-frame alignment calculations;
JIT bc6f7d279 uses floor eight plus the record flag bump, whereas verifier
f92b76f8f retains floor sixteen. Both are recent owner paths. TREE does not
change one side alone or start another whole-image run.

Existing holds remain concrete: 016 intersects both LINK's dirty link_units.cpp
and REORG's recently committed source_static_variables.h; 031's planner now uses
cell_function_parameters but btf.c retains its own ellipsis decoder; 032's wide
entry still lacks a nonzero named-parameter model. Their coherent source/ABI
changes remain with the current owners. 039 and 059 are confirmed superseded by
TESTCUT d5724826bb: the duplicate guest case was removed while its prepare helper
remains, and test_btf_method_slots.py and its duplicated harnesses were deleted.
No new implementation, host-test execution or KVM pass is claimed for this
queue refresh.


The next retired manual group landed in b7811060d3: test_native_argument_capture.cpp
(34 lines/2517 bytes, 249.82 hours old), test_native_pointer_transport.cpp
(57/3835, 251.84 hours), test_native_result_returns.cpp (37/1921, 243.58 hours)
and test_native_call_transport.cpp (112/7462, 439.58 hours), all under
component_link. All four were clean HEAD-equal standalone mains before deletion.
Current filename/stem/dash searches, explicit build sources, pytest Python-only
discovery, lit suffix/manifest registration and running processes find no caller.
All 28 experiment references are CSV inventory/source/provenance/retirement
metadata, not current commands or configuration. Full nonshallow code history
finds registration/removal of a related Python/lit pointer route; that Python
called entry_abi, not this C++ harness, so it is not claimed as a deleted direct
caller. No current direct caller for these four C++ mains was identified.

Production image_link.cpp DOES exist and remains untouched, as do the live
native_pointer_transport.h users entry_abi.cpp/native_entry_pointees.h and kernel
native_result_returns.h through koperation_native_results.h. An initial unverified
commentary assumption about the image_link.cpp include was corrected before any
deletion; its supposed absence is not part of the reachability justification.
The removal is four files, 240 lines and 15735 bytes; no live module moves or
renames, no test registration or production behavior changes. Independent source
and reachability review found no blocker. Raw receipts and historical reference
schemas: results/tree-triage-20261103/deadcode-transport/.

Closing collection-only inspection remains 230 host pytest plus 57 lit = 287,
with 47 Python lit drivers excluded and 289 guest tests deselected; no full-suite
or KVM execution is claimed for removing unreachable code. Raw:
results/tree-triage-20261103/resume/collection.log. All TREE jobs are terminal.
Recent owners' working files remain in place; additional changed/new entries
since the all-path snapshot are appended to decisions.csv. The checkout remains
shared and dirty, so a clean final measurement commit is still pending owner
publication, rather than achieved by discarding drafts.


Production-only retired routes were removed in cda5722778, 485 lines and
23723 bytes: tools/aot/recover_constants.cpp and idioms/pointer_argument_bits.cpp,
idioms/pointer_register_state.cpp. Each was clean HEAD-equal and older than
24 hours immediately before deletion; exact ages, mtimes and last commits remain
in deadcode-production/deleted-inputs.json. TESTCUT d5724826bb deleted their last
explicit tests, including the build('../aot/recover_constants.cpp') invocation
and both shared-plugin builds/opt pass selections. Current source, configuration,
manual commands, process arguments and compiler command catalogs contain no caller.

The two plugins only register exact named pipeline-parsing callbacks, with no
automatic optimization extension point. The driver discovers explicit commands.json
sources rather than all C++ plugins; the current idioms catalog exposes only
build-field-write-table. The whole-image source_key glob reads C/C++/headers for
source identity, not compilation/loading. Deletion changes that ordinary identity
without leaving a missing explicit file or changing a selected pipeline. Current
code-map has no candidate path/name row, so no live map edit is needed. Three
ops_* modules were retained because their current plan documents contain actual
clang++ and executable commands; unregistered alone was not treated as dead.
Independent source/registration review and current compiler/idioms --help commands
pass. This is reachability and CLI-discovery evidence, not a KVM or runtime pass;
no test registration changed. Raw: results/tree-triage-20261103/deadcode-production/.


The complete remaining C++ inventory initially contains 240 tracked test sources:
38 have current references/paired Python, twelve are recent or dirty, and three
are non-standalone fixtures. The other 187 are only candidates, not automatic
deletions; bare executable aliases, actual manual commands and source/compile
metadata must also be resolved. A concrete preservation decision is
component_link/test_native_argument_requirements.cpp: REVIEW-019 actually used
its 24 header controls in this session. It remains a current manual validator
despite old mtime and no registration. Further candidate checks include those
actual current-workstream command inputs; no registration-only deletion rule is adopted.

Two closed standalone groups landed: b2316a7752 removes record_writer_fixture,
record_writer_runner, scalar_object_fixture and scalar_object_readers (four
files, 347 lines, 23031 bytes); dd885705b3 removes object_context_layout,
object_context_runner, optional_writer_context, scalar_entry_proofs and
retained_rcu_scopes (five, 289 lines, 16650 bytes), all test_*.cpp under
component_link. Full/bare/dash current command aliases, configuration, processes,
paired Python and complete available code history were checked. optional_writer's
actual former Python caller used Path(__file__).with_suffix('.cpp') and the
CONTEXT_HEADER compile input; TESTCUT d5724826bb removed that Python/lit route.
For the other eight no historical direct code caller was identified. Remaining
experiment references are archival source/inventory/result/identity CSV metadata.
All nine were clean, old and standalone, and their production headers remain.
Independent source/scope review found no blocker. No registered test changed.
Raw per-file ages/bytes/history and proofs: deadcode-remaining/groups/*.json.

4960a2d54a removes ten old clean orphan headers, 880 lines and 49106 bytes:
component_link/native_entry_registers.h and native_result_registers.h;
effects/asm_body_calls.h; idioms/affine_read_loop_control.h,
affine_read_loop_states.h, multidigit_induction.h, periodic_read_loops.h,
shift_loop_bounds.h; native_set/native_private_symbols.h and scalar_boundary.h.
Their names and every exported API have no surviving executable/test/config
include/caller, and they contain only inline helpers/planning structures.
Nine lost their executable parents in retired-route removal 30d105c9b8;
scalar_boundary's final export readers disappeared in 2821a1cef9/4d5a81b24d.
The two remaining periodic-loop lesson links are historical discussions, not
manual commands. No current code-map entry or automatic forced-include/PCH route
exists. Source-key hashing, text refusal inventories and source snapshots inspect
present files without including/executing these helpers. Raw: deadcode-headers/.

b39248db9f removes the resulting closed five-header dependency cut, 354 lines,
18062 bytes: loop_backedge_exit.h, scalar_input_layout.h,
scalar_result_arguments.h, scalar_shift_domain.h, scalar_result_layout.h.
The first four have no remaining parent after 4960a2d54a; the last has only two
parents inside the same cut, input_layout and result_arguments. All API uses
are intra-group, with no standalone entry/registration/current manual command.
Each file was rechecked clean HEAD-equal and older than 24 hours immediately
before removal. Raw: deadcode-header-closure/. This is static dependency closure,
not a claim of compiler/KVM execution or final image acceptance. The separate
live pointer-transport and kernel result-return helpers remain unchanged.


b4dfc3dea6 removes runtime/tests/fixture_driver.h, 54 lines and 2199 bytes.
The sole fixtureCases template has no current include/instantiation. Its eight
experiment client includes/calls were removed in 3bb6ad911b; the advertised
tools/rt.py run command is absent from the current catalog. Actual known recipe
and active-workstream metadata searches found no caller. The source was rechecked
clean HEAD-equal and old immediately before deletion. Independent template/source
review passed; no new test or runtime execution is claimed. Raw:
deadcode-fixture-boundary/.

Three superficially similar leaves remain. layout_callback_source.h supplies the
cb_dispose/cb_invoke/cb_release bodies corresponding to the current callback
fixture's externs, entry-address array and calls; its current KVM/input family
also contains recent owner drafts. The two recorded atomic32/64 generated headers
belong to emitAtomic's dynamic family naming and emitAll's current 32/64 producer,
selected through p-x86-koperation-data with expected-ids logical entries. Literal
filename absence is insufficient for these body/prototype/generation interfaces.
Their preservation reasons are recorded per path in decisions.csv.

The targeted current-recipe follow-up on the eighteen removed production paths
(three sources and fifteen headers) found no actual missed caller or reason for
forward restoration. Scope is bounded and explicit: 146 seed references include
duplicates and historical status references, rather than 146 unique active
producers; traversal visited 218 paths, read 205 text recipes/scripts and skipped
thirteen large non-producer catalogs/outcomes/export manifests. The exact list and
skip limits are retained under deadcode-production/current-recipe-*.txt. Latest
plain active-workstream command logs and processes were also checked. The C++ agent
reuses those same 205 files for its thirteen deleted harnesses; no concrete
selected regeneration recipe requiring them was found. Generic emitted root/packet
names alone are not unique producer identity. This is a conservative known-recipe
inspection, not a claim to have scanned every file in every Workspace archive.

Approved-queue state advanced through owner commits: REVIEW-063 is already landed
by CODEGEN 46de7b0bf0, kernel d470a07b2. The verifier and JIT now share
bpf_native_stack_alignment, preserving wider alignments while using floor eight
and the record flag-eight bump; verifier padding is charged only above eight.
TREE checked the source and read the owner's focused KVM record, without rerunning
or claiming it as a TREE execution. 060/061 still belong to REPRO. 062 remains
coherent owner work: image_link.c is now clean but its latest source commit is
ADMIT e8394cd6e3 at 16:18, replacing the earlier dirty-LIVE observation. No approval
beyond 063 was present at the last queue refresh.


The remaining cold standalone-main frontier was checked against working and
indexed full/bare/dash aliases, paired Python drivers, current workstream commands,
205 selected canonical recipes and active processes. Historical CSV provenance
was distinguished from executable callers; ambiguous bodies, manual validators
and generation counterparts remain. No registered test or implementation API
was removed. Source-only static reachability, not KVM execution, justifies:

- c6f563ffb9: atomic-footprints, 5 files, 257 lines, 15754 bytes; raw `results/tree-triage-20261103/deadcode-remaining/groups/atomic-footprints.json`.
- ecb2cb720a: cold-metadata, 6 files, 344 lines, 23713 bytes; raw `results/tree-triage-20261103/deadcode-remaining/groups/cold-metadata.json`.
- 49dcab1d04: field-effects, 6 files, 281 lines, 18913 bytes; raw `results/tree-triage-20261103/deadcode-remaining/groups/field-effects.json`.
- 61d1bf927c: pointer-fixtures, 6 files, 252 lines, 13924 bytes; raw `results/tree-triage-20261103/deadcode-remaining/groups/pointer-fixtures.json`.

2b59964528 removes the buffer-cursors group: 6 files, 347 lines, 19422 bytes; proof in `results/tree-triage-20261103/deadcode-remaining/groups/buffer-cursors.json`. No registered test removed.

b8ee0c7843 removes the cold-scalar-abi group: 4 files, 363 lines, 20781 bytes; proof in `results/tree-triage-20261103/deadcode-remaining/groups/cold-scalar-abi.json`. No registered test removed.

a16c00daf9 removes the pointer-source group: 6 files, 270 lines, 14953 bytes; proof in `results/tree-triage-20261103/deadcode-remaining/groups/pointer-source.json`. No registered test removed.

New maintainer approvals at 2026-11-03T17:58:56.159438+00:00: REVIEW-062 explicitly transfers the coherent scoped-function flag retirement to TREE; its ten source/client paths were clean before editing, the unrelated kernel function_entry_slots.h draft remains untouched. Existing component-version host controls pass six cases; fresh-kernel KVM is still pending. REVIEW-064 overlaps LIVE source_bindings.h drafts; LIVE should place the transparent anonymous-path helper beside its owning ordinal minting and call it from binding_domains. BACKLOG-003 overlaps LINK section-metadata KVM drafts; LINK should connect device-table symbol choice to actual prepared inputs/current recipe, preserving the device-table KVM coverage. These are concrete approved owner handoffs, not permission requests. BACKLOG-001/002 are under current VERIFY-overlap inspection; BACKLOG-004 uses the existing native-slot module and existing tests.

8a463f28d5 removes asm-frames: 3 files, 323 lines, 19641 bytes; raw `results/tree-triage-20261103/deadcode-remaining/groups/asm-frames.json`.

19767b802d removes call-readers: 6 files, 423 lines, 33815 bytes; raw `results/tree-triage-20261103/deadcode-remaining/groups/call-readers.json`.

d1fcbfb22c removes native-calls: 4 files, 458 lines, 31694 bytes; raw `results/tree-triage-20261103/deadcode-remaining/groups/native-calls.json`.

8b1bc59053 removes native-constants: 5 files, 202 lines, 11898 bytes; raw `results/tree-triage-20261103/deadcode-remaining/groups/native-constants.json`.

63facad6cd removes native-selection: 3 files, 195 lines, 12792 bytes; raw `results/tree-triage-20261103/deadcode-remaining/groups/native-selection.json`.

536aecfe8e removes native-storage: 5 files, 213 lines, 13569 bytes; raw `results/tree-triage-20261103/deadcode-remaining/groups/native-storage.json`.

9c46d76f4b removes percpu-layout: 5 files, 255 lines, 15134 bytes; raw `results/tree-triage-20261103/deadcode-remaining/groups/percpu-layout.json`.

5292f81d30 removes publication-shapes: 5 files, 303 lines, 17759 bytes; raw `results/tree-triage-20261103/deadcode-remaining/groups/publication-shapes.json`.

95e94f9340 removes scalar-observations: 6 files, 423 lines, 27621 bytes; raw `results/tree-triage-20261103/deadcode-remaining/groups/scalar-observations.json`.

9079f46a93 removes whole-source-inputs: 5 files, 261 lines, 16791 bytes; raw `results/tree-triage-20261103/deadcode-remaining/groups/whole-source-inputs.json`.

0d020ff89d removes writer-arguments: 6 files, 335 lines, 22513 bytes; raw `results/tree-triage-20261103/deadcode-remaining/groups/writer-arguments.json`.

The completed current-negative C++ class removes92 mains (5505 lines,350687 bytes)
in18 exact source-only commits. Two live changes invalidated the initial94-path
plan: compiler_imports gained an actual census caller and BTFarray gained a recent
REORG source commit. Both remain, along with all84 earlier positive/ambiguous
roots and the actual argument-requirements manual validator. The last nonnull
planning header then lost its only caller and all four inline APIs became self-only;
bde5018c27 removes its108 lines/5713 bytes after fresh source/recipe/process proof.

BACKLOG-004 landed b9cf42325b. The existing native-context alignment function now
asks the current kernel libbpf for attach types rather than copying section
spellings, including its bare and LSM-cgroup forms. Classic raw tracepoints and
replacement/native carriers retain their distinct ABI handling. Existing full-slot,
constant-offset, exclusive-entry and nonescaped conditions remain; no IR instruction
or ordinary executable call was added. The standard build-native-backend command
now builds/links the matching source libbpf archive. Existing C++ instruction-count,
negative and idempotence controls pass; all four existing context-slot KVM nodes
pass66.87s, and the official modified-backend47-target build/version completes.
The KVM test uses its existing tests.toolchain production source build; do not
misrepresent the separate official-backend build as another guest execution.

BACKLOG-001/002 landed86089e353b after old-clean source and VERIFY-intent checks
found no actual overlapping draft. Acquire/release/nullable join the existing
named/numeric flag parser in declarations.h, used by both contract consumers.
The duplicated struct-return precheck is removed; the special-result protocol
guard remains. The existing inference KVM case now repeats numeric registries
through both tools and checks requirement equality/idempotence. Host controls
and that single KVM node pass13.55s; all21 forwarding witnesses match between
named/numeric forms. The only prepared-expectation delta is the already existing
stock_acquire_opaque -> native_acquire_opaque acquire/nullable witness. Historical
VERIFIER inputs were preserved; exact private input/expectation deltas and commands
are retained in backlog001-002/config.json and its small raw cohort copy. These
are compiler-tool executions in a retained guest, not execution of a new opaque
reference body or proof of a new verifier endpoint. No new test node was added.

REVIEW-062 landed kernel66de86a57 before parent6c2c531763. The obsolete selector
define/initializers are gone everywhere in current runtime/tools producers;
function_flags retains its original width/offset and is reserved-must-be-zero.
Six existing component-version host controls pass14.19s. A fresh private current
source L6 Core uses retained review-051/l6-profile.config with AUTOBIND disabled
and the maintained PAHOLE1.31 wrapper as a make-command-line argument. The Core,
modules and current external fixture module build; its splitBTF contains25 VARs.
The existing L6 KVM node passes49.37s, including nonzero reserved-bit EINVAL and
normal task/operations rules. The unrelated function_entry_slots.h draft remained
untouched and was present in this shared source cohort. Therefore this is focused
mechanism evidence, not clean-commit whole-image measurement. Raw seed config,
commands, compiler outputs and KVM checks remain under review062/. The build
command is make kernel-image KERNEL_OUT=/var/tmp/tree-review062/kbuild with
PAHOLE_BINARY=/workspaces/repro-inputs/pahole/build/pahole and make-command-line
PAHOLE=/workspaces/repository/scripts/pahole-globals.sh; followed by make modules
and the existing test_kernel_rule_decisions prepared-input route.


The remaining production-source frontier is closed through seven source-only commits:

- 6e01bc0c2d: retired-export-catalogs, 3 files, 284 lines, 15115 bytes; raw `results/tree-triage-20261103/deadcode-production-frontier/groups/retired-export-catalogs.json`.
- fc0fbda76f: retired-module-clients, 3 files, 175 lines, 7972 bytes; raw `results/tree-triage-20261103/deadcode-production-frontier/groups/retired-module-clients.json`.
- 95117cf731: retired-native-refresh, 3 files, 425 lines, 27003 bytes; raw `results/tree-triage-20261103/deadcode-production-frontier/groups/retired-native-refresh.json`.
- d056b2d0eb: retired-unit-passes, 2 files, 130 lines, 5015 bytes; raw `results/tree-triage-20261103/deadcode-production-frontier/groups/retired-unit-passes.json`.
- fcec74d103: unused-idiom-inventories, 3 files, 243 lines, 13442 bytes; raw `results/tree-triage-20261103/deadcode-production-frontier/groups/unused-idiom-inventories.json`.
- ee273491e8: unused-native-censuses, 3 files, 314 lines, 14556 bytes; raw `results/tree-triage-20261103/deadcode-production-frontier/groups/unused-native-censuses.json`.
- 1310890088: unused-native-diagnostics, 4 files, 186 lines, 10222 bytes; raw `results/tree-triage-20261103/deadcode-production-frontier/groups/unused-native-diagnostics.json`.

These21 files total1757 lines/93325 bytes. Nine have exact TESTCUT deleted
source-build/catalog/Python/lit callers; two named LLVM parsing-only passes lost
the old whole_kernel/run.py build/pipeline in de120ad550. Ten other standalone
commands have current-negative source/config/manual/canonical/workstream/process closure;
no deleted caller is invented for them. The scans distinguish actual invocations
from dated experiment prose, command outputs listing archives, raw source grep
results and unrelated guest CSV labels. Full/bare/dash paths, actual named pass
selectors and untracked current source were included. The bounded known corpus
contains205 canonical text recipes and1104 selected workstream text records, not every
possible external archive. Current code-map has no exact removed-module rows.

f242c5bba0 then removes178 lines/10568 bytes from record_calls.h after its sole
CPP caller is actually absent. Root read the full header; only anonymous helpers
and inline bindRecordCalls exist, with no initializer/plugin/body endpoint.
The523-header closure finds no additional unrooted multi-file SCC. Actual
owned-heap/layout-callback bodies, fixed-writer APIs and atomic generated-family
inputs remain. The documented loaded-export API and two actual README CLI routes
remain; unregistered/old alone was never sufficient for removal. Current-turn
deletion totals are147 source/header files,10197 lines,608799 bytes, combining
the initial32-file2649-line cut,92 cold mains,21 production commands and2 orphan
headers. No live module was renamed/moved and no design file was edited.

Final test-budget collection is232 host nodes plus57 lit source files matching
both configured suffixes (55 .test and2 .ll), total289<=300. The first rough
commentary said287 by omitting .ll; it was corrected explicitly before this
record. Earlier230+57=287 remains a historical observation. Final pytest collection
passes12.65s with47 Python lit-driver ignores and289 guest nodes deselected.
No full suite was executed; TREE's own changes add zero registered tests.

The final dirty snapshot is an observation window beginning18:38:10UTC, not an
atomic clean-tree proof. It finds141 expanded foreign parent/kernel entries,
31 changed/new against the preceding close and21 prior paths no longer dirty.
Every extant file is younger than24h; five AD paths have no working file and
therefore no observable file mtime: loop_backedge_exit.h, scalar_input_layout.h,
scalar_result_arguments.h, scalar_result_layout.h and scalar_shift_domain.h.
Their latest committed state is TREE's b39248db9f deletion, but the index contains
unattributed staged resurrections. Their current index owner must resolve that
intent; TREE did not discard foreign staged contents. All other drafts remain
with their inferred owners; no older orphan edit was identified in this window.
Current per-path mtime/history and uncertainty are in final-tree/snapshot.json;
only changed/new decisions were appended to the existing per-path CSV.

All focused builds/guests finished before cleanup. After review records5b3332f23c
were pushed and active-path checks found no user, TREE removed only its finished
private062 kernel, modified-backend build and Bflags tools/cohort duplicate,
reclaiming1351823118 bytes. Exact final kernel.config/tool versions, KVM outputs,
source/input deltas and small proof records remain; the reused051 bpftool and
all foreign/canonical inputs remain. The shared tree is still dirty, so no final
clean-commit paper numbers are claimed. Next owners must publish their active
drafts, resolve the five staged entries, and complete the approved overlapping
REVIEW-064/BACKLOG-003 handoffs already committed in c2e91990d3.

A final handoff refresh finds both source_bindings.h and section-metadata KVM
source clean after LIVE bb86fb9528 at18:26. REVIEW-064 still has the local ordinal
decoder and no shared anonymousTransparentPath helper; BACKLOG-003 still skips
when SECTION_DEVICE_TABLE_SYMBOL is absent. Both paths remain within LIVE
ownership under the24-hour rule, so the initial dirty/LINK observation is now
historical: LIVE is asked through this commit to finish both approved fixes.
The clean source state is not mistaken for a landed candidate.

REVIEW-073 corrects TREE's earlier3478fdd1e6 deletion. Lack of a registered
caller did not make this check unnecessary: production native_entry_abi.h and
native_entry_addresses.h still use entryUntrustedAddressInput/entryAddressType,
and no surviving check covered that binding-compatibility behavior. The original
23-mode test_native_untrusted_address.cpp is restored from the deletion's parent
and native-untrusted-address.test registers one lit control via tests.toolchain.
The only harness adaptation passes its existing native prototype to the current
five-argument cell_argument_requirements API; all23 expected outcomes remain.
The first historical build fails on the old four-argument call, then the adapted
control passes. Both logs remain under results/tree-triage-20261103/review073.
This executes shared host/kernel-header compatibility helpers on the host; it
does not claim a verifier/KVM execution or change production behavior.

System Python lacks pytest in this invocation. The existing TEST virtualenv
completes collection without modification:232 host nodes plus58 lit files
(both configured suffixes), total290<=300. One registered unit is added under
the maintainer's explicit restoration approval. Only TREE's3,864,831-byte
private /var/tmp/tree-review073 output is removed after jobs finish and active
path checks pass; TEST's virtualenv and every other workstream's scratch stay intact.
Per the maintainer's new cadence, this commit lands only REVIEW-073 and ends
the turn. Other approved rows remain for subsequent turns.

BACKLOG-007 puts Linux's export-record section identity in the existing
sections/native_sections.h interface as isExportRecordSection. The assembler
streamer and both native-version ELF checks call it. All three predicates still
mean exact .export_symbol equality; null-section behavior, SHF_ALLOC, section
size/isText and initcall/static-call/tracepoint exceptions remain unchanged.
All three paths were clean before editing. The shared header's recent REORG
commit has no pending draft; the maintainer explicitly assigned this row to
TREE, and no LIVE-owned path is changed. Two required includes and the shared
predicate add six net production lines, with no new runtime path or test node.

Existing idioms/test_percpu_local_effects.cpp passes558 checks before and after
the change, including 32/64-bit export-record forms17–20, real data references
and push/pop section boundaries. The actual native-version tool builds through
its maintained component-link build-native-version command. The same existing
checker, with its actual dynamic-library dependencies, runs successfully through
tools.kvm_guest.guest on retained /workspaces/ptview-inputs/bzImage and reports
GS_LOCAL_CHECKS558. This is execution of the compiler/MC control in KVM, not
execution of an extracted Linux version, native-version runtime proof or a
whole-image workload result. No registered KVM case directly invokes the
extractor; the build and source-equivalence checks are reported separately.
Independent review of the exact frozen three-file diff passes with no blockers.

Available memory is checked via free -g immediately before the guest and must
meet the maintainer's12GiB requirement. Raw outputs, exact guest files/launch and
frozen patch remain under results/tree-triage-20261103/backlog007. After every
job completes and no active path users remain, only this row's private
/var/tmp/tree-backlog007 directory is deleted; cleanup.json records its size.
No other workstream's scratch is removed. This row adds zero registered tests; the
preceding REVIEW-073 collection remains290. Per maintainer cadence, this
commit lands only BACKLOG-007 and ends the turn.

REVIEW-067 reuses component_link::sourceRecords in object_roots::description,
append_layout and value_relayout. All three source paths were clean before
editing. The shared discovery owns complete-record/forward-declaration filtering;
each migration reader retains its existing struct-only schema policy, name,
ambiguity and applicable nonzero-size/extent/member checks. In particular,
description gains no size restriction. The existing layout_types reader already
uses this discovery/policy split; dropping the local struct policy could select
a same-name class/union and would widen migration semantics beyond this refactor.
value_relayout computes the shared record vector once outside its plan loop.
No new helper, module, runtime path, configuration or test node is introduced.
Independent review of the exact frozen three-file diff passes without blockers.

Before and after the change, the existing registered layout_metadata compiler
case passes its tail/moved layout, accepted/new versus refused/old logical-caller
contracts and generated native-value controls. The existing static_field_core
host case also passes (current24.98s), including actual BPF backend emission and
escaping/widened-layout negatives. The existing metadata driver is unchanged;
only its own TemporaryDirectory is retained with delete=False while invoking it,
so its two already-generated native value executables can run in the guest.

Real KVM on retained /workspaces/ptview-inputs/bzImage runs those two executables
and the current rebuilt core_fields producer plus llc on the host case's exact
old/new/escape/widen inputs. Both generated native values pass, core producer
and backend succeed, and escape/widen refusals retain their expected reasons.
The emitted guest report has the value/other relocations and backend output is
a real ELF object. These are focused compiler and generated-value controls,
not a live-kernel CO-RE relocation/module-publication test or whole-image result.
No old prepared core.o is substituted for the current producer. Exact commands,
input bitcode/C, guest files, logs and frozen patch remain under review067/.

free -g is read immediately before the guest, waiting for12GiB available when
necessary. After all jobs finish and active-path checks find no user, only this
row's /var/tmp/tree-review067 scratch is deleted; cleanup.json records the size.
Other workstreams' scratch, prepared inputs and TEST virtualenv remain untouched.
This row adds zero registered tests; the preceding collection remains290.
Per maintainer cadence, this commit lands only REVIEW-067 and ends the turn.


### REVIEW-065: one Boolean debug representation rule

The approved row still held at HEAD: source scalar storage and native argument
export each spelled Clang's same seven-operation i1-to-byte conversion and
eight-bit Boolean witness. Both production headers were clean; TREE changes
only these two assigned paths. The existing debug_scalar_arguments.h now owns
the type witness and expression-plus-witness predicate. Its existing argument
entry keeps the physical i1 requirement and typedef/const handling. Source
storage keeps its narrower unannotated-typedef walk, independent Boolean type
requirement for empty/identity expressions, linkage, allocation, fragment and
annotation checks. No runtime path or supported type policy changes.

The existing scalar_fragment_read_contract check passes before (87.95s) and
after (24.57s), including real _Bool storage without DWARF locations and wrong
logical type/expression controls. Its foreign draft is run unchanged and is not
staged. Both production exporter executables are rebuilt from captured sources;
real Clang Boolean inputs give two positive and four negative decisions identical
to baseline. Generated native entry controls pass 402 differential calls. A real
KVM guest using /workspaces/ptview-inputs/bzImage runs those current exporters
and native controls, plus the current source-storage encoder on positive, wrong
type and wrong expression inputs: exporter decisions match host and all three
BTF outputs match host byte for byte. These are focused compiler and native
execution controls, not whole-image, live kernel binding, verifier or workload
measurements. The first guest invocation failed to import tests from an external
script; PYTHONPATH corrected the invocation before any guest was started.

Independent exact-patch review passes. Production delta is +19/-16, net +3
lines; no test registration is added, retaining the last verified 290-node
baseline below 300 (no fresh global collection is claimed). Guest preflight saw
22 GB available. All own jobs ended and only this row's private scratch was
removed; cleanup.json retains its byte count. Raw logs, inputs, compiler tool
paths, invocation scripts and guest receipts are under
results/tree-triage-20261103/review065/.


### REVIEW-066: one LLVM storage-expression operation reader

The approved row still held. The owner moved to
native_set/scalar_storage_expression.h; current HEAD has four repeated LLVM
DIExpression readers, including two in EncodedStorageValues. All four assigned
headers were clean. The existing operation-owning header now supplies
storageValueOperations(const llvm::DIExpression *), directly including its IR
metadata dependency. Each consumer uses it with unchanged operation order, full
opcode width and first-argument-or-zero semantics. The separate raw DWARF byte
decoder, affine recognizer, type/annotation/allocation rules and binding
requirements remain unchanged. Production change is +12/-12, net zero lines;
no new module, runtime call, configuration or registered test.

The existing scalar_fragment_read_contract passes before (101.82s) and after
(82.83s), including scalar fragments, missing-location Boolean/native source
storage, encoded declarations and nonmatching value/type/identity/width/escape
controls. The existing scalar_storage_expression executable passes its 95
identity, affine and refusal controls before and after. The foreign draft in
test_native_memory_contracts.py is only read/run, never edited or staged. Both
production encoder and typed binder rebuild through tests.toolchain. Real KVM
on /workspaces/ptview-inputs/bzImage runs the current encoder on positive, wrong
Boolean type and wrong expression inputs (all three BTF outputs byte-identical
to host), the current binder on encoded, uncomposed, fragment and bad-offset
inputs (all four JSON decisions identical to host), and all 95 expression
controls. These are compiler controls, not whole-image, live binding, verifier
admission or workload measurements. Preflight saw 23 GB available.

Independent exact frozen-patch review passes. Fresh collection finds 232 host
pytest plus 58 lit cases, total 290; this row adds zero registered cases. All
own jobs are terminal; only /var/tmp/tree-review066 was removed, with bytes and
path-user check recorded in cleanup.json. Raw commands, inputs, tool locations,
compiler logs and guest receipts remain under
results/tree-triage-20261103/review066/.


### REVIEW-068: derive the native-sequence inverse register map

The row still held in the clean assigned patch: bpfRegister and nativeFromBPF
stated forward and inverse copies. HEAD's actual inverse has 15 entries, not
16: 13 derive from the forward table, with two extra aliases, R10 local frame
to x86 RBP and R13 outgoing argument stack to x86 RSP. R14 incoming frame
already derives from native RBP; R15 is out of range. The approved row's
R10/R13/R15 alias description was inaccurate, so the implementation preserves
HEAD's actual behavior. The existing nativeFromBPF now initializes its map
once from bpfRegister and explicit named-field alias data. Its existing bound
and diagnostic remain unchanged. No source function, runtime call, fixture or
registration changes. Actual backend source grows 10 lines in one existing
patch; its new-file hunk length updates from 1200 to 1210.

Both builds use the maintained build-native-backend auto route: pinned upstream
LLVM 18.1.3 BPF target with the installed LLVM18 SDK, default two build jobs,
private source/build cache. Baseline completes 47 steps and current 43. A remote
transport disconnect left the current build running; reconnect observes the
original process through completion, final link and newly published compiler,
without restart. Extracted actual old/current functions give identical results
for all 16 forward entries, 15 inverse entries and the R15 refusal. The existing
complete native_sequence_kvm.build fixture compiles before/after; native and
retargeted bitcode plus the entire 99,440-byte BPF/native ELF are byte-identical
across 46 entries. Independent exact frozen-patch review passes, including
hunk length, two aliases and the unchanged refusal.

The existing full native_sequence_kvm.run uses the retained matching
/workspaces/asmjit-inputs/build and
/workspaces/asm-inputs/transport/alignstack.bzImage. It passes 368 comparisons of
return values, memory, saved registers and IRQ state. Module/check/native-frame
negative/unload/launch status receipts are zero. It covers the existing named
stack/frame registers, mapped GPRs, aligned frames and vector/x87 cases. This
is the existing trusted native-sequence execution path: ordinary-tier refusals
remain, and no whole-image result, new static admission or arbitrary Linux
workload result is claimed. KVM waited inside the turn while shared available
memory was below 12 GB and starts after a 14 GB observation; another workstream's
large guest and scratch were left untouched.

Fresh final collection remains 232 host pytest plus 58 lit, total 290. This row
adds zero registered cases. All own jobs are terminal; only this row's private
scratch was removed, with bytes and users in cleanup.json. Raw source, mapping
controls, compiler/fixture logs, bitcode/objects, memory observations, commands
and guest receipts remain in results/tree-triage-20261103/review068/.


### REVIEW-075: hand the one measurement command to MEASURE

The approved row still held in two clean LINK records. Only its nominated
current-retry sentence and runtime_task_view.scalar_input_repair.scope are
reworded to MEASURE runs the one command. Publication/restoration remain pending
as recorded; existing host/KVM results and historical records are preserved.
No recipe, command, metric, denominator, runner or production code changes.

Focused content self-review confirms exactly one sentence replacement in the
analysis and one JSON string replacement. JSON parses and its complete value
structure matches baseline except that one scope string. Registered test delta
is zero. This is wording only: no measurement, compiler or guest execution is
claimed or required by the edit. No private scratch or build job was created.
Raw diff and structural validation: results/tree-triage-20261103/review075/.


### BACKLOG-009: share the optimized Source frontend replay

The approved row still held in two clean non-LIVE modules. The existing
compile_original_unit owner now constructs the optimized Source frontend
command for both preserve_source and configured component caller intake. It
retains actual saved target/configuration flags, source relocation, optional
original debug identity, output replacement, replacement-source quoted include
and the existing three capture flags. preserve_source retains its old plugin
filter/replacement policy; Components retains its runner/cwd/diagnostics. The
two native version/import frontends intentionally disable LLVM optimization
before storage GlobalOpt and use different recipe stripping: their semantic
operation is unchanged, without adding new modes to this extraction.

Six actual Clang frontend invocations replay the retained Kbuild recipes for
unmodified Linux lib/sort.c and lib/ctype.c with plain, identity-preserving and
replacement-file inputs. Every current argv and bitcode exactly matches the
baseline. Sixteen preserve_source argv controls additionally preserve optional
source relocation/replacement/context-plugin combinations. The current identity
outputs compile to native objects; unmodified Linux sort matches libc qsort on
3,096 integer/record/byte arrays and ctype passes 384 ASCII controls on host and
in real KVM (/workspaces/ptview-inputs/bzImage), with identical stdout and rc0.
KVM waits once below12GB, then starts at12GB available. This validates Source
replay and native compiled results, not full component discovery, translated
eBPF admission, runtime publication or six-number measurement.

Independent exact frozen review passes; production +23/-15, net8 lines in two
existing modules. Syntax and diff checks pass; collection is 232 host pytest
plus58 lit, total290, with zero registrations added. All own jobs are terminal;
only /var/tmp/tree-backlog009 is removed. Raw commands, pre/post bitcode,
controls, logs, guest receipts and cleanup bytes: results/tree-triage-20261103/backlog009/.

The same queue review defers BACKLOG-011 because its no-behavior-change premise
is false at HEAD. Module LIVE notification permits btf_try_get_module before
module/main.c switches full kallsyms to core-only kallsyms. The current shared
module lookup in function_native.h counts same-name init storage in ambiguity
before operations.c applies its range filter; no lock spans the two lookups.
Thus an early ambiguous lookup can become unique by the tail call when init
symbols disappear. The historical actual-C/libbpf control passes its three
stable-metadata decisions, but an actual-function host model of the possible
lookup transition returns0x2000 originally and0 with the proposed deletion.
The model is a diagnostic backed by source ordering, not a reproduced kernel
race or KVM result. No kernel source/pin changes were made. Its private
4,488,546-byte diagnostic scratch is removed; proof and raw controls remain in
results/tree-triage-20261103/backlog011/. No lock/gate repair is invented.

BACKLOG-005 is returned through this commit to the current batch_units.cpp
draft owner: the file acquired a recent foreign edit, and no hunk is taken.
REVIEW-074 remains with LIVE's rung/build files. REVIEW-076 is still absent
from candidates.csv at this observation; no missing candidate is guessed.

## REVIEW-076: retain the audit as a work inventory

The newly supplied approved row still holds: VERIFY's reachable audit publishes
sample-based whole-image share estimates. Remove those estimates, extrapolated
population counts and interval columns from its analysis and results CSV.
Keep the 250-row per-function audit, barrier families, open-chain qualifications,
all 16 cumulative work-list rows, four candidate scopes and the greedy ordering.
Actual focused experiment results and memory/cleanup observations remain intact.
Only MEASURE runs the one measurement command; TREE runs no measurement or KVM
for this content-only correction.

Content self-review, exact inventory/CSV projection comparisons, unchanged
sample/config/authority CSV checks and diff whitespace validation pass. No
production or test path changes, no new test registration and no private scratch.
Raw validation and the original report snapshot are under
results/tree-triage-20261103/review076/. VERIFY's historical config metadata is
left unchanged; this row edits its two nominated report files only. The new
rung restriction is observed: corrected rung3 A is stopped/pending and rung4 A
is still active, so no shared producer code is touched.

## REVIEW-090: remove the unreachable contained-subobject authority rule

The deleted type_authority_subobjects producer was the only code that built
a nonempty Subobjects map. A tracked-source search over tools, runtime and tests
finds the remaining CLI materialize(argv) caller plus two-argument authority
constructors only. Option F states authority for types the original function
writes; no live input or current verifier-scope design requires this unused
projection. Remove the Subobject type/map/field, third constructor argument,
materialize parameter and contained-span branch in the two existing headers.
Exact original permissions and the original function/type rule remain.

The existing 18-control TypeWriteAuthority checker passes before and after.
The real materializer CLI preserves all five expected valid output rows,
rejects cross-function/type/unknown requests, ignores unresolved type ID zero
and rejects malformed size9 input. Before/after summaries match exactly.
The same old/current checker and CLI binaries execute in actual KVM on the
retained ptview image: 22 output/diagnostic artifact comparisons match the host,
all expected return codes agree. This is userspace permission materialization,
not BPF admission, a task-field writer execution or a whole-image run.
KVM starts with20GiB available after a fresh free-g read; default guest resources.
The other retained header consumer, tests/type_authority/driver.cpp, builds with
its existing idioms/field_authority.c companion. An initial diagnostic omitted
that companion and failed on its missing binder symbol; the corrected complete
build passes. The driver itself is not executed or counted as a verifier pass.

Focused self-review and diff checks pass. Production net -13 lines across two
existing headers; no new entity, gate, ordinary call-path work or registered
test. Only the already-existing report/CSV is appended, leaving the host test
count unchanged. Private raw commands, logs and guest receipts are held in
/var/tmp/tree-review090 until this analysis and CSV extract are pushed, then
retired to avoid growing the near-full /workspaces volume. All own jobs are
terminal. No foreign scratch is removed.

Corrected rung3 A is still stopped/pending and rung4 A is active. Their shared
census/export/source_imports/whole_image/runtime-aot producer paths are left
unchanged under the maintainer's freeze. Next candidates remain the approved
missing-check rows083-086, followed by092/093 and duplicates when eligible.

## REVIEW-086: register the live assembly-effect and union-span checks

The approved row's two soundness checks remain missing, while
sourceAssemblyPreservesValues and unionRepresentationWrite still feed the
shared production memory/effect analysis. Restore the two historical C++
harnesses byte-for-byte from19767b802d^ and register both RUN directives in
one focused tests/compiler/source-representation-effects.test. The existing
maintained tests.toolchain builder compiles the actual production headers;
no second implementation or production behavior is introduced.

Direct host runs pass152 assembly value-effect controls and15 BTF union-span
controls. The actual registered lit case passes. The same binaries run in real
KVM on retained ptview bzImage with default guest resources, starting after a
fresh free-g observation of20GiB available. Both zero return codes, stdout and
stderr match the host; guest-serialized union BTF is byte-identical. The assembly
checks use LLVM MC effect analysis and preserve IR; they do not execute the
represented instruction streams or establish BPF admission. No whole-image,
measurement, protected producer-code or foreign draft edits are made.

Collection passes232 host pytest plus59 lit, total291; this adds one lit case
and restores128 harness lines plus2 RUN lines, with zero production-code growth.
The local count parser initially read pytest's deselected denominator529;
the retained successful collection says232/529 and the corrected extraction
uses232. No suite failure was suppressed or test excluded beyond the existing
compiler-case ownership list.

This step restores precisely the two checks proposed by REVIEW-086. It does
not declare the separately deleted instruction-reader and source-normal-return
harnesses dead or unnecessary; those remain absent and are returned for an
explicit follow-up assessment rather than silently certified as covered.
REVIEW-083 needs its historical input drivers;084/085 are larger restorations.
Rung3 corrected A remains pending and rung4 A remains active, so the protected
census/export/source_imports/whole_image/runtime-aot code stays deferred.

Content restoration checks, test registration, host/guest results and diff
self-review pass. Private raw logs and guest receipts stay only under
/var/tmp/tree-review086 and the exact lit execution directory until this
report/CSV extract is pushed, then are retired. No large raw output is copied
to the near-full /workspaces volume and no foreign scratch is removed.

## REVIEW-084: register joined-offset and object/scalar-writer checks

The approved row's three proposed core checks remain absent and their rules
are live. Restore test_joined_writer_offsets.cpp,
test_required_object_arguments.cpp and test_local_write_footprints.cpp
byte-for-byte from0d020ff89d^, then run all three through one focused
writer-object-contracts.test using the existing tests.toolchain builder.
No production code or second implementation is introduced. The separately
deleted local-suffix-set harness is not restored or certified unnecessary here;
the step implements the row's explicit join/required-object/scalar-writer fix.

Direct current-tree host controls pass42 joined-offset checks,14 required
object cases and32 scalar-write-footprint checks. The actual lit case passes.
Two transitive headers contain foreign empty-member draft edits:
source_pointer_storage.h and writable_byte_arguments.h (latest committed
owner ADMIT; uncommitted authors are not independently identified). Leave
both drafts untouched. A temporary Clang VFS overlay reads only those two
headers from HEAD without changing the shared tree; the same three host
controls also pass with byte-identical stdout/stderr. This is a focused
compiler diagnostic, not a persistent helper or another checkout.

The six resulting executables (current inputs and HEAD header counterparts)
run in actual KVM on retained ptview bzImage. All expected zero return codes,
stdout and stderr match the corresponding host runs. Start memory is24GiB
available after fresh free-g preflight; default guest resources are used.
These are LLVM compiler/control executions, not BPF admission, actual writer
instruction execution, new whole-image acceptance or six-number measurement.

Collection passes232 host pytest plus60 lit, total292. This adds one lit case,
restores196 historical harness lines plus3 RUN lines, and changes no production
file. A broad read-only whitespace diagnostic encountered another workstream's dirty
tools/aot/test_census.py EOF blank line; it is left untouched. The focused
owned-path diff check passes. Protected census/export/source_imports/
whole_image/runtime-aot producer code remains deferred while corrected rung3 A
is pending and rung4 A remains active.

Raw commands, current/HEAD receipts and KVM logs stay only in
/var/tmp/tree-review084 and the exact lit execution directory until this
analysis/CSV extract is pushed, then are retired. All own jobs are terminal;
private usage is below15GiB. No large output grows /workspaces and no foreign
scratch is removed. Next missing-check rows are083/085 before092/093 and duplicates.

## REVIEW-085: restore BTF-span and closed integer-contract checks

The four deleted harnesses still have live production consumers. Restore
test_scalar_write_region.cpp, test_scalar_store_authority_widths.cpp,
test_image_integer_bounds.cpp and test_image_integer_contracts.cpp exactly
from95e94f9340^. Restore the existing integer-contract input/assertion driver
fromd5724826bb^ and its original cases.json descriptor. One new lit case runs
all four through the existing builder/case adapter. No replacement production
implementation, new lowering rule or extra call-path action is introduced.

Host controls pass77 scalar BTF span cases,21 authority-width checks,
31 integer-bound cases and17 generated integer-contract scenarios. The latter
include all callers, source guards, unknown/escaped callers, invalid retained
width/overflow/malformed descriptions, source-width/type exclusions and
new-caller invalidation; repeated inference is idempotent and the instruction
stream remains unchanged. The actual registered lit case passes. Every old
descriptor value remains equal and no foreign transitive header draft enters
these checks.

The same standalone binaries and all17 contract pipelines execute in actual
KVM on retained ptview bzImage. Guest llvm-dis inspects generated tags and
llvm-diff checks all17 original instruction streams; all68 guest command
return codes are zero. Standalone stdout/stderr and serialized region/width
BTF match the host. Start memory is22GiB available after fresh free-g preflight;
default guest resources are used. This validates compiler metadata/effect
controls, not BPF admission, a new image, measured gain or real writer execution.

Collection passes232 host pytest plus61 lit, total293. One lit case is added;
the four C++ harnesses and Python driver restore337 historical lines, plus
4 RUN directives and28 lines for the historical descriptor. Production growth
is zero. Exact historical-byte checks, sole-descriptor structural comparison
and focused diff review pass. Rung4 A is now terminal pass but corrected rung3 A
remains pending, so the protected shared producer paths remain deferred.

Raw commands, source inputs and guest receipts remain only under
/var/tmp/tree-review085 and the exact owned lit execution directory until this
analysis/CSV extract is pushed, then are retired. All own jobs are terminal and
private use is below15GiB; no large output grows the near-full /workspaces volume.
No foreign scratch is removed. Next missing-check row is083, then092/093 and
eligible duplicates under the maintainer's order.

## REVIEW-083: restore original source-address and writer checks

The deleted four C++ controls still exercise live sourcePointerWordOperands,
writableSourceRecordArgument, markReadGraphContracts and scalar-object-writer
preparation. Restore all four byte-for-byte froma16c00daf9^. Restore the
field-writes pointer-word driver with direct input-byte equality, retaining
its actual production tool and removing the retired --before branch. Extend
the existing incoming-address-copy test driver to reuse the historical mutable,
incoming and user C fixtures through one maintained tools bundle. This retains
the old assertion groups without rebuilding unrelated plugins or restoring
the deleted BTF-test helper import. One lit case runs the pointer control and
the two registered helpers. The only cases.json edits are their two descriptors.

Host tests pass11 pointer representation controls,21 actual field-writes cases
with repeated output/input equality,33 mutable-writer function checks and
31 incoming-read cases. Extraction preserves the read graph after its body is
deleted; a retained read declaration cannot override a present writer body.
User-address preparation retains the original source domain and inferred writer
extent, excludes owned storage, and passes LLVM instruction comparison. New
drivers call the existing shared production headers and executable, not a
second implementation. These are compiler/evidence controls; no represented
writer body, actual BPF program or runtime replacement is executed.

Three transitive headers have foreign drafts: scalar_source_storage.h,
source_pointer_storage.h and writable_byte_arguments.h (latest committed owner
ADMIT; current uncommitted authors are not independently established).
A temporary Clang VFS snapshot supplies their HEAD versions without changing
the shared files; all five focused binaries and the complete controls also
pass with that snapshot, matching current-tree observations. The dirty
btf_type_pass.cpp (latest committed owner VPOINTER) is left to its draft owner;
this row adds no plugin edit or new whole-plugin qualification claim.

Those HEAD-header binaries run in actual KVM on retained ptview bzImage.
All48 guest commands return0. Pointer/nullability tables and their repeats
match host outputs, all21 source IR files remain unchanged, mutable/incoming
results match, and user-domain/owned-storage/llvm-diff checks pass.
KVM starts at25GiB available after a fresh free-g check with default resources.
The actual lit case passes again after removing the retired comparison branch.
Collection passes232 host pytest plus62 lit, total294. Four historical C++
controls and the two focused helper bodies total488 lines, plus3 RUN directives
and their manifest descriptors; production-code growth is zero.

Historical fixture equality, four exact restored C++ files, two isolated
descriptor insertions, scope/code-growth self-review and focused diff checks
pass. Rung4 A is terminal pass; corrected rung3 A is still pending, so protected
shared producers remain deferred. Next priorities are092/093, then duplicates
that are clear of the protected paths and foreign drafts.

Private commands, original fixtures, current/HEAD controls and guest receipts stay
only under /var/tmp/tree-review083 and the two exact owned lit execution
directories until this analysis/CSV extract is pushed, then are retired.
All own jobs are terminal and private usage is below15GiB. No large output is
copied to /workspaces and no foreign scratch or draft is removed.

## REVIEW-092: remove optimizer-ledger re-evaluation from measurement

The approved smallest fix still holds: publication_outcome re-evaluates the
runtime preparer's baseline_input_gaps policy even when holder-copy evidence
and the actual publication/restoration receipt are complete. Delete that call
and its now-unused import from tools/eval/measure.py. The required/observed
holder comparison, source-copy bindings, generic emitted gaps, program IDs,
publication, restoration, image and workload checks remain unchanged.
The require_copy_coverage parameter and its callers are left for REVIEW-093.

Update the existing receipt regression rather than adding a test: absent,
empty, incomplete LTO and unresolved optimizer-retention ledgers no longer
replace a complete transaction verdict with unknown. The compressed raw receipt
remains byte-identical across evaluation. The new assertion fails against the
old production module with missing_baseline_optimization_inputs, then all19
existing measurement unit cases pass after the two-line production deletion.

The same existing receipt test executes under actual KVM on retained ptview
bzImage with a Python standard-library/project-source payload. Old module
returns expected failure1; corrected module returns0 and completes the original
holder/restoration/output/image negative checks plus the four ledger variants.
KVM starts at23GiB available after fresh free-g preflight, with default guest
resources. This is real execution of receipt evaluation on controlled test
records, not a real kernel publication, image measurement or six-number update.

Raw optimizer evidence emission is untouched. LIVE's runtime/link/image.py
producer still inserts baseline-derived labels into witness.gaps; those emitted
gaps still propagate to unknown. This step removes only the measure-side
re-evaluation proposed by092 and does not claim the producer's retention policy
is gone. Return that remaining producer policy to LIVE through the commit;
no running source producer is edited. Corrected rung3 A is pending while rung4
A/B pass, so the maintainer's protected producer paths remain deferred.

Focused before/after, all19 host cases, actual KVM and code-scope self-review
pass. Production net -2 lines; no new test method or registration. Collection
is232 host pytest plus62 lit, total294. Only the two nominated clean files and
TREE records are changed. Next priority is093, then eligible duplicate rows;
new approvals096/097/098 are included in that queue.

Private raw receipts, Python payload, regressions and guest logs remain under
/var/tmp/tree-review092 until this analysis/CSV extract is pushed, then are
retired. All own jobs are terminal and private usage is below15GiB. No large
output grows /workspaces and no foreign scratch is removed.


## REVIEW-093 — one source-copy rule for both live receipt paths

The approved row still holds after059472d5e0: replacement_rows requests copy
coverage, while per-cycle runtime receipts call the default that can skip it.
This step removes that parameter and the conditional. All callers use the
same existing unique-carrier, binding and required/observed-holder comparison.
The six definitions in docs/measurement.md and production receipt producers
are unchanged. Both nominated files were clean; no protected rung path is
edited. Corrected rung3 A remains pending, so the freeze still applies.

The existing runtime receipt case now carries a complete source-copy witness
and exercises six damaged coverage forms, alongside its four original
publication negatives. The old production evaluator fails the missing-witness
assertion (1 != unknown); all19 host cases pass after the fix. Existing
retired-init controls now provide the same copy evidence, preserving their
observed value0 classification, loaded-ID and publication negatives.

Actual KVM executes the two existing receipt cases against the old and new
Python modules on /workspaces/ptview-inputs/bzImage. The old module returns1
with one expected failure; the new module returns0 with both cases passing.
This runs the evaluator on controlled receipt fixtures, not kernel-rule
publication or a new full-image measurement. Guest time 10.735585s; preflight25GiB
available;652 payload files. A first private runner attempt lacked PYTHONPATH
and stopped before KVM; correcting its invocation produced the passing run.

Production net -1 line (mostly unindent); existing tests net +17, no new test
method or registration, no helper added to the repository. A fresh collection
selected232 host cases plus62 lit, total294. Collection itself exits2 because
VABI's dirty runtime/tests/test_unused_arguments_kvm.py:264 has a literal
backslash-n syntax error. Its five HEAD test functions are guest-marked, excluded from
the host limit; do not claim collection passed or change that foreign draft.
Return that diagnostic through this commit to VABI. Focused checks are green.

Only measure.py, test_measure.py and TREE's existing records are committed.
Source bytes and the complete owned diff were checked before publication.
Private logs, Python payload and KVM receipts stay under
/var/tmp/tree-review093 until the analysis and CSV extract are pushed, then
are retired. Own jobs are terminal; no large /workspaces output or foreign
scratch removal. Next is the smallest eligible approved duplicate row;
frozen producers and other workstreams' dirty files remain deferred.

REVIEW-093 publication correction:97c47c55ef normalized one historical
REVIEW-065 results-row CRLF while updating the owned CSV. A forward-only
correction restores its exact original bytes; no values, source or tests
change. The complete pre-step CSV prefix now matches its parent byte for byte.


## REVIEW-096 — reuse the registered link-units builder

The approved duplication still holds: rung.rebuild compiles the shared reader
with its private compile_pass recipe while runtime/link/components.py uses the
registered component-link build-link-units command. Replace only that private
call with the existing command, preserving the binary-exists guard. Both
rung.py and its existing test were clean. No frozen census/export/whole-image
or runtime/aot path changes; corrected rung3 A still has no terminal receipt.

Extend the existing cohort/cache test, with no new method or registration:
require the registered command for the independent reader, preserve it across
successful resumes, and reconstruct it when only that cached reader is absent.
The old route fails the focused assertion; the new route passes the complete
existing test (10.85s), including stage retry, input retirement and real recursive
GNU make controls. Completed compile/prepare/A stages do not rerun for a missing
reader. Both actual extracted production guard blocks also skip their second
execution when their binaries exist.

Execute each exact production block with the actual compiler/build command.
Using the maintained type_user_functions.c/type_user_offset.c/type_user_host.c
private-layout inputs, both built readers agree on inventory, components,
relocated entry image and missing-publication-binding catalogs. The existing
two private holders, three relocated reserved entries and unbound entry
properties are checked. All8 host invocations and8 actual KVM invocations
return0 with matching parsed JSON. Guest time 14.844143s; memory preflight24GiB.
This qualifies the builder/reader route on maintained inputs, not a full rung
rebuild, kernel-rule transaction or new measurement number.

The shared reader inputs include LIVE's dirty native_entry_slots.h. Both
recipes consume the same current tree; observed dirty componentizer files
remain byte-identical across the builds and are never staged. This is current
shared-source qualification, not a claim that those drafts are landed.
REVIEW-079 (native_entry_slots.h) and097 (kernel_symbol_addresses.h) stay with
LIVE until their drafts land. REVIEW-098's proposed component_census change
and other frozen producer rows remain deferred while corrected3 A is pending.

Production net -1 line, existing test +12 lines; its9 test functions and all
registrations are unchanged. The prior observed host budget is294, with no
increase here. No full make test or full collection replay is run; the last
collection's foreign VABI guest-draft syntax error is not declared repaired.
Only the two clean nominated files and TREE's existing records are submitted.
Self-review confirms the command matches runtime/link/components.py, guard
behavior remains, and no new helper, config, policy or call-path work is added.

All own jobs are terminal. Private raw/builds/guest evidence remain under
/var/tmp/tree-review096 until these records and the CSV extract are pushed,
then are removed. No large output grows /workspaces; no foreign scratch is
removed. Next is the smallest eligible remaining approved row.


## BACKLOG-028 — keep deferred result values in checks.csv only

The approved row holds at640e2ce7bf. The clean generated-operations KVM test
repeats three printed value pairs already decided by the C controller's six
work/timer checks. Remove those three assertions and their now-empty branch
and comments (six lines). Keep the all-checks-passed and required-check-name
checks, unique observation check, controller line buffering and every C value
comparison unchanged. No production mechanism, test method or parameter changes.

The historical matching prepared kernel/inputs under
/workspaces/link-inputs/deferred-holders are absent, so no full controller or
callback-workload rerun is claimed. Existing raw remains in
results/autobind-l9.tar.gz. Extract only the six small gzip receipts from each
of deferred-holder-final-kvm/deferred/run and
module-rule-core-holder-kvm/deferred/run into private scratch.
Both true passing receipt sets contain all six passing value checks and omit
the three later-added diagnostic prints. The pre-change assertions reject
these records; after the removal the same existing assertion block accepts.

Execute the exact existing stage-status and dynamic-result assertion ASTs from
both source versions. Per cohort, preserve original receipts, add an explicitly
synthetic diagnostic-print control, corrupt each of the six passed fields,
remove a required check, and duplicate an existing observation. All40 host
before/after evaluations match expectations. In the new code each corrupted
value, missing required check and duplicated observation still refuses; printed
values are diagnostics with the unchanged CSV checks as their one authority.
The scratch harness initially needed a function wrapper for the existing
return statement and the archived controller.stderr input; its final checks
are complete. No harness/helper is added to the repository.

Actual KVM on /workspaces/ptview-inputs/bzImage executes the same Python AST
checks on those original retained receipts and explicit mutations. All40
evaluations match the host result, rc0, 7.616973s; preflight24GiB available.
This is execution of the changed receipt-check logic, not new publication,
new deferred callback execution, current-kernel acceptance or a measurement.

Self-review: one clean nominated test file, net -6 lines; its two test
functions, guest markers and parameter list are unchanged. No added host
case; prior observed host budget294 is not increased. No full make test or
full collection replay. Corrected rung3 A remains pending, so protected
producer rows stay deferred; LIVE's other dirty paths are left in place.
Only the nominated file and TREE's existing records are committed.

Private logs, extracted archive members and KVM receipts stay under
/var/tmp/tree-backlog028 until this analysis and CSV extract are pushed, then
are retired. The original archive is untouched, own jobs terminal and own
scratch below15GiB. No large /workspaces output or foreign scratch removal.
Next is the smallest eligible remaining approved row.


## BACKLOG-033 — stage both probe headers through the shared helper

The approved duplication holds at e3249e85ff. Both clean probe harnesses copy
kernel/include/uapi/linux/bpf.h by hand although tests.toolchain.kernel_headers
already stages selected real kernel headers. Replace each mkdir/copy pair
with that helper, drop unused shutil imports and use its uapi child as the
include root. The helper intentionally retains the requested path (uapi/linux/
bpf.h); using only its returned directory as -I would fall back to the host
linux/bpf.h. Keep the existing helper unchanged and select returned/uapi so
both harnesses continue including the repository's exact header.

Execute the before/after harness build paths for arena storage and both
may_goto probes. Intercept only their guest-launch calls during this host
build diagnostic, not compiler invocations. All6 actual cc builds succeed;
all3 old/new preprocessed pairs and resulting static-binary pairs are byte
identical. The new symlinks resolve to the exact repository UAPI header and
its bytes remain unchanged across the builds. This host interception is not
reported as passing guest execution or an official pytest workload run.

Actual KVM on /workspaces/ptview-inputs/bzImage then runs the original/new
may_goto loop and pointer-walk binaries: all4 return0 with their existing
MAY_GOTO_LOOP_PROBE_DONE / MAY_GOTO_BOUND_PROBE_PASS markers. The existing
walk retains its ordinary-loop rejection and complete-chain result checks.
Guest time 13.480417s; memory preflight24GiB. No prepared arena operation and no
clang19 frontend are available, so arena execution is not run or claimed;
its actual before/after compile, preprocessed source and binary match are
checked. No compiler/verifier mechanism, image or Linux workload changes.

Only the two nominated harnesses and TREE's existing records are submitted.
Net -4 test lines, no production change or new helper/config. Test names,
guest markers and parameter decorations are exactly preserved; no new host
case and prior observed budget294 is not increased. No full make test or
full collection replay. Source-scope self-review and focused diff-check pass.
Corrected rung3 A still has no terminal receipt in the observed functions.md;
protected producer rows remain deferred and other workstreams' drafts untouched.

Private compilers' outputs, diagnostics and KVM receipts stay under
/var/tmp/tree-backlog033 until this analysis and CSV extract are pushed, then
are retired. All own jobs terminal, private scratch below15GiB, no large
/workspaces output and no foreign scratch removal. Next is the smallest
eligible remaining approved row.


## BACKLOG-024 — remove the duplicate build-script guest check

The approved row holds at fd20c7b28b. tests/test_build_scripts.py is clean and
its guest case stages the same host shell scripts and fixture Makefile only
to repeat the existing configuration-reuse checks inside KVM. It exercises no
kernel-side behavior. Delete test_build_config_reuse_in_kvm and its unused
gzip/re imports; leave the existing host config-preservation and build-root
tests and their fixture unchanged. This applies the row's explicit proposal:
the host-script rule needs its host check, not a duplicate KVM check.

Focused before: pytest --noconftest -q -m 'not guest'
tests/test_build_scripts.py gives3 passed/1 deselected in1.31s. After deletion,
the complete file gives3 passed in1.23s. The retained function and decorator
ASTs are exactly identical. They exercise both scripts' fresh config, retained
config, explicit EXTRA_CONFIG, unchanged no-extra repeat, one base defconfig,
image output, workstream roots and environment overrides.

Net -47 test lines; no production, build-script or configuration change.
No new host test; the removed case is guest-marked, so the prior observed294
host-unit budget is unchanged. No full make test, collection replay, kernel
build or KVM job is run: the approved row specifically removes that redundant
guest obligation for host shell/Makefile behavior. No new kernel execution or
measurement is claimed. Focused self-review and owned diff-check pass.

Only the clean nominated file and TREE's existing records are committed.
Corrected rung3 A remains pending in the observed functions.md; protected
producer rows and foreign drafts remain untouched. Private host logs and
pytest fixture outputs remain under /var/tmp/tree-backlog024 until this
analysis and CSV extract are pushed, then are retired. Own jobs are terminal,
private scratch below15GiB; no large /workspaces output or foreign cleanup.
Next is the smallest eligible remaining approved row.


## REVIEW-094 — one source/native alignment agreement predicate

The approved duplication holds at f7d3b07c82. Both nominated implementation
headers were clean. Extract the existing alignment agreement into
ImageTypes::alignmentAgrees and call it from describesImpl and containerObject.
Preserve the same unknown (~0u), untagged (0), mismatch and alias behavior;
only one expression now owns that rule. All existing graph, contract and
layout predicates remain in place. REVIEW-095's independent annotation flag
is unchanged. No ordinary Linux call path or admission policy changes.

The initial HEAD scalar-fragment test fails before these edits because it
invokes test_encoded_storage graph-cache, which the current clean reader
returns2 for. The current dirty test removes exactly that obsolete assertion.
Recent test/reader history identifies VPOINTER (d21e827f75/3141033415), correcting
an initial Native-contract-based VABI ownership inference. Leave that draft
untouched and return the diagnostic through this commit. Do not claim the
HEAD test passed or include its pending deletion in TREE's commit.

Use an exact private snapshot of the existing working test, preserving the
owner's single deletion. Its complete test_scalar_fragment_read_contract
passes before/after:169 actual tool commands each, 17.981339s/47.442442s, with10
container vocabulary cases each. They include positive enclosing and inline
views, wrong record offset/alignment, unknown contracts, wrong/dynamic member
displacement, source protocol annotations and retained inferred signatures.
All old/new container verdicts agree. This qualifies the same current shared
source/test snapshot, not a claim that the owner's test change is landed.

Actual KVM executes both sets of10 container tool invocations on their real
BTF/LLVM inputs, then llvm-diff on every resulting module. All20 outputs match
host outcomes; all20 body comparisons pass. Guest 16.481213s; preflight26GiB.
This is actual cold compiler/contract-tool execution, not kernel program load,
publication, a full rung or measurement. No full make test or full-image run.

Focused diff-check and scope self-review pass. Production net +1 line: the
shared predicate replaces both local expressions with calls. No test source
or registration changes; no new host case and prior observed budget294 is
not increased. Only the two clean headers and TREE's existing records are
submitted. Corrected rung3 A remains pending in the observed functions.md,
so protected producer rows stay deferred; other workstreams' drafts are preserved.

Private failed/passing diagnostics, built tools and guest receipts remain
under /var/tmp/tree-review094 until this analysis and CSV extract are pushed,
then are removed. All own jobs terminal; private scratch below15GiB, no large
/workspaces output or foreign cleanup. Next is the smallest eligible
remaining approved row.


## REVIEW-095 — one layout-annotation rule across source views

The approved row holds at05caceaa38; both nominated headers are clean.
Remove layoutAlignment from sourceRecordArgumentType, mutableRecordSubobject,
sourceEnclosingWriterView and their callers/recursive walks. Apply the existing
layout-only annotation predicate uniformly, including readonlySourceRecordType.
Preserve the old strict form's DWARF-address-space exclusion unconditionally;
const read views still cannot establish writable source types. Record extent,
member/qualifier/offset, explicit protocol and source read/write graph checks
remain unchanged. No new permission, runtime path or per-function exception.

A private C/LLVM diagnostic uses actual clang-generated debug graphs for
plain, valid bpf:abi-align:8, malformed bpf:abi-align:3 and unknown-protocol
records. Before, the valid aligned type yields readonly0/writer1/enclosing0
and its exact nested member fails the default subobject walk. After, all
three nonconst views and that exact member agree; const read remains readonly
with writer0, and wrong/out-of-range member offsets still refuse. Malformed
and unknown tags refuse in every view. The unannotated case is unchanged.
These are type-description queries, not granted read/write permissions. The
private diagnostic is not added as a repository helper or new registered test.

The complete existing test_scalar_fragment_read_contract working snapshot
also passes before/after:169 actual tool commands and10 container-vocabulary
cases each, 50.952124s/25.872614s. As recorded in094, that exact VPOINTER-owned test
snapshot contains its pending obsolete graph-cache assertion deletion. The
live test bytes are unchanged and excluded from TREE's commit; these results
do not claim the unmodified HEAD test passes before its owner lands that fix.

Actual KVM on /workspaces/ptview-inputs/bzImage executes all20 old/new existing
container cases and8 source-view diagnostics. All28 outputs match the host,
and20 llvm-diff comparisons confirm unchanged function bodies. Guest 21.800299s;
preflight23GiB. This is actual cold metadata/compiler-tool execution, not a
kernel program-load/publication result, full rung or new measurement number.

Focused scope review/diff-check pass; no layoutAlignment reference remains
under tools/runtime/tests. Production net -3 lines, no test/registration change
and prior observed host budget294 is not increased. Only the two clean
nominated headers and TREE's existing records are submitted. Corrected rung3
A remains pending in the observed functions.md; protected producer rows and
other workstreams' dirty files remain deferred.

All own jobs terminal. Private diagnostics, snapshots, tool outputs and guest
receipts remain under /var/tmp/tree-review095 until this analysis and CSV
extract are pushed, then are retired. Scratch below15GiB, no large /workspaces
output and no foreign cleanup. Next is the smallest eligible approved row.


## REVIEW-089 — decode source scopes beside their writer

The approved row holds atcf1fa9f2a5; both nominated headers are clean.
Add sourceScopeFields beside sourceScopeRecord in debug_linkage.h, returning
named fields and the already-parsed decimal line. SourceBindings::sourceOrigin
uses that reader; its DISubprogram overload continues through the same MDNode
overload, so both entry paths share the format owner. Keep path normalization,
JSON keys and all existing null/malformed-record outcomes unchanged. No new
program rejection, loader/verifier/JIT rule or ordinary call-path work.

A private focused diagnostic calls these exact shared production APIs on27
records, before/after. Cases cover missing records, short/long operand lists,
each non-string field, invalid/negative/overflowing/space-prefixed line text,
zero and large valid lines, absolute/relative/empty filenames, plus two real
clang-generated C functions with inline debug scopes. Both overloads agree;
retainSourceScopes and emittedOrigins preserve their observed definition and
owner data. The first scratch diagnostic borrowed temporary case labels;
copying those labels corrected the harness before the baseline. No production
source was involved in that diagnostic fault.

Final host before/after each pass27 records, 11.126904s/8.499292s, with identical
parsed JSON including path normalization and missing-data behavior. Actual
KVM on /workspaces/ptview-inputs/bzImage runs both readers on the same LLVM
module:54 records match the host, rc0, 26.786179s; preflight21GiB available.
This is real cold metadata-reader execution, not eBPF program loading,
publication, full-image acceptance or a paper measurement.

Scope self-review/diff-check pass. Production net +10 lines: one named-field
reader at the seven-field format owner replaces the consumer's manual decoder.
No new module, test, config, limit or registration; prior observed host budget
294 is not increased by this row. Only the two clean nominated headers and
TREE's existing records are submitted. No full make test or whole-image run.

The current functions.md records corrected rung3 cancelled by maintainer,
with retained Native36/AOT50 A/B standing; rung4 A/B remains passed. Cancellation
is not claimed as a new corrected A pass. This step touches none of the
maintainer's originally protected producer paths; those rows remain for later
status/ownership checks. Other workstreams' dirty files are untouched.

Own jobs are terminal. Private sources, logs, captured tools and guest receipts
stay under /var/tmp/tree-review089 until this analysis and CSV extract are
pushed, then are retired. Own scratch below15GiB; no large /workspaces output
or foreign cleanup. Next is the smallest eligible remaining approved row.

### REVIEW-091 — one callable-inventory reader (2026-11-04)

The approved row still had five independent name-list readers. Extend the
existing name owner, `tools/componentizer/native_import_names.h`, with
`readNameList(std::istream&)`; export-abi, private-arguments, task-routes,
link-units and batch-units now call it. Each line is one complete symbol:
trim transport whitespace at its edges, preserve internal whitespace, ignore
blank lines and retain the existing set semantics. No new module, verifier
integration, program refusal or test registration is introduced.

Trimming must not turn a previously accepted whitespace-only line into a new
empty-list rejection. The three line-based consumers therefore drop their
empty-set refusal; their existing stream-error handling remains. This is a
relaxation under the maintainer's no-new-check direction. The disconnected
`task_routes.cpp` source uses the same reader, but is not certified buildable:
its pre-existing include of `effects/source_effects_core.h` fails after NORULE
moved that checker into `verifier/` in e86f963212. No build, test or current
command under tools/, runtime/ or tests/ names task-routes. Do not restore its
checker or connect verifier/ to repair that retired source.

Code and the experiment-only driver/fixtures were committed before execution
(a9d4d365f5, 3a1688b7d2 and d6a893598d); the retry uses the committed
`review091.py`, `review091.cpp` and `review091.ll` beside this analysis.
Generated outputs stayed under the workstream's `/var/tmp/tree-review091` data root.
The shared builder `tests.toolchain.build` built the actual callers; no private
compiler recipe or inline experiment job was used.

| Focused result | Observation |
|---|---|
| Current caller builds | export-abi, private-arguments, link-units and batch-units pass |
| Host executions | 15 pass: shared reader plus both actual compiler CLIs over five inventories |
| Actual KVM executions | The same 15 calls pass on `/workspaces/ptview-inputs/bzImage`; 23 GiB available before launch |
| Real inventory input | `/workspaces/LIVEAOT-inputs/coherent-abi/native/native-callable-symbols.txt`, 20,762 unique names |
| Other inventory inputs | Duplicates; CRLF and edge whitespace; whitespace-only lines; names with internal spaces |
| Total successful-driver elapsed time | 48.116692 seconds |

The first build's missing retired header is retained as a real diagnostic,
not a passing caller. The next experiment-driver attempt supplied a list to
the maintained guest launch string API and stopped before QEMU; d6a893598d
corrects that setup and is committed before the successful retry. Neither
failed attempt is claimed as KVM execution. One concurrent HEAD move also
refused a commit before the path-limited retry; no foreign index entry was
resolved or overwritten.

The LLVM fixture deliberately has no eligible ABI rewrite: the actual CLI
runs establish successful empty-inventory handling and valid bitcode, not a
new ABI transformation result. The KVM run executes metadata/compiler tools;
it is not a BPF load, kernel publication, whole-image A/B result or measurement.
No registered pytest/lit case was added. Other workstreams' drafts, protected AOT
producer paths, design files and NORULE deletions remain untouched. Raw outputs
may retire after this extract is published; the committed driver reproduces
the focused check through the existing builders and guest module.

### BACKLOG-018 — compiler-owned section families (2026-11-04)

The approved duplicate still existed at HEAD: `NativeTextFamilies` in
`tools/componentizer/sections/native_sections.h` and Python's independent
`TEXT_FAMILIES` literal in `tools/aot/place_sections.py`. Read that existing C++
declaration from the Python module instead of copying its twelve values. The
C++ `nativeBodySection` producer is unchanged; the Python family matcher and
body-section formula are unchanged. The declaration order, including the more
specific `.init.text.nofill` prefix, is retained. No validation, refusal,
verifier connection or ordinary Linux call-path operation is added.

The production Python file, compiler header and existing focused test file
were clean before editing. Only the Python module and experiment-specific KVM
recipe change. Commit992d8f9351 contains the code and the recipe before the
post-change host job and guest job run. Execution uses the existing committed
pytest module and `python -m tools.kvm_guest`; no private script or inline
experiment driver is created under scratch or any input directory.

| Focused result | Observation |
|---|---|
| Existing host suite before | 19 pass in33.83s |
| Same host suite after | 19 pass in65.32s |
| Native placement executions in actual KVM | All16 static linked products pass: eight before and eight after, covering four source families with/without derived export metadata |
| Guest setup | `/workspaces/ptview-inputs/bzImage`; maintained launcher defaults;20GiB available before launch |
| New registered host tests | None |

Both host runs use `tools/aot/test_sections.py --basetemp=` with separate
`/var/tmp/tree-backlog018/{before,after}` roots. Its existing assertions cover
source definition lifetime, helper chains, address escape, shared permanent
helpers, custom sections, large ELF section tables, relocations and unchanged
instruction bytes. The actual KVM command uses committed
`backlog018-kvm.json`, `--work /var/tmp/tree-backlog018/kvm-work` and
`--out /var/tmp/tree-backlog018/kvm`; its16 original test-linked static
executables all return0 and the retained launch receipt is0. Host wall times
include shared-host work and establish no performance comparison.

This qualifies section-table deduplication and native placement execution.
It is not a BPF load, JIT export, whole-image A/B result or measurement. No
protected producer, design file, foreign draft or NORULE-deleted check was
changed. Raw data may retire after this extract is pushed; the existing tests
and committed guest recipe reproduce this focused execution.

### BACKLOG-020 — one debug declaration writer (2026-11-04)

The approved duplication still existed at HEAD. Ordinary trusted-entry
construction and the component packager independently scanned annotations,
appended `component.entry/` and rebuilt a complete DISubprogram. Move that
work into `declareDebugTags` beside `rebaseDebugSubprogram` in the existing
`debug_linkage.h` owner. Both producers call it, batching a function's
annotation values so its scope is rebuilt once. Existing scope fields,
retained variables, debug locations, loop scopes and source owners continue
through the existing rebasing mechanism. Production code is11 lines smaller.

The writer preserves annotation order and ignores declarations already
present, including target declarations carried into a repeated packaging
operation. This is metadata deduplication, not a program eligibility test.
No program refusal, verifier connection, ordinary Linux call-path operation,
new module or registered test is added. Existing caller error paths remain;
no NORULE-deleted check is restored. The three source files and the focused
host-test file were clean before editing; foreign drafts and protected AOT
producer paths are untouched.

Code and experiment binding data are committed in5fcd5debd7 before the
post-change host job. The KVM recipe7ccbd87089 is committed before execution.
Both runs use the maintained toolchain builder; the guest uses the existing
`python -m tools.kvm_guest` entrypoint. Scratch contains generated data and
compiled products, with no private experiment script. The guest stages the
actual captured before/after `native_component.cpp` and `batch_driver.cpp`
binaries, their observed shared libraries, and upstream LLVM18 tools.

| Focused result | Observation |
|---|---|
| Existing host component/inline-scope test before | 1 pass in72.95s |
| Same existing host test after | 1 pass in64.85s |
| Actual KVM producer executions | All8 pass: fresh/repeated trusted entries and fresh/repeated packages, before and after |
| Upstream LLVM body comparisons in that guest | All4 before/after product-pair comparisons pass |
| Guest setup | `/workspaces/ptview-inputs/bzImage`; maintained launcher defaults;25GiB available before launch; launch.rc0 |
| New registered host tests | None |

The host case is
`tools/eval/whole_image/test_component_census.py::test_component_object_keeps_entries_and_private_members`,
run with `--noconftest` and distinct
`/var/tmp/tree-backlog020/{before,after}` basetemps. It checks real packaged
entry/private products, closure, retained source files and cross-unit inline
locations. Host times include shared-host work and imply no performance gain.

The guest uses one identical baseline `inlined.bc` input for both tool
versions, produced by that existing test from two actual Clang-compiled source
units. `backlog020-component.json` supplies one root, its private helper, two
target values and a repeated binding pair. `backlog020-kvm.json` runs each
real producer twice, compares all four old/new output pairs with
`llvm-diff-18`, and retains actual `llvm-dis-18` output. Existing direct-entry
idempotence is preserved: both repeated direct products have root annotations
`!17 = !{!18}`, where18 is `component.entry/root`.

The raw repeated-package result makes the duplicate concrete. Before the
change, root annotations are `!17 = !{!18, !19, !20, !19, !20}`; after the
change they are `!17 = !{!18, !19, !20}`. Values18/19/20 are the same entry and
two target strings. Thus repeated writes keep each declaration once while
all four LLVM body comparisons pass. The observed root scope/file/type/line,
flags, unit and retained-node fields also remain the same in those products.

This qualifies shared metadata writing and producer execution in a real guest.
It is not a BPF load, JIT execution, kernel publication, whole-image A/B result
or measurement. Raw data may retire after this extract is pushed; the existing
host test, committed binding data and committed KVM recipe reproduce the
focused check after rebuilding the before/after data artifacts.

### REVIEW-097 — shared Native entry ID data (2026-11-04)

The numeric fields of the four-operand `ebpfos.native.entry` record were still
hand-decoded in the approved row's address and forwarded-argument consumers.
Put `nativeEntryIds(const MDNode&)` beside the existing name reader in
`native_import_names.h`. Its two results are the function ID at operand2 and
the prototype ID at operand3. Reuse it in all found numeric readers: address
imports, forwarded arguments, call witnesses, CPU-storage calls, global-object
uses, object arguments and pointer-argument layout.

The accessor is branch-free. Existing caller record-selection and error paths
remain, including their existing four-field preconditions. It does not impose
source/native-name, bit-width, nonzero-value or paired-field validity rules.
LLVM's nullable casts keep the fields independent: an absent or noninteger
native ID does not hide a usable prototype, and vice versa. Name-only readers
remain name-only. No program refusal, verifier connection or ordinary Linux
call-path operation is added or restored.

All nine changed source/test files were clean before editing. The selected
existing pytest function's AST matched HEAD. Its containing `test_census.py`
has unrelated LINK drafts, inferred from its current history; those remain
untouched and are handed back through f388fc78a8's message. No foreign hunk or
protected producer is committed. Seven literal pointer-identity cases extend
the existing C++ fixture, with no pytest/lit registration added.

| Focused result | Observation |
|---|---|
| Existing boot-body/native-call host case before | 1 pass in35.90s |
| Same host case after | 1 pass in41.82s, including the seven raw-field cases |
| Actual KVM C++ metadata fixture executions | Both before/after tools exit0; launch.rc0 |
| Existing guest matrix | All24 original output rows are byte-identical |
| Additional guest data cases | All7 pass: both fields; missing/wrong native; missing/wrong prototype; zero/128-bit values in either order |
| Guest setup | `/workspaces/ptview-inputs/bzImage`; maintained launcher defaults;24GiB available before launch |

Run the existing
`tools/aot/test_census.py::test_boot_body_and_native_call_survive_packaging`
with `--noconftest`, `EBPFOS_TEST_TOOLS=/var/tmp/tree-review097/tools` and
separate `/var/tmp/tree-review097/{before,after}` basetemps. This executes the
real binding/address fixture, compiler consumer and packaging path. Host times
include shared-host compilation and imply no performance comparison.

Source and the extended fixture are committed in f388fc78a8 before the second
host job; the existing builder captures the actual before/after C++ tools.
Committed recipe1b10fa34d8 runs them through the existing KVM module, writes
both CSVs, removes only the seven labelled field rows from the comparison and
uses the existing BusyBox cmp to compare all original rows. After data has31
rows, before24; every new row ends in1. Both numeric fields are preserved even
with empty name fields and zero or128-bit constants, so the getter adds no
hidden name/range policy. No inline experiment program or scratch script is
used; generated data remains in the workstream's private root.

This qualifies metadata field reading and the existing Native binding/address
matrix in a real guest. It is not a BPF load, JIT execution, whole-image A/B
result or measurement. Raw data may retire after this extract is pushed; the
existing fixture and committed recipe reproduce the focused check after its
before/after tool artifacts are rebuilt.

## BACKLOG-012: one Native/Source owner identity encoding

The approved row still holds: catalog emission, component ownership decoding,
caller intake selectors and emitted-copy joins independently spell the same
Source identity. Source71bf05cc65 centralizes the C++ JSON encoder/decoder in
the existing link_units module, and the Python key in runtime/link/components.
The selector remains `[native_symbol, unit, file, line, source_function]`;
the emitted origin's existing `name` spelling is adapted through the same key.
The join's tuple order changes bijectively on both sides. Complete records,
missing-field join behavior and the existing `all(key)` policy are preserved;
caller intake now shares nullable field extraction rather than adding a new
missing-key refusal. No verifier code is connected, and no production guard,
validation, assertion or failure condition is added.

The experiment driver7245761de8 was committed before running. It uses the
existing syscall/CU fixture, real Clang/LLVM products, maintained tool builder,
existing component assertions and the actual source_copies consumer. It keeps
the original native image, source IR and compilation-unit identity paths fixed
across both source versions. C++ metadata and Python joins are compared as full
objects, and a literal independent selector expectation protects wire order.
The changed files were clean before editing and contain only TREE changes.
LIVE's native_entry_slots.h draft is read by the existing builder but is neither
edited nor staged; this is qualification of the actual shared inputs, not a
claim that the whole tree or its image is clean. Source commit messages hand
that ownership back to LIVE.

| Focused result | Observation |
|---|---|
| Real host reader, default and task view, before/after | Existing syscall component assertions pass; complete catalog and copy-join objects identical |
| Python identity data | Literal five-field selector, alternate name key, distinct CU and nullable missing fields pass |
| Existing boot-body/Native-call packaging test | 1 pass in39.11s; selected function AST matches HEAD despite unrelated LINK drafts in test_census.py |
| Actual KVM reader execution | Six real reader calls exit0; three before/after JSON pairs byte-identical; launch.rc0 |
| Guest setup | Retained /workspaces/ptview-inputs/bzImage; maintained launcher defaults;21GiB available before launch |

The first after-build failed because the extracted LLVM JSON return used copy
initialization with an explicit constructor. Forward correction23adec477e uses
`json::Object{...}`; the corrected build, host checks and actual guest all pass.
This failure happened before any guest launch; no failed build is represented
as a guest result. No new registered host tests are added, no full test/image
job is started, and no measurement or BPF/JIT replacement result is claimed.

Reproduce using the committed backlog012.py twice with `--mode before` on the
parent source and `--mode after` on the corrected source, the same private
`--output` and `EBPFOS_TEST_TOOLS` root. The driver stores the actual old/new
binaries, derives guest shared libraries from their ldd output, executes both
inside KVM and compares their three catalog products. The existing pytest case
runs with --noconftest and its own basetemp. Raw files are private data under
/var/tmp/tree-backlog012 and may retire after this extract is pushed.

## BACKLOG-023: shared kernel-entry configuration reuse

The approved duplicate still exists in both image build scripts: output-root
selection/normalization, fresh base configuration, base fragments versus only
explicit EXTRA_CONFIG on reuse, and olddefconfig. Source5e9d65be35 moves that
one policy to a sourced helper in the existing tools/aot module. The row's
suggested scripts/kernel-config.sh location is adapted to the maintainer's
current reusable-code-under-tools/runtime instruction. Both entry scripts call
it with their original base and fragments. The helper returns the existing OUT
and fresh state; BusyBox's original fresh-config warning remains in its caller.
The LLVM environment, CLI, default paths, fragment order/word splitting and
final build targets are unchanged. The code map names the helper. All changed
paths were clean initially and include only TREE work. No verifier/runtime/
compiler check, resource policy, new CLI or test registration is added.

The experiment driver and its Kbuild Makefile fixture were committed in
a301fdf1a7 before running; executable project sources are committed repository
code. The maintained launcher stages those sources and standard host utilities;
generated outputs are configuration and execution data. The existing three
host tests exercise both real entry scripts and their Makefile entry points.
The KVM driver stages the actual shell scripts, actual upstream merge_config,
actual GNU utilities and the committed fixture. Each version executes ten real
script calls across the two bases, preservation of a caller-added option,
explicit fragment merge, no-extra reuse, relative output normalization and
workstream-derived default roots. Eight configuration/call-record products compare
byte-for-byte across the old and shared implementations.

| Focused result | Observation |
|---|---|
| Existing host build-entry suite before | 3 pass in2.08s |
| Same host suite after | 3 pass in3.98s; no registration changes |
| Actual KVM baseline | Ten script calls pass; launch.rc0;22GiB available |
| Actual KVM shared helper | Ten script calls pass; launch.rc0;21GiB available |
| Cross-version products | Both final configs/call sequences and both relative/default-root configs match exactly: eight pairs |
| Syntax inspection | sh -n passes for both callers and the sourced helper |

The first baseline guest exited127 because the experiment input set omitted
GNU mv; actual serial says merge_config.sh:267: mv: not found. This happened
before production changes. Committed correctione230aa1f3a stages that existing
upstream dependency and separates before/after staging directories. The old
failure is retained separately and is not a passing baseline. Both corrected
runs pass; no Linux kernel is built by the fixture. This qualifies build-entry
configuration selection/reuse in a real KVM guest, not whole-image compilation,
boot, BPF/JIT replacement or a measurement number.

Run existing tests/test_build_scripts.py with --noconftest and a private
basetemp. Reproduce guest validation with committed backlog023.py --mode before
on the parent source, then --mode after on5e9d65be35, the same private --output
and retained /workspaces/ptview-inputs/bzImage. The helper is sourced directly
from the supplied repository source. No ad hoc script is authored in private
paths; the maintained guest launcher transports the committed inputs as usual.
Raw data under /var/tmp/tree-backlog023 may retire after this extract is pushed.

REVIEW-088 is left with the REPRO/IMAGE owner: run.py has a recent dirty draft,
and its build_all caller must pass its already-selected libbpf archive for the
row to hold across captured kernel cohorts. Changing only the backend fallback
would still select a potentially different archive. The source commit carries
this handoff; no part of that foreign draft is changed or committed. The active
rung6 preparation's protected census/export/runtime code is also untouched.

## BACKLOG-032: execute the existing section recipe checks

The approved row still holds: the section recipe supplies SECTION_EXPORT_DRIVER
and SECTION_SOURCE_COMPILER, but two existing positive KVM checks require the
separate SECTION_SYMBOL_EXPORT_DRIVER, WK_NATIVE_CODEGEN and census-compiler
names. The unchanged recipe skips both. Source dea30809e6 gives those cases the
existing shared builder fallback and supplies the two missing recipe variables
using its retained exporter and backend. Correction7dbffe8af7 also respects the
already-selected SECTION_SOURCE_COMPILER alias between an explicit
SECTION_CENSUS_COMPILER override and the ordinary build fallback. No additional
path/configuration copy for that compiler is needed. Both original test bodies
and positive semantic assertions stay; no new test is registered. No production
compiler, verifier or runtime check is added or restored.

The test file and section config were clean before editing; only these approved
changes are committed. Driver43d153b193 was committed before running, with the
retained-input comparison extension7dfc9623fa committed before that comparison.
It loads the actual recipe, clears ambient census/export/backend variables,
overrides only the private build-cache root and invokes exactly the existing
cases. The focused pytest options avoid unrelated shared autouse builds and
TEST's uncommitted receipt-writer plugin; those owner drafts are untouched.
The existing host packaging case also matches its HEAD AST despite unrelated
LINK drafts elsewhere in test_census.py.

| Focused result | Observation |
|---|---|
| Original recipe | Both existing cases skipped in0.25s |
| Initial current-census/retained-recipe run | 1 pass;1 fail in145.09s; constant initializer reaches actual JIT/link/execution; no-DI exporter exits1 with BPF load -22 and native extern/BTF lookup diagnostics |
| Controlled retained census comparison | Same no-DI case and image/backend pass in28.99s with the recipe's recorded census tool |
| Final recipe with existing compiler alias | Both existing KVM cases pass in131.71s; no SECTION_CENSUS_COMPILER override |
| Existing host boot-body/Native-call packaging case | 1 pass in29.52s with the current shared builder |
| Final guest results | Both actual exporter rc0; Native and JIT executables rc0 with identical output in each case |
| Resource preflight | Initial run20GiB; retained comparison21GiB; final cases22/21GiB available; private data below15GB |

The first actual run establishes that the newly built census and historical
backend/image are not interchangeable for this no-DI fixture. The kernel/libbpf
log includes an invalid dummy_ksym VAR type and failed kernel-function BTF
lookup. Switching only to the recorded census tool makes the same case pass.
This is a compatibility observation for that retained setup, not attribution
of a general current-compiler/kernel regression. The fix reuses the existing
recipe-selected compiler rather than changing the test, accepting a failure,
adding a refusal, or restoring a deleted checker. Unconfigured callers still
use the shared builder. The current-builder constant test and host packaging
case pass; a complete current-image no-DI qualification is not inferred.

Final actual KVM execution consists of four guests: export and native/JIT
execution for each existing case. The no-DI case retains real BTF and the
original init-section body calling native __sw_hweight64;1024 existing input
iterations agree with native popcount. The constant case imports the original
initializer and its100 existing signed inputs agree with native. Both exercise
the real retained section image, exporter and backend recorded in config;
no whole-image Source/build/boot, universal equivalence or measurement is claimed.

Run committed backlog032.py --mode after with a private --output. It applies
the section recipe's existing environment, leaves the dedicated census override
unset and records actual pytest outcomes. The explicit --census-compiler and
--test options reproduce the retained comparison. The before summary records
the pre-edit recipe, not a passing execution. Raw data is under
/var/tmp/tree-backlog032 and may retire after this extract is pushed; all
retained SECTION inputs stay in place. The final code and recipe pass focused
checks; no host-test count increase or full test invocation occurs.

## REVIEW-098: remove the unused per-component resume layer

The approved row still holds: no repository production caller enables
compile_components(resume=True); only two tests use that lower cache. The
existing compile_catalog owns completed-window reuse and interrupted-window
archival/rebuild. Simply forwarding the flag would not reuse the interrupted
component receipts, because the window owner first moves their entire directory.
This row therefore takes the approved deletion alternative. Sourcee8142f039f
removes the unused parameter, completion-result JSON writes and object-presence
cache gate. The original per-component compile timing remains. Production
component compilation is fresh as before, and the window resume implementation
is unchanged. No new compiler/runtime/verifier check is added or restored.

The existing host case keeps its completed-window reuse check and replaces the
lower-cache-only block with an interrupted-window recovery: remove the window
completion receipts, resume through the production owner, and require both its
archived old object and fresh usable entry object. The obsolete result.json
assertion is removed. The existing positive KVM case compiles its closure once,
then performs its original actual export/link/execution; only the lower-cache
mock/resume block is removed. No test registration is added or deleted.

All three changed implementation/test paths were clean before editing and have
only TREE changes. Current rung6 census work remains running; its protected
production census/export/whole-image modules are untouched. The changed
whole-image file is the focused test, not a production worker module. LIVE's
native_entry_slots.h draft can enter the maintained C++ tool builder; that
foreign path is not edited or staged and the source commit carries its owner
handoff. These are focused checks of actual shared inputs, not a clean-tree
whole-image claim.

| Focused result | Observation |
|---|---|
| Existing host component case before | 1 pass in183.05s including cold tool builds |
| Same host case after | 1 pass in6.96s; completed-window reuse and interrupted-window archive/rebuild pass |
| Existing real KVM component case before | 1 pass in114.44s |
| Same real KVM case after | 1 pass in45.81s |
| Actual before/after guest receipts | Both kernel JIT exports rc0; both Native/JIT executable pairs rc0 and equal stdout |
| Resource preflight |21GiB available before baseline guest job;17GiB before changed guest job |

Both KVM checks compose actual opaque source units, retain the compiled helper,
export through the real kernel JIT, link its emitted code and execute the
original94 signed-input comparison against native. Each test uses two guests:
export and Native/JIT execution. It qualifies that finite compiled closure,
not live replacement, universal equivalence, a complete image or measurement.
Timings include tool compilation/cache state and are not a speed comparison.

Committed runner698e83ec98 extends the existing backlog032.py selector instead
of copying a harness. Sourcee8142f039f lets it honor an explicitly supplied
private EBPFOS_TEST_TOOLS root before recipe application, so the after job can
reuse immutable before tools while compiling its own fresh test products. The
runner and updated code were committed before their jobs. The section recipe's
retained image/exporter/backend are unchanged. Focused pytest disables the
unrelated global autouse build and receipt-writer plugin; no shared TEST output
is rewritten. No full make test, Source job or measurement is run.

Reproduce with the existing host component test under --noconftest, then the
committed section runner --mode after --test component and a private --output.
Before/after roots under /var/tmp/tree-review098 retain separate actual outcomes
and raw guest receipts. Their data may retire after this extract is pushed;
retained SECTION inputs and other workstreams' scratch stay untouched.

## BACKLOG-038: native function-provider assembly separation

The approved omission is still present: globals-only constant extraction clears
module assembly, while a function-provider link carries the native module's
assembly into its BPF caller. Source46a6726951 extends the separation to every
non-BPF function provider, using LLVM's existing target-triple classification.
It clears only module assembly; function bodies and ordinary calls remain.
BPF function providers retain their target assembly. The existing data-only
constant extraction policy, including its assembly stripping, is unchanged;
this avoids expanding data import into target-specific machine bodies. No
opcode list, program refusal, validator, budget or runtime check is added.

The new regression a1cf95d342 is KVM-only and listed in docs/testing.md. It
reuses the existing source importer, section exporter, linker and Native/JIT
comparison helpers. Clang produces both native and BPF provider IR. The native
provider contains module-level ret, outside the C function body; the BPF
provider has a valid target-assembly data section. Both pass through the same
function importer and actual BPF assembler. An independent native object is
built from the original C root/provider; its result is not derived from the
importer's transformed IR. The test then performs real kernel JIT export and
linked Native/JIT execution. Host registrations are unchanged; one needed
positive KVM regression is added, with no deleted refusal test restored.

| Focused result | Observation |
|---|---|
| Before fix | New regression fails in44.04s at the actual BPF assembler: leaked native ret; exit8; no guest started |
| BPF provider control | Actual BPF emission succeeds and retains .BPF.provider.control before and after the fix |
| Function provider after fix | New KVM regression passes in62.55s; export/native/JIT rc0 and matching stdout |
| Existing constant-provider KVM case | Passes in27.30s; export/native/JIT rc0 and matching stdout |
| Existing host boot-body/Native-call case | 1 pass in51.63s; new census/header integration compiles and runs |
| Resource preflight |21GiB before reproducer;20GiB before function guest job;22GiB before constant guest job |

The before result is a host compiler failure inside the selected guest test,
not a failed or passing KVM run. It reproduces the exact missing function-path
operation: the BPF-provider control has already assembled successfully, then
the native-provider output fails on ret. After the generic fix, both compile;
the native-body test and unchanged constant test each complete export and
execution guests. Their existing Native/JIT assertions pass94 signed inputs
for the body and100 for the constant. This qualifies finite imported code and
its real export/link/execution, not universal equivalence or a full-image run.
Times include tool builds/cache state and are not performance measurements.

All implementation/test/document paths were clean before editing. The current
functions.md authority points to docs/function-status.md, which records terminal
A passes for accepted rung3 and rung4 cohorts. The active rung6 preparation is
invoked with the already-built /workspaces/rung2-inputs/build/census-unit; that
binary is neither rebuilt nor replaced here. The new header is compiled only
into the focused private tools for this row. No active census/export Python
module, worker scratch, kernel image or retained SECTION tool is modified.
This does not qualify the new source change in the running full-image cohort.

The committed section runner's provider selector uses the existing recipe and
private EBPFOS_TEST_TOOLS root. Its docstring now describes selection without
claiming that no KVM regression was added. Each long guest job is invoked
separately; only completed runs with actual receipts are reported. Raw data is
under /var/tmp/tree-backlog038 and may retire after this extract is pushed.
Retained inputs and other workstreams' scratch stay in place. No full make test,
Source replay, kernel build or measurement is run.

### BACKLOG-019 — one BPF instruction-length walk

Question: does the independent-unit bit-count comparison use the same complete
BPF instruction boundaries as the existing closure reader? The former walked
8 bytes even for 16-byte lddw and scanned callee EXIT bytes at that same stride.
Approved row BACKLOG-019 still held; all selected paths were clean. Rung 3/4 A
receipts were terminal. The active rung 6 source process uses a supplied frozen
census binary, while helper_closure is reached by separate helper/object-closure
commands, not that worker chain. LIVE native-entry and REPRO run/retention drafts
were left with their owners.

Change: `helper_closure.instruction_words` owns the existing 8/16-byte traversal;
`call_offsets` and the existing bit-count body/callee comparison consume it.
The existing call classification and refusal behavior are unchanged. No compiler,
verifier or runtime check is added, and nothing imports top-level verifier/.
The existing KVM test includes positive boundary controls whose lddw immediate
halves spell CALL and EXIT; the body comparison still covers independently
lowered storage, native assembly and per-CPU forms. No host or guest test
registration was added. The experiment runner reuses the section recipe's
retained image/backend and private tool builds. Its result initialization was
corrected in cba4e4933d before any run; no failed runner execution is claimed.

Setup: current-source x86 lowering plugin and batch-unit extractor built through
tests.toolchain into /var/tmp/tree-backlog019/tools; retained
/workspaces/SECTION-inputs/native.bzImage and
/workspaces/SECTION-inputs/source-refresh-compiler/bpf-codegen. The existing
bit_count_fixture.c is compiled separately as native C and BPF. Actual KVM runs
compare both v3 and v4 BPF against the original native results. Both arms use the
committed backlog032.py --mode after --test bit-count entry; the first is the
unmodified production baseline, not the runner's historical skip mode.

| Arm | Focused result | Native/BPF comparison | Guest rc |
| --- | --- | --- | --- |
| Baseline | 1 passed, 153.20 s | v3 and v4 each 4096 inputs, 0 errors | 0 |
| 2d9cd86d47 | 1 passed, 17.95 s | v3 and v4 each 4096 inputs, 0 errors | 0 |

All recorded host compilation commands completed successfully. Baseline builds
were reused in the second arm; the elapsed times are not a performance claim.
Available memory was 18 GiB before the baseline invocation (17 at test setup),
14 GiB before/at the second invocation. Own scratch was 38 MiB after both jobs.
Raw commands, verifier logs, serial and guest CSVs were under the owned
/var/tmp/tree-backlog019/{baseline,after}; the small extracts are retained in
results.csv. This is focused instruction-decoding and real bit-count KVM
qualification, not a whole-image rebuild, current-image acceptance or coverage
measurement. Own raw data is removed only after this extract is pushed.
