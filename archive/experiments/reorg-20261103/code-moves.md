# Code-directory moves after final measurements

No code directory is moved by this reorganization. The current `tools/` and
`runtime/` paths remain the build and import interfaces while compiler,
linker, measurement and KVM jobs are active. The [module map](../../../docs/code-map.md)
is the navigation entry point. Final measurement results and the owners of
live build commands must be available before deciding whether any move below
is useful; these are proposals, not queued execution.

| Current location | Proposed location | Reason and dependencies to settle |
|---|---|---|
| `tools/componentizer/fixtures/` | `tests/compiler/fixtures/componentizer/` | Put compiler fixture inputs beside the existing compiler fixtures. First inspect every C++ include, shell build recipe, lit input and source snapshot path; keep a fixture next to its pass when relative includes make that clearer. |
| `tools/componentizer/tests/` | `tests/compiler/componentizer/` | Put integration controls beside the existing compiler cases. First establish which checks are integration tests and which intentionally build beside a pass; update lit and pytest discovery without duplicating tests. |
| `runtime/structops-eval/` | `runtime/tests/structops/` | Group the existing struct-ops controls with runtime test fixtures if they remain test-only after final results. Establish whether any production/export build still consumes them before moving them. |

Keep `tools/compiler.py`, `tools/rt.py`, `tools/aot/`,
`tools/componentizer/`, `tools/eval/`, `tools/kvm_guest/`,
`runtime/link/`, `runtime/native/` and `runtime/measure/` at their current
paths. Their interfaces already have distinct jobs; a directory rename alone
does not remove duplicate implementations or improve the final experiment.
Shared loader/compiler functions remain in their existing owning modules.

For a later accepted move, use `git mv` in the same main checkout, update
imports, build recipes, fixture links and the module map together, and verify
the affected existing build/KVM checks through their owning workstreams. Paths
embedded in a currently running command or frozen input are a reason to
retain that directory until its owner finishes. No symlink wrapper, parallel
implementation or new dispatcher is proposed.

## Authorized loose-file grouping, 2026-11-03 continuation

The operator separately authorized grouping the 33 loose componentizer files.
No directory was renamed. Six clean files moved within the existing modules;
`componentizer-files.csv` gives all 33 decisions and proposed destinations.

| Destination | Moved files | Validation |
|---|---|---|
| `tools/componentizer/btf/` | Three `build-*.sh` recipes and `BTF-TYPES.md` | Registry sources resolve locally; shell syntax and driver help pass; actual source-return-types plugin builds through the relocated recipe |
| `tools/componentizer/discovery/` | `operations_owners.cpp` | Relative shared includes fixed; LLVM18 C++ syntax check passes |
| `tools/componentizer/abi/` | `variadic_abi.h` | LLVM18 header syntax check passes |

Before moving, native process commands plus open and mapped source paths were
inspected. None named the six old paths; the owner-analysis source and variadic
header have no current executable-source callers. The shell recipes are
resolved afresh by the existing driver registry, which was updated in the
same step. The source-return-types implementation stays at its original path.
No wrapper, alias, duplicate implementation or new build path was introduced.

The standing host suite PID485387 (`python -m pytest -q`, testcut-applied),
Native image builder PID484734 (`tools.aot.build`, repro-inputs), and rung3
preparation/export chain were active during review. The suite builds shared
compiler helpers and the image chain retains source/header paths. Twenty-three
shared files therefore remain: BTF/type/storage headers and passes, binding
domains/operations tables, source-return types, native symbol/section metadata
and shared ABI/import helpers. Their caller examples are in the CSV. This is a
conservative retained-dependency decision, not a claim that each file was open
at the instant of the scan. Two additional files have foreign work
(`btf_type_pass.cpp` modified, `source_identity.h` untracked); both stay put.
`README.md` and `driver.py` remain intentional root entry points.

The current module map and live registry references were updated; the archived
map's six hyperlink targets follow the moved files while its original labels
remain. Historical source inventories, hashes and frozen snapshots retain
their original recorded paths. Active source/header paths and running jobs
were preserved. Reconsider deferred files only after their current consumers
finish; do not move them to satisfy a flat-file count.

### Follow-up source-identity review

