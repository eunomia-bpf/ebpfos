# Code map

Linux source flows through the compiler and LLVM passes into component objects.
libbpf loads them through the upstream verifier and JIT; the same objects feed
live entry replacement or the ahead-of-time image link. Evaluation calls these
shared implementations and compares workloads against separate native Linux.

This map describes modules, not lane ownership. Current work is in
[implementation.md](implementation.md); architecture is in
[design/README.md](design/README.md). Commands and exact interfaces live beside
their code. The previous per-file map is preserved in
[history/code-map-2026-11-03.md](../archive/history/code-map-2026-11-03.md); the static
[inventory](../experiments/onecode/modules.csv) is historical evidence rather
than a second source of module ownership.

## Commands and build

| Module | Path | Responsibility |
|---|---|---|
| Compiler command | `tools/compiler.py` | Dispatch the compiler's existing area commands. |
| Runtime command | `tools/rt.py` | Expose component loading, linking, native source versions and compatibility operations. |
| Evaluation command | `tools/eval/__main__.py`, `tools/eval/commands.py` | Dispatch evaluation to the shared compiler, runtime and guest libraries. |
| Build and test entry points | `Makefile`, `conftest.py`, `pytest.ini` | Build targets, test configuration and shared collection behavior. |
| Formal model | `formal/` | Lean definitions and proofs; its design and paper have their own owners. |

## Compiler

`tools/componentizer/` owns the compiler implementation. `driver.py` reads the
area `commands.json` files; Python libraries and compiler passes stay directly
usable. Extend the existing area rather than copying a pipeline into an
experiment. The [compiler README](../tools/componentizer/README.md) documents
the command interface. Safe loose-file moves and retained live dependencies are
listed in [the REORG inventory](../experiments/reorg-20261103/componentizer-files.csv).

| Module | Path under `tools/componentizer/` | Responsibility |
|---|---|---|
| Driver and shared interfaces | `driver.py`, root headers and Python modules | Command discovery, shared compiler data and pass interfaces. |
| Architecture descriptions | `arch/` | Target-specific source and machine conventions shared by lowering. |
| ABI | `abi/` | Preserve source calls, argument/result conventions and frame interfaces, including variadic calls, discarded results and native constant-formal interfaces. |
| BTF | `btf/` | Read, construct and reconcile type metadata and compiler containers; own source-return, debug/object-layout, array-segment and BTF storage-layout interfaces, BTF build recipes and recovery notes. |
| Change analysis | `changes/` | Compare source effects and describe changed implementations. |
| Component link preparation | `component_link/` | Build component ELF inputs, preserve compiler-local function identities and retain original native entry records. |
| Composition | `compose/` | Assemble component members and their dependency/closure information. |
| Execution contexts | `context/` | Describe source execution contexts shared by contract derivation. |
| Discovery | `discovery/` | Discover source functions, operations-table owners, holders and component relationships; own the shared binding-domain interface. |
| Effects and resources | `effects/` | Derive source state transitions, resource obligations and contracts. |
| Function routes | `function_route/` | Describe function routing within the shared compiler. |
| Idiom analysis | `idioms/` | Discover and lower generic source/machine idioms and field writes. |
| Imports | `imports/` | Describe and prepare native/BPF import semantics. |
| Indirect bindings | `indirect/` | Discover typed indirect targets and binding information. |
| Indirect calls | `indirect_calls/` | Compile indirect-call representations using the shared interfaces. |
| Link compatibility | `link_compat/` | Check source, type and component compatibility before linking. |
| Migration | `migrate/` | Discover owned objects and layout users; prepare in-place layout transactions. |
| Native source integration | `native_set/` | Export native source bodies, records, registers and imports; own program/side-storage roles, scalar storage-expression interfaces and opt-in diagnostic direct-native BTF contracts. |
| Object packaging | `package/` | Package compiled objects and their metadata for the common loader. |
| Planning | `plan/` | Construct component and source preparation plans. |
| Verification scope | `scope/` | Derive typed argument, context and verifier-scope metadata. |
| Sections and bindings | `sections/` | Preserve source section roles, inherited section metadata, boot lifetimes and native bindings; own the shared native-section interface. |
| Static calls | `static_calls/` | Represent Linux static-call sites and mutable bindings. |
| Whole-source compilation | `whole_kernel/` | Extract and compile source definitions through the shared passes; retain explicit backend outcomes. |
| Compiler fixtures | `fixtures/` | Input fixtures used by the compiler controls. |
| Compiler controls | `tests/` and adjacent `test_*` files | Focused controls for these same compiler modules. |

## Image and runtime

The [runtime interface](../runtime/README.md) is `runtime.link.api`, exposed by
`tools/rt.py`. Image builds and live replacements share `runtime/link/pipeline.py`
and `image.py`; verifier-first loading, trusted retry and upstream JIT use the
same C loader. See the [AOT interface](../tools/aot/README.md) for the handoff
from source compilation to native-section replacement.

