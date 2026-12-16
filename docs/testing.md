# Tests

Install `requirements-test.txt` in the Python environment used by Make. BTF
inspection uses `bpftool` on PATH or `kernel/tools/bpf/bpftool/bpftool`
(built with `make -C kernel/tools/bpf/bpftool`). The
host needs LLVM/Clang 18 and its AST development headers (`libclang-18-dev`), FileCheck 18, a C compiler, libelf and zlib development
headers, and pahole with BTF global-variable support (the retained environment uses 1.31).
Tests reuse the shared CMake toolchain and its PIC libbpf. Compiler dependency
files let later runs reuse unchanged tools.
Test helpers use the UAPI directory beside the selected shared libbpf archive
directly. The former test-tools scratch directory and header-copy selection
are obsolete; no second header tree is staged for these checks.

```
make test
make test JOBS=3 PYTEST_ARGS='--guest --kernel-image=/path/to/bzImage --guest-results=results/guest-run'
```

Set `PYTHON=/path/to/venv/bin/python` to use a virtual environment. Python tests
are discovered by `pytest.ini`, including runtime, compiler, AOT, evaluation,
standalone verifier and shared tests. Archived code is excluded. LLVM RUN and
FileCheck specifications under `tests/compiler/` are pytest items through
its format adapter; the existing LLVM semantics are retained. To select a
host case, use `python -m pytest PATH -k NAME`.

The host section tests build the x86 decoder from the kernel source with
the shared toolchain. Pass `--runtime-tree` to run the object metadata check
and the compiler cases that require kernel BTF against an existing build.
They use `build/tools/objtool/objtool` and `build/vmlinux` in that tree.
Without this option they look under `.build/kernel-x86_64` in the checkout.
Explicit per-case arguments still take precedence.

Runtime controls select the shared tree with `--runtime-tree`, prepared
image-link fixtures with `--image-link-inputs`, and existing tier/export
tools with `--tier-loader` and `--aot-export`. `--source-baseline` selects
the source-address baseline expectation. These arguments replace the former
environment selections. Per-case settings use the existing `--guest-config`
JSON file: a node ID, test-file path or case-directory path maps to a list
of command arguments, in that precedence order. For example:

```json
{
  "runtime/tests/test_operations_entry_kvm.py": ["--methods-only"],
  "runtime/tests/test_image_source_kvm.py": ["--inputs", "/path/to/prepared", "--target", "seq_putc"],
  "runtime/tests/test_image_canary_kvm.py": ["--inputs", "/path/to/prepared", "--request-inputs", "/path/to/requests", "--request-baseline"]
}
```

On x86, `test_clock_publication` uses `--runtime-tree` with prepared
`rdtsc` and `native_sched_clock` bodies and the matching native image.
It checks the clock operation in each emitted entry, publishes under
both policies with PID scope and rolls back each version. This covers
admission and publication only. It does not measure clock accuracy.

`test_ext4_publication` requires all 13 prepared ext4 readers, including
`ext4_orphan_file_empty`, to publish under `safe` with PID scope and roll back.

`test_idle_clock_publication` in the same file prepares
`_update_idle_rq_clock_pelt`, resumes its three returning warning sites
and runs `ebpfos-btf-write-requests<runqueues>`, which requests
`clock_pelt`, `clock_idle` and `clock_pelt_idle` and gives the `rq`
argument the nominal writer ABI. The guest grants those three `rq` fields
and the warning sites, publishes under `safe` with PID scope, and counts
kprobe hits on the tail transfer from `update_rq_clock` and on the native
body over 16 forks before, during and after publication. The native body
must not run while the entry is published. Two more boots must fail
publication: one withholds the `clock_pelt_idle` grant, the other loads
the same instructions without the field requests and writer ABI.

`test_rq_clock_write_requests` in the same file links `update_rq_clock`
with `_update_idle_rq_clock_pelt`, `sched_clock_cpu` and `sched_clock`,
resumes their four returning warning sites and runs
`ebpfos-btf-write-requests` for `runqueues` and `__percpu_area`. It
lowers these four and `native_sched_clock` from the runtime tree's
`inputs/linked-ir.bc` with its `compiler/units`, so their warning sites
match the linked image to the source line. It
requires exactly three per-CPU atomic requests: `__preempt_count` from
`sched_clock` and `sched_clock_cpu`, and `sched_clock_data.clock` from
`sched_clock_cpu`. Under the same grants, the guest must refuse
`update_rq_clock` at the loop check and a copy of the body entered as
`resched_curr` at the eight-byte `sched_clock_data.clock` write, and
publish nothing. A second boot is a positive control for a reliable TSC
only: the test folds the `__sched_clock_stable` load to true, so the
unstable branch and its exchange loops drop out, and withdraws the
`sched_clock_data.clock` grant. The guest log must report
`sched_clock: Marking stable` and no `Marking unstable`, and
`update_rq_clock` must publish under `safe` with PID scope and roll back.
Over 16 forks before, during and after publication, that boot probes the
`update_rq_clock` call in `wake_up_new_task` and the instruction after
it. All 16 calls must return, and the native body must run once inside
each call before and after publication and never while it is published.
The production retry paths are unchanged.

With `--runtime-tree` and its `inputs/native.bzImage`, the execution-context
case prepares its own inputs unless supplied explicitly. The
`test_derived_state_families` case checks inode and socket summaries against
the guest's BTF and records all nine peer decisions in `families.csv.gz`.
It runs in guest userspace before publication.

`test_shared_state_contracts` uses the same native build and the existing
`inputs/workloads/e7/lower.img` ext4 fixture. It creates the shared file
inside the guest. Before publication it checks lookup and key enumeration
on each of nine operations maps when empty, populated, deleted and
repopulated. It then exercises one verified selection rule and twelve
native methods. It writes the seven check tables under
`shared-state/run`. The guest kernel must support operations maps.

Both module cases also accept prepared `--inputs`. Supply `--kernel-config`
with prepared inputs if the matching kernel disables module unloading.
In that configuration the tests require the unsupported-operation response.
Otherwise the module must unload successfully.

For `runtime/tests/test_operations_entry_kvm.py`, the `--methods-only`
case checks lookup, replacement, deletion and reinsertion through the
operations map API. With the matching `--runtime-tree` and image it builds
the controller and module from source and writes results under
`operations-methods/operations`. To reuse prepared inputs, supply `controller`
and `module/operations_entry_fixture.ko` under `--inputs`. The same
`--kernel-config` rule applies to those prepared inputs.
The full transaction case still requires both `bpftool` and `versions.o`
under `--inputs` and a kernel that supports unloading.

For `runtime/tests/test_examples.py`, set `--inputs`, `--bundle` and
`--console` in the case configuration. By default, `hello` boots the
bundled AOT image and the other examples boot the bundled native image.
Use `--kernel-image` to select a different kernel and set `--library` in
the case configuration to supply its component library. Each override is
optional. The test checks the recorded kernel path for each guest.

For `runtime/tests/test_cli_kvm.py::test_installed_cli_cgroup`, supply
`--inputs` with the directory produced by `prepare` in that file. The default
uses the bundled AOT image. To check both default and safe publication,
pass `--kernel-image` and set `--library` to the matching component library
in the case configuration. Rebuild the prepared controller when updating
the test. The second guest writes its results under `safe/`.

The guest check `runtime/tests/test_address_predicates_kvm.py::test_address_predicates`
needs only the kernel image and guest results directory. It checks two independent
map lookups under `safe` for all four hit and miss combinations. The objects test
whether either address is nonzero or both are zero, with separate comparisons,
a bitwise OR before the zero test, and a mixed pointer and integer case.
Inspect `address-predicates/run/load.csv.gz` for admission and
`run-0.csv.gz` through `run-4.csv.gz` in the same directory for return values.

For `runtime/tests/test_cli_kvm.py::test_saved_selection_hello`, supply
`--bundle` and `--component` in the case configuration. The test rebuilds
from the saved component row using the bundle's BTF. To run it against a
different kernel, pass `--kernel-image` to pytest and set `--library` in
the case configuration to the matching component library. Omitted inputs
keep their bundle defaults, as in `test_mcp_hello`.