The root `source_identity.h` has since become tracked and clean. Its move is
still deferred: `migrate/layout_flow.h` and `migrate/source_population.cpp`
include it only in their foreign working drafts; those includes are absent
from the committed versions. Moving the header would therefore alter the
owner's unfinished integration rather than update a committed caller. The CSV
now records the actual caller-draft dependency instead of calling the header
itself untracked. No source or include was changed in this follow-up.

The earlier BTF pass draft has also landed. Its decision is now classified as
a retained image/compiler dependency: the whole-image PASS recipe and the
container pass still name its root path. The follow-up inventory has 6 moved,
24 retained shared dependencies, 1 retained caller-draft integration and
2 intentional entry points. Earlier counts above describe the initial scan.

### Further clean interfaces grouped after the disk priority

A new native-process command/fd/map scan found no reader of these three old
source paths or of their clean callers. The two ongoing full Source builds
(LIVE and REPRO) use their retained compiler profiles; rung3 continues its
existing KVM export. No build, guest or input path was changed.

| Original root interface | New owning module | Validation |
|---|---|---|
| `discarded_result_abi.h` | `abi/` | Header syntax and the existing linker-alias lit adapter, which builds the actual updated batch-units caller |
| `native_constant_formals.h` | `abi/` | Header syntax; all four clean component/native caller includes updated |
| `source_return_types.h` | `btf/` | Header syntax; clean pass/fixture includes updated; real plugin built by `tools/compiler.py btf build-source-return-types` and checked as ELF |

C++ bodies are unchanged apart from local include paths. The LLVM18 syntax
checks pass; the existing lit-adapter control passes; the driver produces a
135,080-byte ELF plugin. Peak child RSS was 851,300 KiB for the focused
control and 374,372 KiB for the actual plugin build. Available memory was
14 GiB before the serial checks; no large compiler/kernel/measurement job
was launched. Collection passes: 230/519 collected, 289 deselected.

The original 33-file inventory now has 9 moved, 2 deliberate root entry
points and 22 deferred. The CSV records the current reason for each deferred
file. In particular, `binding_domains.cpp` acquired another workstream's edit
during review, so its interface stays; `operations_tables.cpp` and
`linker_data_aliases.h` are source coordinates in the dirty current refusal
inventory. Those moves would require edits to another workstream's work.
`btf_type_pass.cpp` and `btf_image_types.h` again have active drafts.
The source-return translation unit stays at the root because its whole-image
PASS recipe is a foreign draft; only its clean interface moved.

Historical inventories, frozen-input paths and lesson observations keep the
paths they recorded. Actual Markdown links in the archived module map were
rebased while their original labels remain. The current module map describes
the owning interfaces. No wrapper, alias or duplicate implementation was added.

### Binding-domain interface after the caller became clean

The next recheck found `binding_domains.cpp` clean, so its unchanged 532-byte
interface could move to `discovery/binding_domains.h`. Four clean code/config
callers now reference that location. A fresh native command/map/fd check found
no old header or changing-caller reader. The existing `tests.toolchain.build`
rebuilt the actual binding-domain reader as a 978,280-byte ELF; peak child RSS
was 341,816 KiB. Collection passed: 230/519, 289 deselected (17.39 seconds).
No whole-source, kernel, KVM or measurement run was started.

The cumulative inventory is now 10 moved, 2 intentional root entry points and
21 deferred. The binding-domain translation unit stays at the root because
its runtime callers and current refusal inventory still have foreign edits.
README, the short implementation page and AGENTS audit were rechecked and
remain current; there is no old WK pointer or 79 KB schedule to rewrite.

### Retained native-section draft

The following recheck found no newly movable interface among the remaining
21: every item still has a dirty source, required caller or current refusal
inventory. `native_sections.h` now also has an owner draft, so its CSV reason
is updated from a foreign caller to foreign source work. Existing Source
compilation and KVM export commands remain active. README is still 5,327 bytes,
the implementation index 9,094 bytes, with no old WK/STATUS pointer; AGENTS
is unchanged since the resolved audit. No code or configured input moved.
Collection passed again: 230/519, 289 deselected (4.16 seconds).

### BTF storage interfaces after caller drafts landed