| Module | Path | Responsibility |
|---|---|---|
| AOT configuration and native builds | `tools/aot/rung.py`, `build.py` | Resolve Kbuild configurations and retain matching native/source inputs. |
| AOT image link | `tools/aot/link.py`, `ld.py`, `place_sections.py`, `native_sections.py` | Substitute emitted function sections through the ordinary kernel image link. |
| AOT compiler support | Remaining `tools/aot/` passes and utilities | Prepare constants, function sections, patch/unwind records and import diagnostics. |
| AOT export runtime | `runtime/aot/` | Build-time loader/JIT export, runtime capture and native execution controls. |
| Component API | `runtime/link/api.py`, `components.py`, `component_version.py` | Catalogs, component versions and entry-link lifecycle. |
| Shared compile/load pipeline | `runtime/link/pipeline.py`, `image.py`, `image_link.c`, `tools/eval/whole_image/component_replay.py` | Compiler commands and one image preparer for direct/replayed transactions; verifier-first loading and trusted retry. |
| Link compatibility and context | Remaining `runtime/link/` modules | Source/type contracts, imports, binding domains, migration and restoration. |
| Link host support | `runtime/link/host/` | Host-side support for the shared link implementation. |
| Native versions | `runtime/native/` | Build whole-source native versions, source imports and entry preparation. |
| Process integration | `runtime/process/` | Existing process-side runtime support. |
| Workload observations | `runtime/measure/` | Native observations, workload controls and CSV handling. Finished-experiment execution and preparation scripts live beside their reports in `archive/experiments/v-linking/` and `archive/experiments/u-imports/`. |
| Struct-ops controls | `runtime/structops-eval/` | Existing struct-ops evaluation fixtures. |
| Runtime controls | `runtime/tests/` | Host fixtures and real KVM function checks for existing links, rules and object ownership; AOT section, constant-pool and source-import fixtures live with `test_section_metadata_kvm.py`. The common PLT probe/controller covers per-thread versions, default non-task execution, held-call retirement, paired syscall/fork/function costs, mapping observations, process/file operations selection and tracing coexistence. |

## Evaluation, guests and kernel

| Module | Path | Responsibility |
|---|---|---|
| Evaluation operations | `tools/eval/` | Evaluation subcommands and their existing libraries. The measuring lane owns `measure`. |
| Whole-image evaluation | `tools/eval/whole_image/` | Coordinate compiler/load outcomes, source cohorts, workload comparisons, retained results and publication. |
| Evaluation baselines | `tools/eval/baselines/` | Native and other baseline workloads used by evaluation. |
| Guest transport | `tools/kvm_guest/` | Shared guest execution, console transport and owned process cleanup. |
| Upstream kernel implementation | `kernel/kernel/ebpfos/`, upstream verifier/JIT/libbpf locations in `kernel/` | Kernel-side entry replacement and the actual verifier, JIT and BPF interfaces. Ordinary CALL and MOV-store exception metadata stays in the core verifier/fixups/x86 JIT; neither uses a multi-instruction or zero-byte KOperation descriptor. REP MOVSB/MOVSQ descriptors emit one instruction with fixed RDI/RSI/RCX inputs; their post-effect exception metadata retains partial progress. The submodule is pinned. |
| Compiler integration tests | `tests/compiler/` | Compiler fixtures, cases and integration controls; `btf.py` owns shared test ELF/BTF inspection and storage extents. |
| Function behavior fixtures | Other directories in `tests/` | Existing layout, task, pointer, object, file, socket and operation behavior checks. |

## Where a change is checked

The standing TEST lane selects checks; exact names and the shared
`function_check` marker are in [testing.md](testing.md).

| Needed behavior | Modules affecting its function check |
|---|---|
| Compile per rung | Compiler driver, `whole_kernel/`, extraction/lowering passes and `runtime/link/pipeline.py`. |
| Verification | Upstream verifier/JIT/libbpf, `scope/`, context contracts and component preparation. |
| AOT boot and full-image link | `tools/aot/`, source section metadata, ordinary Kbuild link and image workloads. |
| Runtime entry path | `runtime/link/image.py`, pipeline, loader and upstream entry replacement. |
| Replacement and rollback | Component API, migration/epoch modules, upstream publication, restoration and retirement. |
| Per-scope versions | Binding discovery, runtime binding clients and upstream rule/view mappings. |
| Performance baseline | Image workloads, guest timing and low-level workload controls. |

Current experiment inputs remain at their configured `/workspaces` paths.
Active archive stay at the top of `archive/`; finished reports that
have no current readers are under `archive/experiments/`. See the
[experiment directory](../experiments/README.md) for retained paths. Module directories under
`tools/` and `runtime/` stay in place; safe loose interfaces are grouped within
their existing owning modules. Proposed later directory moves are in
[the reorganization proposal](../experiments/reorg-20261103/code-moves.md).