The source check also accepts `--module`, `--callback` and
`--expect-trusted-callx 0|1`. The canary check also accepts `--btf`, `--linker`,
`--file-inputs` and `--global-bundle`. Inputs and image builds remain separate;
configuration parsing does not prepare or build them.
The kernel-rule test-file entry accepts `--inputs`, `--held`, `--tracing`,
`--workers`, `--composites`, `--data-baseline` and `--route stock|current|plt`.
Generated-operation controls accept `--inputs`, optional `--kernel-build`,
`--pahole` and `--expect-retired`. A node entry such as
`runtime/tests/test_generated_operations_kvm.py::test_generated_operations[objects]`
selects that mode's prepared inputs; a file entry supplies common inputs.
Dynamic-epoch entries accept `--inputs`, `--plan`, `--group`, `--lifetime`,
`--shared-owner`, `--capture`, `--spans`, `--preserve`, `--grow` and `--nested`.
Live-replacement entries accept `--inputs` and `--config` for the existing run
document. Autobind entries accept `--inputs`, `--qmp` and `--boot-args`; use
node entries when modes have different prepared input directories.
Pointer-global entries use `--module` and `--btf`. Unused-argument fixtures
share `--btf` and `--codegen` with their checks; callback-owner controls add
`--optional-owner`. A shared option reader lets fixtures and checks consume
their own options from the same entry.
Section-metadata entries select `--symbol-export-driver`, `--export-driver`,
`--source-compiler`, `--census-compiler`, `--codegen`, `--pool-codegen`,
`--device-table-symbol` and `--pahole` (default `pahole`). These retain the
separate compiler/driver roles and existing fallback order. Optional Native
dispatcher inputs use `--dispatcher-control` and `--native-object`;
relocation controls accept `--kernel-config` and `--objtool`.
KOperation binding entries use `--codegen`, `--export-driver`,
`--census-compiler`, `--pahole`, optional `--target-btf`, `--count-control`
and `--prepare-only`. The count-control value `barrier` selects the same
fixture as before. The host current-source compilation control also accepts
`--pahole`, retaining its canonical encoder or `/usr/bin/pahole` fallback.
Component native/source/version/table/cgroup/epoch controls and the host epoch
fixture read `--inputs` from that entry. Native/source/version controls also
read comma-separated `--modes`, defaulting to `oracle,objects` as before.
Pointer-core, side-field, enum/object-epoch, object-field/lifetime, layout-user
and static-population entries also use `--inputs`. Pointer controls accept
`--pointer-read`; side-field controls add `--retained`, and enum-epoch controls
accept `--meaning` and `--unchanged`.
The tree's holder-discovery control passes its prepared directory with
`--minimal-holders-inputs`.
Memory-move controls read `--codegen`, `--plugin` and `--kernel-build`;
reference inference reads `--inputs` and `--tool`. Required-call entries
accept `--extracted` and `--explicit`, with their wrapper controls passing
these arguments directly. Profile and state-budget comparisons read
`--baseline`; node entries retain distinct baseline choices per mode.



Compiler helper cases are registered in `tests/compiler/cases.json` and run
through the same pytest collection. Each specification runs the helper's IR, ELF or native assertions and checks
its completion with FileCheck. Shared fixtures build current compiler tools
with LLVM 18, the kernel's libbpf headers and PIC libbpf. `JOBS` controls pytest
workers. Historical comparisons require the original compiler
and input; pytest reports those cases as skipped until supplied. Set
the shared `--guest-config=/path/to/case-inputs.json` (also accepted as
`--compiler-config`) to a JSON mapping from
helper path to its complete argument list. Temporary `--out`/`--work` options
are supplied if omitted. The current compiler is never used as a substitute
for an archived baseline.
Direct helper runs use `python3 -m tests.compiler.run_case --config FILE HELPER`;
direct lit runs use `--param compiler-config=FILE`. Both use the same mapping
and preserve the existing per-helper temporary-output arguments.

Guest mode needs `/dev/kvm`, QEMU, cpio and a static BusyBox. Every guest run
belongs in the Workspace queue, with a memory budget and a worker count that
fits it. The example's three workers are for a 40 GiB test job. It reads an
existing kernel image and writes serial output and results under
`results/$(RUN_ID)/`. The default cases cover BusyBox, guest lifecycle, BPF load/run and
rejection, and the upstream may_goto probes. A completed serial result is
required; a QEMU exit by itself is not a test result. The runner shuts down
guests that halt without turning off their virtual machine.

The `test_native_jit_export` guest case uses the selected build's
`inputs/native.bzImage`, export driver, smoke objects and kernel configuration.
It checks six standard exports, six patchable exports and five symbol exports.
For each loaded entry program it records the return value before and after
export on the same descriptor. Socket results must agree with a native build
of the fixture. The three symbol programs must return zero. The test compares
the exported objects byte for byte with the standard driver output. It does
not execute the relocatable objects.
Pass `--runtime-tree` if the image path does not identify the build directory.
The separate `test_aot_jit_export` case also needs the prepared relocation
checks in its `--inputs` directory.

Tests of prepared compiler outputs need their original inputs. Supply one
JSON mapping from test directory to its argument list using
`--guest-config=/path/to/cases.json` in `PYTEST_ARGS`. Here `OPERATION_FILE` is a caller-supplied existing file:

```json
{
  "tests/arena-pointer-storage": ["--operation", "OPERATION_FILE"]
}
```

The selected case receives `--out` under the shared result directory. Other
prepared cases retain their existing named options (`--build`, `--canonical`,
`--btf`, `--types-plugin`, and so on); supply those inputs in the same JSON.
Protocol-loop and type-authority controls under `tools/componentizer/tests/`
use the same configuration, with keys matching their test directories.
An omitted prepared case is reported as skipped. These cases neither replace
nor rebuild the kernel image automatically.

The [field grant test](../runtime/tests/test_type_authority_kvm.py) checks
task and TCP stores under both policies across six guest boots. Only the
safe TCP table with both requested fields and both boot grants runs.
On three fresh loopback connections, the first transfer grows the window
by two segments. The second transfer must run the callback again without
further growth. The guest then detaches the table and checks that a new
socket cannot select it. This bounded callback tests field writes and
per-socket state independently of the Reno growth implementation.

`test_cubic_array_writes` in the same file links the prepared CUBIC
callbacks into their `tcp_congestion_ops` slots with `--runtime-tree` and
its `inputs/native.bzImage`. For each final callback, `ebpfos_callback_writes`
uses its direct stores to request complete integer fields and slices of
`icsk_ca_priv`. The guest boots three times, first without grants,
with the array and `snd_nxt` grants, and with the array, `snd_ssthresh`,
`snd_cwnd` and `snd_cwnd_cnt` grants. The first two boots and the exact
boot without the threshold callback's last request must fail with
`EACCES`. In the second boot a single store to `snd_nxt` must also fail
with `EACCES` despite its grant. The full exact boot must load, enter
loss on a loopback connection, set the CUBIC threshold and grow the
window during recovery. The test lowers `cubictcp_cong_avoid` again from
the tree's `inputs/linked-ir.bc` with the checkout's table pass instead of
using its prepared body. Both cube-root table loads must read one 64-byte
`.rodata` pool.

The `reno` parameter links `tcp_reno_ssthresh`, `tcp_reno_undo_cwnd` and
`tcp_reno_cong_avoid` instead and boots once with the `snd_cwnd` and
`snd_cwnd_cnt` grants. The same callback must fail with `EACCES` when
one of its two derived growth requests is withheld. Dropping the first ACK forces a retransmission
that must run the threshold and undo callbacks and then grow the window.
The loader then prints 16 alternating pairs of 8192 4 KiB loopback
transfers under native `reno` and the safe table, without execution
counters; these timings are not checked.

Host tests and mocks are diagnostics. Kernel execution evidence comes from
real KVM tests, with each run appended to the workstream CSV and a milestone analysis when the
milestone finishes, as required by [CONTRIBUTING.md](../CONTRIBUTING.md).