`array_storage_segments.h` and `btf_storage_types.h` now live in `btf/`.
Their definitions are unchanged. Eleven clean include callers and C5's current
production-path config follow the new paths; archived module-map hyperlinks
follow them while original labels and historical dependency snapshots retain
the paths they observed. A fresh native command/fd/map scan of both interfaces,
all changing callers and that config found no readers and no unreadable process.
LIVE/REPRO full Source jobs use their retained compiler inputs and were untouched.

The real existing array-layout executable rebuilt and passed all 13 controls.
The tail-layout executable rebuilt, but its manual invocation without the
required IR/BTF/arm fixture returned usage status 2; no tail behavior pass is
claimed. Collection passed: 230/519, 289 deselected (32.25 seconds).
The inventory now has 12 moved, 2 root entry points and 19 deferred.
`btf_image_types.h` is now clean, but its pass caller still has foreign edits,
so that interface remains at the root. No wrapper or duplicate was added.

### Compiler-local functions and native storage interfaces

After their caller drafts landed, `compiler_functions.h` moved to
`component_link/`; `program_storage.h`, `scalar_storage_expression.h` and
`side_storage.h` moved to `native_set/`. Thirteen clean callers now include
them at their owning paths. Only quoted local include paths changed in the
C++ sources/interfaces. The map and archived actual links follow the moves;
historical inventory labels and dependency snapshots stay unchanged.

The fresh command/fd/map scan found no reader of the four interfaces or
changing callers, and every process was readable. The shared index briefly
belonged to another Git operation after three moves; the remaining move
retried after that lock cleared, without deleting a lock or altering drafts.
The existing compiler-local identity control passes all 12 cases; scalar
storage-expression control passes 95 checks. The real typed-kernel-storage
binder rebuilt as a 3,875,392-byte ELF. Peak child RSS was 761,132 KiB; memory
available before the serial host checks was 21 GiB. Collection passes:
230/519, 289 deselected (13.86 seconds). No KVM/full build/measurement ran.

The original 33-file inventory now has 16 moved, 2 intentional root entry
points and 15 deferred integrations. Retained Source jobs and reusable inputs
keep their paths. No wrapper, duplicate implementation or behavior was added.

### Shared native-section interface after caller drafts landed

`native_sections.h` now lives in `sections/`, unchanged. Its seven clean
compiler/AOT include callers follow the new path. Current native commands,
mapped files and open-file inodes showed no reader of the header or changing
callers; no process was unreadable. The current refusal inventory contains no
coordinate for this header. Historical source labels and snapshots stay fixed;
the archived module-map hyperlink follows the move.

Two actual callers rebuilt as ELF through the existing test toolchain:
`tools/aot/source_sections.cpp` (69,712 bytes) and
`whole_kernel/batch_units.cpp` (5,625,584 bytes). Peak child RSS was 854,288 KiB;
19 GiB was available before the serial checks. Collection passes: 230/519,
289 deselected (29.95 seconds). These are host build checks, not a KVM or
behavioral execution result. No whole-source/measurement job was started.

The inventory is now 17 moved, 2 root entry points and 14 deferred. The image-
types interface is clean but its image-layout/native-readonly callers have
foreign drafts. The BTF pass source is also clean but its active whole-image
PASS recipe remains dirty. Their CSV reasons now name those real dependencies.

### BTF debug and object-layout interfaces after integration

`btf_debug_types.h` and `btf_object_layout.h` now live in `btf/`.
Their C++ definitions are unchanged apart from relative include paths.
Thirty-seven clean code/retained-fixture callers now use the owning paths.
The first pre-move scan found two active BTF compiler processes; no file moved
until those readers finished. A fresh command/fd/map scan then found no reader
or unreadable process. The current refusal inventory names neither header.

The existing array-layout executable rebuilt and passed 28 controls; the
existing native-storage-member executable rebuilt and passed its 3 paths,
8 exclusions and full-parent-layout control. Peak child RSS was 333,532 KiB;
18 GiB was available before the serial host checks. Collection passes:
230/519, 289 deselected (11.16 seconds). No KVM, whole-source or measurement
job was started. Historical dependency snapshots retain their observed paths;
the archived map's actual hyperlinks follow the new locations.

The original inventory is now 19 moved, 2 root entry points and 12 deferred.
The image-types interface still depends on the dirty native-readonly caller;
its CSV reason no longer lists the now-clean and moved layout interface.
No wrapper, alias, duplicate function or ordinary call-path change was added.