The existing measurement I/O host item also compares the three retained baseline
reporters with the original archived report functions. Synthetic compressed
samples produce ten byte-equal CSV/JSON/Markdown outputs. Only report function
bodies are executed; subprocesses are intercepted, and archived build/guest
handlers are not imported or run. This is format/calculation compatibility,
not a replay of historical timing measurements.
It also imports the retained census receipt library and checks its packed
writer through the existing I/O controls after archival of the unregistered
supervisor entry. The supervisor and reporting collectors are not launched.

For the component census, put the matching static archive in the `libbpf`
field of `--component-config`. The loader uses that field directly; the
historical runner's `EBPFOS_LIBBPF_ARCHIVE` interface is separate. The
`ImageInputs` host control checks the recorded loader command with Clang
intercepted, so it supplies configuration evidence without a build or guest.
The shared tool command selects a backend source with `--bpf-source PATH`
(default `auto`); `LLVM_BPF_SOURCE` remains the CMake input name, while the
command uses its argument. The focused toolchain failure control intercepts
the locator to check both argument choices without configuring or building.
The native-component adapter forwards `--kernel-source PATH` after its output
path. `NativeComponent.build` supplies it from the description's `source_tree`;
the old `KERNEL_SRC` environment selection is retired at this boundary. The
build-entry script retains its historical interface. The build-script host
control records the real shell adapter's arguments and intercepts the runtime
caller before any compiler executes.

The tree and retained-prefix link command pass their encoder executable as
`tools.aot.build --pahole-binary PATH`. That command forwards it through the
existing child-only `PAHOLE_BINARY` protocol used by `pahole-globals.sh`;
legacy direct callers of the wrapper retain that protocol. The module-storage
preparation scopes the same selection to its Kbuild children. The build-script
host control intercepts tool installation and Make, checks the real command
entry and native recipe dry-run, and confirms that retained-input checks
leave the caller's encoder environment alone. It does not build or boot.

Retained per-CPU BTF comparisons pass a search path to the existing `btf_dump`
reader. The build-script host control exercises two concurrent readers with
unset, empty and populated inherited `PATH`, intercepting bpftool and stopping
before object comparison. It checks that each captured-tool prefix stays local
to its reader, and retains the normal default, split-BTF and kernel-tool
fallback command shapes. No compiler, BTF tool, image build or guest executes.

Scoped legacy builders receive their selected archive as the existing adapter's
`library` argument. Its independent runner getter is restored after success or
failure; fallback selection no longer writes the process environment. The
image-input host control uses a fake legacy builder and metadata-only archive
fixture, retaining explicit-missing-input behavior and checking restoration.
It invokes no source capture or compiler and makes no claim about a shared
CMake builder's archive configuration. External legacy environment readers
remain compatible.

The shared tool command accepts `--jobs`, also available as `jobs` on its
Python APIs. The existing whole-image tool-build caller passes its original
worker count explicitly. Configure and build children still receive the same
`CMAKE_BUILD_PARALLEL_LEVEL`; omission retains inherited/default behavior.
The focused first-failure host control intercepts configure/build CMake,
installation and directory/lock operations to check default/explicit configure,
single/group build, locator and CLI handoffs. It also expands the production
object-publication loop with `cmake -P` and recording command/target functions,
checking both outputs' exact commands and dependencies without compiling.
The same argument control covers absent/present/absent ccache selection for
both C and C++ launchers: empty values must be passed explicitly to clear a
previously cached launcher. It retains inherited and explicit worker choices.
Its full Ninja fixture is a separate existing item that compiles tools and is
not part of these configuration-only controls.
The same host item exercises the retained `whole_image.run.build_all` API
after archival of its unregistered parser/watch entry; it stops on a mocked
first tool-build failure rather than invoking a compiler or stage-graph writer.

The retained argument/result and callback fixture interfaces are in
[runtime/tests/test_readonly_result_kvm.py](../runtime/tests/test_readonly_result_kvm.py)
and [runtime/tests/test_unused_arguments_kvm.py](../runtime/tests/test_unused_arguments_kvm.py).
Their paired backend and matching-BTF environment variables select the supplied
fixture inputs. Current additional-check integration follows [CONTRIBUTING.md](../CONTRIBUTING.md)
and [verifier/README.md](../verifier/README.md); old fixture refusal counts do not
describe the current production pipeline.

## Function checks

Current maintainer priority is compiled-body loading and AOT boot matching, rung 1
first, then rung 2 and upward. Reuse the active owner run for each rung. TEST also
keeps runtime, replacement and scoped-version checks current when their code
changes; TESTCUT owns host-unit cleanup. Check A ends after the
production compile/load/export commands. Check B runs the existing production
AOT builder and then compares that rung's native/AOT workloads. Its result no
longer determines check A's result. The source recipes use the UNITS compiler
and `/var/tmp/ebpfos-source-cache`; completed source products are retained.

The per-rung status and actual errors are in the
[generated function table](function-status.md). Run
`python3 -m tools.eval function-table` to regenerate it from receipts.
The existing pytest runner records marked checks and refreshes this page
automatically; TEST runs checks rather than writing verdicts into Markdown.

Recording can be selected explicitly with
`python3 -m tools.eval --function-events FILE COMMAND ...`, the workload
config's `function_events` field, or the shared guest API's same-named
argument. Parallel guest callbacks preserve that recording context, and live
transaction workers pass it to their nested guest thread. Measurement puts
the journal into workload launch config, preserving command equality for
resume, and keeps the owner's journal while establishing its own observation
state. The pytest hook scopes this context without changing process-wide
environment values. Generated saved-command descriptors declare
`function_events_position` for their supported CLI prefix; older arbitrary
commands receive compatibility environment only in that child. An explicit
saved environment selection remains authoritative. The requested command
stays in `*-command.json` for resume; when passive arguments differ, the
exact execution is retained as `invocation` in `*-status.json` and in the log.
This changes no test admission or measured definition.
Tree callers pass `TREE OUT --function-events FILE TARGET...`; the existing
runner forwards this as a make argument, and the shared measurement command
receives the explicit recording context. `live-in-window` accepts the same
option. Omitted context keeps the usual targets and compiled inputs.

Rung inputs and build/export commands are selected by the committed
[function-check configuration](../experiments/testclean/config.json) and the
owning run's guest configuration. Keep the matching native/source cohort and
existing output journal when continuing a run. The [generated function table](function-status.md)
records accepted cohorts, replay lifecycle and actual receipts.

The retained KVM check
`runtime/tests/test_section_metadata_kvm.py::test_source_constant_pools_reach_the_image_link`
exports and links the selected source body, retires its compiler scratch, and
compares its constant-table results with native execution. This check guards
the data needed by A and B; it does not establish a completed rung.
Set `--census-compiler` in the guest configuration to the deployed `census-unit` when qualifying
a retained recipe; the existing fixture otherwise builds the current source.

The shared workload configuration's `export_transport` field reaches both
guest export generation and the owned launcher directly. The private launcher
prefix `--export-transport VALUE` precedes its timeout/owner arguments; child
arguments remain intact. Without an override, export generation retains its
serial default and the launcher retains its RAM preparation default. Host
lifecycle controls use ordinary Python children and mocked export preparation.

`runtime/tests/test_section_metadata_kvm.py::test_native_provider_assembly_does_not_enter_bpf`
imports a Clang-native function provider without carrying its machine assembly
into BPF, while retaining and assembling a BPF provider's target assembly.
It uses the section recipe's exporter/backend and compiler selection, then
exports, links and compares the imported body with an independent native build.

`tools/componentizer/tests/percpu/test_guest.py::test_guest` executes the existing,
selected and branch-merged CPU reads in defined/external storage modes on
four guest CPUs. Symbolic coordinates are bound before emission; loaded JIT
bodies retain direct GS accesses. The existing host `test_percpu_effects`
covers same-source merging and distinct-source separation.

Check B compares the complete linked image with its matching native workload.
Focused export/link controls retain their own input scope and receipts.

The retained KVM control for assembly frame transfers uses the existing
exporter, AOT linker and native/JIT execution comparison; it caught code that
emitted successfully but
crashed when its first output overwrote a still-needed address
([repair and execution evidence](../experiments/p-compiler/native-transfer-frame/analysis.md)).
The full run also caught duplicate BTF source-line offsets: both verified
and trusted loads rejected them
([metadata repair evidence](../experiments/p-compiler/native-line-info/analysis.md)).
These controls guard the frame mechanism used by A and B. The complete rung's
startup instructions and workloads still require check B.

Select the real-image checks with the `function_check` marker through the
existing runner. The shared function-check input configuration is
[experiments/testclean/config.json](../experiments/testclean/config.json).
Missing compile-to-load recipes and missing AOT images are failures to complete
the requested function check; a fixture or a saved receipt cannot replace them.

Run them with `-m function_check` in the guest-mode `PYTEST_ARGS`. Images and their inputs come only from the one
persistent tree (`/workspaces/store/trees/edit-loop-native`) and the repository; the retired
`/workspaces/*-inputs` folders are gone (CONTRIBUTING.md).

The guest configuration maps `tools/aot` to
`["--config", "/workspaces/repository/experiments/testclean/config.json"]`.
Use the original matched native/AOT images and source inputs for each rung;
do not replace a missing rung with another configuration.

| Function | Marked KVM test | What it checks |
|---|---|---|
| Compile per rung (A) | `tools/aot/test_rung.py::test_rung_source_compiles_and_loads` | Runs the production unit compile/cache, preparation and real KVM load/export commands on that rung's current objects. Absent recipes or outputs fail explicitly. AOT boot has its own result. |
| Native call boundary | `tools/componentizer/tests/native_abi/test_stack_link_guest.py::test_stack_link` | Production C/BTF compilation, normal component loads and direct entry publication; native, component and callx argument/result execution. Refusal controls for the deferred native-contract checks are disconnected. Configure `tools/componentizer/tests/native_abi` with the `--image`, `--kernel-build`, `--pahole` and `--direct-entry` inputs recorded in the [call-boundary experiment](../archive/experiments/verifier-call-boundary/config.json). The check defaults to a pytest work directory and the shared current codegen; `--work` and `--codegen` remain available for controlled experiments. `--trace-entry` retains Linux function-graph return values for diagnosing cold entry publication failures. Receipts retain the actual verified or trusted load tier for field-only live variadic tails; successful loads do not establish the deferred contract checks. |
| Variadic static trampoline imports | `runtime/tests/test_native_call_kvm.py::test_variadic_static_trampoline_load` | Normal-only loads of two physical arities of the same mutable native trampoline on the shared Native and AOT images; the trampoline is never executed. |
| Scalar native address atomics | `runtime/tests/test_native_call_kvm.py::test_source_address_atomics` | Normal component loads and 256 executions each of 32/64-bit unaligned compare-exchanges, with success/failure results, final word and volatile neighboring bytes. The baseline mode expects the original alignment refusal. |
| Native source stack indices | `runtime/tests/test_native_call_kvm.py::test_native_source_stack` | Execute a declared native frame with a volatile index whose numeric bound is lost, across 256 inputs; retain the ordinary BPF refusal. Baseline mode retains both original refusals. |
| Process-tree publication selector | `runtime/tests/test_kernel_rule_kvm.py::test_process_scope_program` | Existing rule query selects main/new thread of one process, leaves an independent peer unchanged, and restores both after withdrawal. The distinguishable replacement is explicitly staged Native code. |
| Verification | `runtime/tests/test_default_scope_compiler_kvm.py::test_default_scope_compiler` | Production source extraction, lowering and code generation; a rejected untagged program and an accepted tagged program; verified execution equals native execution. Diagnostic-capable kernels also report and require production arm0. This is a finite source-protocol control. |
| Native-frame instruction preservation | Queued `kops-frame-preservation-controls` target from `verifier/tools/componentizer/effects/kops.mk` | Reuses `runtime/tests/trusted_load_check.c --instruction-preservation-only`. Identical ordinary and native-frame programs contain a known branch, an unvisited arm and a no-op. Translated-instruction readback requires the native-frame body to remain byte-identical and ordinary BPF to retain its optimizer. The control contains no native-sequence marker and executes no privileged instruction. |
| AOT boot per rung (B) | `tools/aot/test_rung.py::test_rung_aot_boot_matches_native` | Builds the AOT image from that rung's exported compiled bodies through the existing production builder, then compares its own BusyBox, console, block, network and configured workloads with native. Missing exports or images fail. |
| Runtime path | `runtime/tests/test_aot_live_kvm.py::test_source_live_replace[runtime-view]` | Publishes the prepared compiled source bodies in a running native kernel, compares workload output and checks every transaction entry restores. |
| Decoded direct caller publication | `make -f tools/aot/tree.mk T=... usecase-live-proof` | Runs the existing native-entry instruction control on host and in KVM, covering conditional branches, loop/prefix semantics and exact restoration; replays the retained failing minimal-configuration batch and isolated release transaction through the production entry publisher. |
| Live replacement and rollback | `runtime/tests/test_aot_live_kvm.py::test_source_live_replace[aot-entry]` and `[aot-view]` | Keeps a source-probe worker active through publication and rollback, inside the selected cgroup for view modes. Entry bytes recorded in each phase prove that this continuing worker sees the original, replacement and restored entries; every returned result and BusyBox/virtio output must match. `[runtime-view]` checks the native-image path. |
| BTF binding publication | `runtime/tests/test_generated_operations_kvm.py::test_generated_operations[constant_results]` | Native BTF storage and compiler-derived caller holders publish through table and function mappings, retain original addresses and code bytes, and roll back. The complete-holder input also publishes every holder of its changed member and records actual verified/trusted verdicts. Set `RT_CONSTANT_RESULT_INPUTS` to the prepared inputs and use their matching kernel interface; [storage setup](../experiments/v-linking/l9/module-storage/analysis.md), [complete-holder setup and limits](../experiments/v-linking/l9/source-cpu-holders/analysis.md). Direct Source entry verification and rollback also run with the production backend default on a matching mapping guest ([PoC](../experiments/v-linking/l9/direct-entry/analysis.md)). The same check includes the private inline allocation holder and compares every prepared member/caller/program copy with its actual text/table publication and rollback ([PoC](../experiments/v-linking/l9/private-inline-holders/analysis.md)). |
| Per-scope versions | `runtime/tests/test_image_canary_kvm.py::test_per_scope_versions_on_aot_image` | Two containers share lower-file pages while selecting different versions of an actual AOT overlay fsync body, continue reading through switch and rollback, and retire their BPF programs, links and maps. The check requires the workload component in the linked AOT entry records. Full-source conversion remains a separate check. The older `test_ptview[views]` remains the Native mapping control. |
| Performance baseline | `tools/aot/test_rung.py::test_native_aot_performance_baseline` | Times the same syscall workload on the matched native/AOT images, retains both times in `timings.csv`, and compares functional output. There is no performance threshold. The existing check honors declared `cycles` and named `aot_images` arms; the default remains one cycle. Recipes may rotate workloads and compare captured console bytes through the same runner. |

Full-rung A preparation/export and B build recipe stages apply the
[repository resource policy](../CONTRIBUTING.md) through the existing stage runner's
explicit `minimum_memory=12` option. Completed command receipts are reused
before waiting; actual new heavy stages use the shared memory helper. Other
stage callers retain their existing default behavior.

The shared KVM function launcher includes its input files in the standard
initramfs. Retained images need no virtio block driver to receive a test's
inputs. Cpio output is streamed through gzip on the host instead of buffering
the complete uncompressed archive.

A producer configuration selected by `--config` in the
`runtime/tests/test_aot_live_kvm.py` entry of `--guest-config` reuses its
`boot` recipe (or retained `B_workloads` recipe) and `kernel_work` SDK. The live checks compile the
current observer module against that SDK before booting the selected image.
Kbuild receives the pinned kernel source and the SDK output directory explicitly,
so a retained output Makefile need not keep a retired source directory alive.
The SDK supplies generated headers and exported symbols, keeping the observer's
kernel release and configuration with its producer. The configured `pahole`
encoder is also passed to Kbuild for module BTF generation. Live replacement
checks use the shared CMake `image-link` target from the current checkout and
kernel UAPI, as do the per-scope and BTF publication checks by default. A loader
binary retained beside an image is not the client under test.

Generated-operations checks can also receive `--kernel-build` for the
selected image SDK and `--pahole` for its BTF encoder, in the
`runtime/tests/test_generated_operations_kvm.py` entry of `--guest-config`. They rebuild
the fixture from current source using the retained Makefile's case flags,
rather than transporting a module built for another kernel configuration.
Split BTF rebasing does not repair a different `struct module` C layout. Rebuilt providers also refresh the retained operations sidecars from their actual ELF allocation coordinates; old local offsets do not identify the new layout.



Host pytest and lit cases follow the shared item budget in [CONTRIBUTING.md](../CONTRIBUTING.md).
The current discovery rules are in `pytest.ini` and `tests/compiler/cases.json`;
[the cleanup report](../experiments/testclean/applied/analysis.md) retains the old
keep-set counts and deletion history.


Each run is recorded in `the test log directory`
and its exit status in `<UTC timestamp>.rc`. The latest result of each function
is generated in [function-status.md](function-status.md) from its marked test
receipt, including the tested commit, time, failing case and raw path.
Receipts are under `results/function-checks/`; `measure` outputs supply the
verified shares. Missing receipts and unrecorded metadata remain explicit.
The old state table is a pointer to this page. Focused host checks do not
replace a function's last KVM result. The single `make test` entry acquires
the shared Makefile lock in both host and guest modes. The retired separate
targets are preserved in [archive/tests/legacy-test-targets.mk](../archive/tests/legacy-test-targets.mk).

Argument/result fixture modes and their backend requirements are documented
beside the [existing tests](../runtime/tests/test_readonly_result_kvm.py).

The opt-in task-entry mode has a focused check at
`runtime/tests/test_kernel_rule_kvm.py::test_task_entry_versions`. Optional `--tracing` in this file's `--guest-config` entry records native/stubbed ftrace and kprobe hits, registration errors and cleanup outside the held-body expiry window, using 100 calls per tracing phase. Native kprobe hits are the positive control; a stubbed-entry rejection is reported rather than asserted as desired behavior. Prepare the
existing `kernel_rule_fixture.c` module against the supplied PLT image, and
compile `kernel_rule_check.c` with pthreads and the normal link libraries.
Compile `kernel_rule_plt_versions.bpf.c` twice with `L6_PLT_BIAS=94` and `194`
as `body-101.o` and `body-201.o`. Set `--inputs` in that entry to the directory containing these
objects, `controller` and `fixture.ko`. The check requires four different thread
IDs, a million checked calls per thread, repeated rule updates at user-return
boundaries, and a million default calls each from softirq and a kernel thread.
Post-detach program-ID reclamation is checked; this alone does not establish
safe reclamation while a caller is deliberately held inside a retiring body.


The no-rule cost check is
`runtime/tests/test_kernel_rule_kvm.py::test_task_entry_no_rule_cost`.
Build `kernel_rule_plt_probe.c` as `kernel_rule_fixture.ko` against each image,
using the shared fixture headers, and reuse the same static controller.
Each boot runs a million real null syscalls and a million fork/first-getpid/
exit/wait protocols; function loops call the same source or unrelated probe
entry a million times per sample. The CSV records kernel retired instructions, perf errors and enabled/running
time. Syscall/fork samples sum counters on all online guest CPUs; direct-call
loops count the calling task. The parent remains pinned to one guest CPU. The fork result
includes child exit and parent wait; it is not an isolated clone latency.
Page-table observations walk the actual CR3 and count leaf mappings without
installing or splitting any mapping. They do not count allocated page-table
pages. The fixture reports task/mm layout and existing private binding
allocation separately. Inputs are supplied through the same `--inputs` argument.
The no-rule branch runs before BTF parsing so the compared parents do not
retain route-dependent BTF heaps. The cost-only branch re-execs with
`ADDR_NO_RANDOMIZE`, preserving other personality flags. `process.csv` and
process maps record the parent layout before and after fork measurement;
`counter-cpus.csv` records counter coverage. Perf FDs add common child FD
references, and postinterval deferred cleanup is outside instruction totals.
The paired boot order and image preparation belong to the PLT experiment's
config and raw results, rather than to a second test runner.


`runtime/tests/test_kernel_rule_kvm.py::test_task_entry_dispatch_cost` uses
`--route stock|current|plt` in the file's configuration entry and the same prepared input directory
interface. Build `kernel_rule_plt_probe.c` against each image, reuse one
controller, and compile `kernel_rule_plt_versions.bpf.c` with biases 11 through
25 as `body-18.o` through `body-32.o`. Version counts include the original body.
Parked single-thread processes keep 1/3/15 different scopes alive; serial
first resolution fixes the emitted comparison order. The controller measures
unselected, first-selected and last-selected calls, an unrelated entry, and
direct entry links to the exact same BPF FDs. Each cell has eight million-call
samples. It records entry/stub bytes, memory leaf observations, and 32 switch
and rollback round trips per version count. Settlement includes checked IPC
acknowledgements and is distinct from the update round trip. Immediate default
snapshots can precede final stub retirement. Module unload is observed with a
bounded wait and final diagnostics; the scalar control does not establish
general Linux workload speed or deliberately held in-flight retirement.


The same entry-version function check accepts the held-caller inputs via
`--held` in the file's configuration entry. Prepare `body-hold.o` from
`kernel_rule_plt_versions.bpf.c` with `L6_PLT_HOLD`, plus `body-18.o` and
the common probe/controller. It uses five guest CPUs: four held verified
callers and one controller. The component-owned state map is read through
the normal BPF lookup syscall; Linux's per-thread comm interface releases
the bounded polls. Its 64 rounds separate in-link switch/rollback from
held graph retirement, retain ID timelines, and capture unpatched/stubbed
ftrace controls and interrupted BPF caller stacks. The examples below use
already-prepared inputs and an existing compatible image. Put these entries
in `prepared-cases.json`, using the test-file keys consumed by the parsers:

```json
{
  "runtime/tests/test_kernel_rule_kvm.py": [
    "--inputs", "/path/to/prepared/retire", "--held"
  ],
  "runtime/tests/test_image_canary_kvm.py": [
    "--file-inputs", "/path/to/prepared/file",
    "--inputs", "/path/to/prepared/function-inputs",
    "--btf", "/path/to/prepared/aot.vmlinux"
  ]
}
```

```sh
python -m pytest --guest-config prepared-cases.json \
  --guest --kernel-image="$IMAGE" --guest-results="$OUTPUT" \
  -q runtime/tests/test_kernel_rule_kvm.py::test_task_entry_versions
```

The existing AOT container function check also accepts
`--file-inputs` in its file's configuration entry, pointing to the common controller/probe inputs.
This branch reuses the original normally verified `ovl_fsync` errno body
and tests the existing operations-only rule: parent task ID plus actual
file-object hash, with the task token remaining zero. Seven cases each
run three million-call samples; retained and inherited descriptors keep
their captured selection, fresh other-process/after-detach opens default,
and BPF identities return to baseline. This is process-at-open/file-object
selection, not a pathname or per-call process predicate. The PoC analysis
records the five-boot results and memory cost.

```sh
python -m pytest --guest-config prepared-cases.json \
  --guest --kernel-image="$IMAGE" --guest-results="$OUTPUT" \
  -q runtime/tests/test_image_canary_kvm.py::test_per_scope_versions_on_aot_image
```

The same committed experiment runner supports `--case dispatch` with
`--paired-inputs` for an earlier prepared PLT image. `prepare_dispatch` reuses
the admitted constant-return bodies in both input sets; each boot executes
the existing 2/4/16-version matrix with eight million-call trials per cell.
`collect` subtracts same-boot same-body controls and reports the median/range
of boot medians. `inspect_stubs` sends captured bytes to the system objdump
and records task-context path counts in the existing `stubs.csv`. Its
512-byte probe covers the measured 511-byte sixteen-version tree.

The same task-entry function check has a composite mode through
`--composites` in its file's configuration entry, prepared by the dated runner's
`prepare_composites` step. It keeps two disjoint body choices active on four
threads, forms their combined scope, records both entry/stub snapshots, then
alternates selection and rollback under load. Each thread checks one million
pairs of calls before the live phase. Introducing a different body is a
separate phase. `--case composites` selects this mode; its reference route
records code changes without requiring reuse.

The PLT continuation worker measurement enables `CONFIG_IO_URING`,
`CONFIG_KPROBES` and `CONFIG_KPROBE_EVENTS` in the same small image. It adds
no production worker policy. `kernel_rule_plt_workers.h` counts native,
selected and other results from deferred fput, inline io_uring, SQPOLL,
io-wq, and normal/local io_uring task_work. Five phases include workers
created by a selected task and those same workers retained across detach.
Each context executes one million calls inside a callback/request; this
is not one million separate requests. Non-default deferred results are
recorded as limits rather than rejected by the test. PF_IO_WORKER and
PF_USER_WORKER bits are recorded separately; a combined flag observation
does not establish a USER_WORKER-only path. Hardware instruction counters
cover the timed loop and surrounding counter reads, not a pure stub delta.

The committed experiment runner reuses the existing AOT builder and KVM
function check; its external module uses `runtime/tests/Kbuild` with a
separate Kbuild output directory. Run its `build`, `prepare`, then `boots`
steps with the full-test Python environment:

```sh
python archive/experiments/plt-poc/2026-11-04/run.py build
python archive/experiments/plt-poc/2026-11-04/run.py prepare
python archive/experiments/plt-poc/2026-11-04/run.py boots
```

The request-aware PLT variant uses `run.py` with `--case requests` and
`--paired-inputs /workspaces/plt-inputs/worker-baseline`. After its `build`
and `prepare` steps, `prepare_version` compiles the committed
`image_canary_version.c` through the existing BTF/census/codegen path.
`boots` reuses the container function check with prepared inputs. It compares
five no-rule baseline boots with five candidate boots, alternating their
order. Each candidate performs twelve million FSYNC requests in 64-entry
batches, including four threads, another process with the inherited FD,
rollback and detach. The rule compares the native SQE initializer's TGID, the
process descriptor key (with the native fixed-file marker), and request-ID
parity. Native `f_op` and its method stay unchanged.
Sequential cases count kernel instructions on all guest CPUs; concurrent
thread stress records correctness and elapsed time without overlapping PMU
windows. These are full request protocols, not isolated selector costs.
The key denotes a descriptor slot, not a persistent inode or pathname;
fixed-file indices need a ring identity to distinguish different tables.
File lookups performed inside an opcode, SQPOLL's unobserved producer, and
queued work outside the native request remain limits. No worker-context
filter or production validation is added. The runner's `collect` step writes
medians and ranges into the existing experiment CSV, preserving earlier cohorts.

The additional paired callback and record-reader fixture modes are defined in
[runtime/tests/test_unused_arguments_kvm.py](../runtime/tests/test_unused_arguments_kvm.py)
and the matching argument/result tests. Use their current environment-variable
consumers and committed experiment configuration when preparing a replay.
Historical per-mode load/refusal counts remain in the experiment analyses and
Git history.

The existing `native_set/test_compiler_imports.cpp` fixture also checks that
ordinary unreachable pointer-return paths acquire a null return while live
returns and terminal KOperation branches stay intact. Its focused queued
entry is `kops-unreachable-exit-controls`; the existing packaging test still
runs the same fixture. This adds no pytest node.

The focused KOperation register adapter control is `kops-register-observations`
in `verifier/tools/componentizer/effects/kops.mk`. It uses the existing
KVM operation observer to compare processor MOVs with the pinned kprog C
width/slice macros, covering every GPR, aliases, partial SP writes and legal
high-byte tasks. Independent processes split the forms because the upstream
native wrapper uses one process-local stack marker. Its bounded observations
complement the universal numeric-frame laws; they do not establish a native
entry certificate, memory authority or a whole-definition verdict.
`KOPS_REGISTER_STACK_ALIASES=1` selects the additional entry representation:
native LEAs seed registers from the actual SP, while the C adapter receives
the matching private-arena pointers and STACK tags. This exercises numeric
materialization and tag dropping on partial writes without a guessed base.
`KOPS_REGISTER_DISPATCH=1` sends the same operand matrix through the complete
MOV dispatcher, including full-width provenance copies and SP rebinding;
it also seeds and observes the adapter's six arithmetic flags and XMM0.
`KOPS_REGISTER_BPF=1` compiles that same shared body as normal socket BPF
programs for all 144 constant operand tuples and compares their map output
with the processor as well. Source shards compile in parallel. All programs
load once and reuse one map before four forked workers run their distinct
map keys with the observed native SP supplied explicitly. The prior model
with arbitrary map-supplied operands remains refused by the ordinary verifier;
this finite matrix does not establish its admission. Fixed fresh fixture
values and the supplied coordinate do not establish a production entry or
memory-authority certificate.
`kops-oracle-observations KOPS_ORACLE_SOURCES="..."` compiles existing upstream
C oracle sources in parallel and executes them concurrently in the same
observation guest, retaining each build command, output and exit status.

## Test framework cleanup, 2026-11-19

[The execution record](../tests/framework-results.csv) keeps before/after
collection and actual host results, including failed attempts. Before cleanup,
root pytest selected 234 host items (200 passed, 6 failed, 28 skipped; 4 passing
subtests were additional). The separate LLVM entry ran 56 specifications
(45 passed, 8 failed, 3 unsupported). Standalone verifier discovery additionally
had an import error. These are separate populations, not one passing total.

The tracked Python test-file inventory (`test_*.py` or `test.py`) changes from
296 at `c1828424b0` to 298, with archive files changing from 34 to 36; this
includes retained historical code and is distinct from collected item counts.
Live LLVM specifications change from 56 to 61: one retired specification is
archived and six standalone CLI controls join the common adapter.

The first shared collection selected 327 host items and deselected 297 guest items.
Its 37 standalone verifier items retain their existing exclusion from the
product host-test budget; the product population is 290. Six standalone CLI
controls require prepared inputs and are explicit skips when those inputs
are absent. A targeted standalone run passed 31 of 31 Python controls.
The original six host failures and six retained compiler failures passed
their focused reruns. Source control and the old runtime context-publication
hook were intentionally disconnected in earlier commits; their obsolete
expectations and former code are retained under `archive/tests/` with pointers.

In that full run, the enum prototype negative case failed: the frozen
compiler imports `evaluate` after the caller changes enum signedness.
`unit_types.h` returns true for equal decoded source-function names before
comparing source types, introduced by `8f4742bd1d` on November 12. The test's
negative assertions remain intact. This is a visible frozen implementation
limitation, not a passing type check. Full shared host confirmation finished: 289 passed, 1 failed, 37 skipped in
378.37 seconds. JUnit additionally retains four passing subtests (331 records).
The one failure is the enum case above; 37 skips retain their actual missing
input/tool reasons.

After the later shared-tool controls, collection selects 331 host items
(294 product plus 37 standalone) and deselects 297 guest items. This is
collection, not a new full passing result. Existing receipt/resume control
passes after the live-module move (one node, 0.35 s); the shared wait/build
and live-window entry controls pass (two nodes, 1.38 s) with actual subprocess
execution mocked. They build no image and start no guest. Legacy test guides
now use the shared entry; old dual-image instructions and the frame oracle
whose runner was removed remain with their source in `archive/tests/`.

Under the maintainer's November 19 08:28 no-rebuild instruction, image,
export, config, Native and boot builds and rung switches do not execute.
Image-building guest cases remain historical test definitions, not scheduled
work. The isolation image has departed; restoration and its nineteen reader
requests are closed without execution. The installed minimal compiled image
and network Native are different configurations and cannot replace that
pair. Compatible existing-image controls and retained raw can be used with
their actual image labels. No restored-image identity or missing isolation
measurement is represented as a pending rebuild.

### Enum control boundary, November 19 follow-up

The old failing production-import negative is preserved verbatim with its
fixture and specification in `archive/tests/enum-import/`. Its live control
is now `verifier/test_btf_c_enums.py`, through the same pytest format adapter.
It tests eight emitted enum formats and the matching production import, then
uses the existing full source-type comparator in a disconnected standalone
reader for all five negative graphs. Production import outcomes are recorded
separately: all five incompatible same-name imports still succeed on the
frozen compiler. That limitation remains; no kernel/compiler source or
admission behavior changed, and passing the standalone control does not
establish production rejection or kernel execution.

Focused control passes in 6.17 seconds; a 1.90-second retained-output replay
keeps `enum-retained/results.json` and fixtures under the raw test folder.
The previous full run's one failure remains historical evidence. This moves
one existing item from product to standalone scope, not a new host item;
full confirmation follows the cleanup batch.

### Budget accounting correction, November 19

Collection remains 331 host items. CORE's recorded budget accounting is
300 shared pytest/LLVM-format integration items plus 31 standalone Python
items collected from `verifier/`. The seven format controls whose payload
lives under `verifier/` count in the 300 integration items. Earlier notes
subtracting all 38 verifier-payload controls understated that budget count.
This correction changes no collection, test body, result, exception or
maintainer limit; later controls extend existing items rather than add nodes.

The subsequent result-I/O batch passes its affected 30-item host subset in
1.76 seconds. It covers the 27 measurement items and three component host
controls, with guest callbacks mocked. Input adapters retain byte/text/JSON
and gzip behavior; the result display uses saved attempt-local observations,
and legacy source/image identity stays unrecorded. Five more CSV callers
match the twenty-arm table independently reduced from original retained raw.
The later pagination-retention control also passes (one existing item,
1.55 seconds): shorter and changed extracts retain prior tables intact.
Raw evidence and revision-specific results are in
`results/test-framework-cleanup-20261119/` and `tests/framework-results.csv`.
The full-root result above remains historical; USECASE ran only these
affected subsets, and the full confirmation stays with the test owner.
After moving the shared CSV/compressed writers into `tools.common`, final
confirmation of that affected subset passes 30/30 in 1.97 seconds
(`6e9250fa09`, `final-host-io.log/xml`). Independent-process imports verify
that library consumers do not depend on another report setting a search
path. The same run covers repository roles in the rendered table and CSV,
gzip policy differences and retained replacement pages. Twenty original
metric documents also match eight compressed adapters; the nine CSV
callers match the real twenty-arm reduction. These are host data-I/O
checks; no additional kernel execution or full-root pass is claimed.
The subsequent streaming JSON-lines class also passes the affected 30-item
subset in 1.93 seconds (`4858f6f230`, `after-json-lines-subset.log/xml`).
The same existing I/O item covers projections, false records, duplicate-first
stream ordering, `Pending` causes and completed-baseline joins. An initial
concurrent launcher import failure is retained and was fixed by KOPS before
the passing run. No collected item or guest was added.
The later format-policy batch passes the same 30-item affected subset in
1.89 seconds (`final-io-policies.log/xml`). Six private I/O assertion methods
now live in `tools/eval/test_measure_io.py`; their original move preserved
all bodies, while the 27 public measurement nodes stay in `test_measure.py`.
The support module collects no separate tests. The committed two-module
run passes 27/27 in 1.87 seconds; root collection stays 331/628 (297 guest
deselected), 1.50 seconds. CSV extra-field, buffered-publication, row-size and
gzip decoding policies are checked with their original failure effects.
Observer symbolization is additionally checked by replaying both original
fork captures through the shared driver without a guest or current ELF.
The import follow-up (`276e977384`) fixes the bare `scope_interval` import
omitted from the earlier consumer list. The same existing item now launches
nine separate processes, preventing earlier imports from seeding later
search paths, and passes in 2.26 seconds (`interval-independent-import.log/xml`).
This adds no collected item and changes no full-root result.
The later report-stream batch runs all 27 measurement items and all 13
existing component-census controls: 40 passed in 8.34 seconds
(`report-streams-final.log/xml`). Earlier 30-item commands selected only
three of those component controls. This subset includes existing host C/LLVM
fixtures and mocked guest transports, without new kernel units or images.
Private support assertions exercise complete synthetic report entry points,
saved publication prefixes, recovery errors and sorted observation shards;
they add zero collected items. Four retained observer JSON-lines streams
also decode identically, separately from the synthetic compiler inventories.
The full-root result remains historical.
After the tier-pagination and archive-file-object follow-up, all 27
measurement items pass in 2.27 seconds (`tier-archive-final-module.log/xml`),
and the existing archive-resume item passes in 1.56 seconds. Controls retain
4,000-row pages, partial-file errors, independent option/completeness fields,
unchanged compact payload bytes and buffer lifetime. An isolated import
outside the checkout also passes after the archive reader's path repair.
These remain host controls with zero new collected items.
The existing measurement I/O item also exercises the shared CSV batcher:
module readiness validates all rows before publishing, while dependency
reports retain pages finished before a later row error. Its controls keep
both original byte thresholds, equality at the boundary, empty-input
behavior and oversized-file failure effects. These use temporary data only.
Queue 1007 passes this existing item in 2.94 seconds on `24ccb501ae`, using
16 workers and a 4 GiB limit; raw is recorded in `experiments/testclean/results.csv`.
Execution callbacks are mocked; no build, guest or new collected item is involved.
The same existing item passes in 2.89 seconds on `719bb42543` (queue 1008)
after eighteen retained-report binary JSON reads reuse the common decoder.
Its decoding/error and published-prefix controls remain host evidence;
they do not execute every report branch or add a collected item.
For the remaining observation CSV writers (`ed2d5818e3`), queue 1009 passes
the existing I/O item in 2.95 seconds and rederives both retained L8/L8b CSVs
byte-for-byte (14 historical rows). Queue 1010 on `a08bfa6b8b` confirms the
parallel, run-scoped extraction recipe; the host item needs no repeat after
that recipe-only repair. Raw paths and the initial sequential control are
retained in `experiments/testclean/results.csv`. No guest or build runs.
The diagnostic-only follow-up `b9209fed9a` names current Python helper
keywords instead of retired environment selectors. Queue1011imports and
collects the19changed files:34guest items in4.58seconds,0executed. Skip
conditions and dispatch stay unchanged; this adds no argument routing or
collected item and establishes no helper/guest execution result.
The existing build-entry item also checks explicit component contract
recipes through Python, the image CLI and the source JSON configuration.
It intercepts compiler, codegen and scope-tool execution, checking both
default packaging and explicit recipe command/scoped-record forwarding.
Only synthetic configuration files and command logs are written; no
compiler product, image, library or guest is created by that control.
Queue1012passes the existing item in11.61seconds on `36c9a550fc`, with
16workers/4GiB. This validates configuration forwarding only; actual
compiler-output equivalence and guest behavior are unexecuted here.
The existing measurement I/O item also checks the historical matrix's child
environment handling: concurrent detached/supervised launches, interrupted
launches, recipe and census command adapters and the existing worker logger.
Subprocesses and scratch sampling are intercepted. These controls preserve
the parent's temporary-directory setting without creating a source snapshot,
compiler product or guest; they do not execute the historical matrix.
Queue1013passes that existing item in3.11seconds on `5121d25a16` with
16workers/4GiB. The check adds no public item or source snapshot and
establishes no compiler-matrix or guest result.
Remaining AOT report/export CSV writers reuse the existing stream serializer,
retaining extra-field handling, empty-row behavior, gzip stream ownership
and header-before-row ordering. The experiment's `--report-csv-rows` control
replays saved verdict JSON through the existing census summarizer and compares
`entries.csv` byte-for-byte with an independent original-dialect rendering.
It reads no image and starts no compiler or guest. Other collector branches
retain their existing controls; this does not execute every report path.
Queue1014on `1eb4af1b80` passes the existing I/O item in3.04seconds
(16workers/4GiB) and byte-reproduces2016historical verdict rows from job867,
kernel035a7de118. The control receipt records zero new loads/compiler calls;
this establishes CSV compatibility, not a new verifier or kernel result.
Raw locations and the unchanged historical scope are in the testclean report.
Queue1015on `dcc3076207` passes the existing I/O item in4.05seconds and
imports the three runtime builder modules with their guest cases deselected.
Their journals now reuse `run_logged` with the original schema and failure
ordering. No new item or compiler/guest execution is involved.

## Safe call boundary

### Check the kernel and library together

Use a kernel image built from the revision under test and the matching
component library. Record the image's build revision separately. Running
`git rev-parse HEAD:kernel` reports the checkout's pin, which can differ
from the kernel in a prebuilt image.

At `45bade7767`, the pin `b3793db081bb` includes kernel PRs #1–10.
They cover safe admission, blocking calls, write grants, argument and
buffer contracts, inherited RCU and lock ownership, native references,
external call permissions and BTF structure bounds. The kernel branch
also merged [pointer requirements](https://github.com/eunomia-bpf/ebpfos-linux/pull/11)
and [native mutex pairing](https://github.com/eunomia-bpf/ebpfos-linux/pull/12)
by `5a4c326cda99`. Neither change is in that pin.

With the [host dependencies](../CONTRIBUTING.md#test-your-change) and
KVM available, set `IMAGE` to the absolute path of the existing kernel
image. From the repository root, run the focused guest check.

```sh
OUT=$(mktemp -d /tmp/ebpfos-boundary.XXXXXXXX)
python3 -m pytest -q -p no:tools.eval.function_receipts --guest \
  --kernel-image "$IMAGE" --basetemp "$OUT/work" --guest-results "$OUT/results" \
  runtime/tests/test_safety_policy_kvm.py::test_safe_component_boundary
```

Inspect `$OUT/results/safe-boundary/calls/`. The test checks that
`nested.err.gz` names both calls to the unlisted member and
`refused-list.gz` contains an empty list. It explicitly retries that
component with `livepatch` and rolls it back. A separate `safe` publication
uses a registered target. In `registered.gz` both entries must report
`verified`. The rollback ID must match the publication and the two system
calls must return their original values again.

### Check the proof assumptions

Run the same proof build as [formal CI](../.github/workflows/formal.yml)
from the repository root.

```sh
(cd formal && lake build --wfail)
```

[`SafeCalls.lean`](../formal/Instances/EBPFOS/SafeCalls.lean) checks a
two-function program whose context check succeeds. Keeping the program
fixed, the boundary admits the call exactly when its local callee is
`verified`. Other examples cover a hidden blocking effect, a denied
registration despite a matching primitive name, and the native ABI
requirement for indirect calls.

The [proof premises](../formal/Instances/EBPFOS/README.md#static-premises-and-their-checks)
include complete resolution of the call targets. To check what a particular
kernel actually accepts, run the guest tests against that kernel and keep
the verifier log with the image revision.

## Component latency comparison

Run the same diagnostic twice on the same host with matching guest settings.
Keep the first output directory when replacing the kernel or component build.
Give each run a fresh output path. Use `--prepare-only` with the same
arguments as the planned run. It checks the output path and compares the
planned settings with the baseline before compiling the driver and fixture.
It leaves the output path free and does not boot a guest. If one image run
has several baselines, their recorded CPUs must agree before preparation.
The new guest's CPU is checked against them after the boot.

```sh
python3 -m tools.eval.pr_latency --image "$IMAGE" --output "$BASE" --prepare-only
python3 -m tools.jobs submit --kvm --task latency -- python3 -m tools.eval.pr_latency --image "$IMAGE" --output "$BASE"
python3 -m tools.eval.pr_latency --image "$IMAGE" --output "$NEW" --baseline "$BASE" --prepare-only
python3 -m tools.jobs submit --kvm --task latency -- python3 -m tools.eval.pr_latency --image "$IMAGE" --output "$NEW" --baseline "$BASE"
```

When the build records are available, append
`--kernel-revision "$KERNEL_COMMIT" --library-revision "$LIBRARY_COMMIT"`
to each image run. Both options are independent. They record the supplied
source revisions in `run.json`, `summary.json` and the Markdown report.
The checkout revision identifies the benchmark source. The command cannot
infer the build revisions from a reused image path or a shared library.
Replay uses the recorded values and accepts older runs without them.

For repeated measurements, keep a separate directory for each boot. Pair
the first baseline with the first candidate and the second with the second
to see whether both comparisons changed in the same direction.

```sh
python3 -m tools.eval.pr_latency --baseline "$BASE1" --replay "$NEW1" \
    --baseline "$BASE2" --replay "$NEW2"
```

Each pair gets its own table. A single baseline applies to all candidates,
and a single candidate can be compared with several baselines. This also
works with one live `--image` run. If both options repeat, their counts
must match. Without a baseline, each `--replay` gets a separate report.

Add `--paired-summary` to the repeated replay above to append the median,
minimum and maximum percentage change for each metric. Each pair contributes
one change computed from its two boot medians. For example, changes of +20%
and −20% give a median change of 0%. Supply at least two pairs. Use each
boot once. The summary rejects links to the same timing file and copies
that record the same original guest export directory. For runs without
an export receipt, only the timing file identity can be checked. Equal
measurements from separate boots are valid.
Guest settings must match across the full set. Within each side, the recorded
source revisions and kernel version must also agree.

The paired report also divides each boot's active getpid median by its
ordinary getpid median, then compares those ratios within each pair.
If both times double, the ratio change is zero. Read the absolute timings
alongside the ratio to see slowdowns shared by both paths. Pair numbers
match the comparison headings. The last observed host CPU for vCPU 0
comes from the recorded sample order and appears as `unavailable` if
there was no observation. It cannot identify where a timed round ran.
All pairs contribute regardless of placement.
The individual tables remain available to inspect outliers.

To reproduce the table after replacing the image, keep both run directories
and run the following command. It prints Markdown without starting a guest
or changing either directory.

```sh
python3 -m tools.eval.pr_latency --replay "$NEW" --baseline "$BASE"
```

With a baseline, the default headings match the PR template. When comparing two revisions
on the same branch, add `--labels parent candidate` to the comparison.
This changes only the column names and their references in the report.
Pass the same labels on replay to reproduce the named table. For example,

```sh
python3 -m tools.eval.pr_latency --replay "$NEW" --baseline "$BASE" --labels parent candidate
```

Both live and replay comparisons read `run.json` and the compressed guest
files in `latency/`. They recompute medians from the recorded rounds and
warmups, ignoring cached summaries. The guest settings and CPU must match.
Omit `--baseline` to see a single `Recorded run` column. For example, to
inspect the candidate alone, run

```sh
python3 -m tools.eval.pr_latency --replay "$NEW"
```

The report includes the guest CPU and recorded sampling settings. Each
column keeps its own benchmark source revision separate from the kernel
and library build revisions. Older runs can omit settings. Replay never
fills them in from the current checkout.

Each new run saves `latency-placement.json.gz`. At each memory poll the
host records the last CPU reported for each visible vCPU thread, its
thread ID and the monotonic timestamp. The report lists the host CPUs
observed for vCPU 0 over the whole boot. Polls can miss migrations and
cannot locate individual rounds. Placement may differ across runs.
If thread names are unavailable or unrecognized, the report shows
`unavailable` for that boot.

Copy `benchmark.md` into the PR. Positive deltas mean slower. The guest
pins its thread to vCPU 0, alternates the two load orders, and records two
warmups and ten measured rounds in `latency/times.csv.gz`. Each cell is
the median of the ten measured values. Each getpid sample covers 200,000
syscalls, before and during publication of an unrelated diagnostic pair.
Timing measures changes in latency. A zero change in code on the ordinary
path also needs review of the production diff.

Load timing includes target resolution and verification inside the component
load API. Opening the object and checking both verified program descriptors
are outside the timed interval. Publication creates one safe cgroup link for both
entries. Rollback detaches that link. Both syscall results must change and
then return to their original values. The two observations check the outcome
of each transaction without measuring concurrent visibility.
