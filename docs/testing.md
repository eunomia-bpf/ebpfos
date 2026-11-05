# Tests

Install `requirements-test.txt` in the Python environment used by Make. The
host needs LLVM/Clang 18 and its AST development headers (`libclang-18-dev`), FileCheck 18, a C compiler, libelf and zlib development
headers, and pahole with BTF global-variable support (the retained environment uses 1.31). Shared pytest setup builds its compiler tools and PIC
libbpf from this checkout under `/var/tmp/orgt-test-tools/`; compiler dependency
files let later runs reuse unchanged tools.

```
make test
make kvm-test KERNEL_IMAGE=/path/to/bzImage
```

Set `PYTHON=/path/to/venv/bin/python` to use a virtual environment. Python tests
are discovered by `pytest.ini`. LLVM pass tests use lit and FileCheck under
`tests/compiler/`. To select a host case, use `python -m pytest PATH -k NAME`.

The retained component-epoch compatibility checks use prepared current and
pre-epoch libraries plus native descriptor objects. Set
`RT_COMPONENT_EPOCH_INPUTS=/workspaces/TEST-inputs/testcut-epoch-host` for the
rebuilt inputs documented in the [cleanup follow-up](../experiments/testclean/applied/analysis.md#epoch-input-recovery-november-3).
This host-only bundle does not contain the module, image or guest rootfs needed
by the separate epoch KVM checks.


Compiler helper cases are registered in `tests/compiler/cases.json` and run only
by lit. Each lit case runs the helper's IR, ELF or native assertions and checks
its completion with FileCheck. Shared fixtures build current compiler tools
with LLVM 18, the kernel's libbpf headers and PIC libbpf. `LIT_JOBS` defaults to
two to bound memory use. Historical comparisons require the original compiler
and input; lit reports those cases as unsupported until supplied. Set
`COMPILER_TEST_CONFIG=/path/to/compiler-inputs.json` to a JSON mapping from
helper path to its complete argument list. Temporary `--out`/`--work` options
are supplied if omitted. The current compiler is never used as a substitute
for an archived baseline.

`make kvm-test` needs `/dev/kvm`, QEMU, cpio and a static BusyBox. It reads an
existing kernel image and writes serial output and results under
`results/$(RUN_ID)/`. The default cases cover BusyBox, guest lifecycle, BPF load/run and
rejection, and the upstream may_goto probes. A completed serial result is
required; a QEMU exit by itself is not a test result. The runner shuts down
guests that halt without turning off their virtual machine.

Tests of prepared compiler outputs need their original inputs. Supply one
JSON mapping from test directory to its argument list using
`make kvm-test GUEST_CONFIG=/path/to/cases.json`. For example:

```json
{
  "tests/arena-pointer-storage": ["--operation", "/workspaces/prepared/operation.bin"]
}
```

The selected case receives `--out` under the shared result directory. Other
prepared cases retain their existing named options (`--build`, `--canonical`,
`--btf`, `--types-plugin`, and so on); supply those inputs in the same JSON.
Protocol-loop and type-authority controls under `tools/componentizer/tests/`
use the same configuration, with keys matching their test directories.
An omitted prepared case is reported as skipped. These cases neither replace
nor rebuild the kernel image automatically.

Host tests and mocks are diagnostics. Kernel execution evidence comes from
real KVM tests, with each run appended to the lane CSV and a milestone analysis when the
milestone finishes, as required by [AGENTS.md](../AGENTS.md).

The argument-derived return ABI is checked by
`runtime/tests/test_readonly_result_kvm.py::test_argument_results`. It executes
borrowed, forwarded, nullable and native stack-argument results, and rejects
wrong origins and offsets, escaped stack storage, read-only writes and invalid
bounds. It uses the same prepared Native ABI backend as the argument checks
(`EBPFOS_UNUSED_ARGUMENT_CODEGEN`).

The Boolean result check in test_readonly_result_kvm.py::test_boolean_results
uses the same backend input. It preserves the verifier's zero-or-one requirement
and executes both valid Boolean values.

The mandatory callback-input check in
runtime/tests/test_unused_arguments_kvm.py::test_required_callback_arguments
uses paired production backends (EBPFOS_UNUSED_ARGUMENT_CODEGEN and
EBPFOS_CALLBACK_BASELINE_CODEGEN). It checks the derived non-NULL requirement
at a direct BPF call, while retaining optional NULL callbacks and rejecting
NULL or data-pointer values at a mandatory callback interface. It is load-only;
Native target effects and replacement publication remain separate obligations.

The callback-owner check in
runtime/tests/test_unused_arguments_kvm.py::test_callback_owner_arguments
uses paired production backends and matching Native BTF
(EBPFOS_UNUSED_ARGUMENT_BTF). It checks typed non-NULL and nullable owners,
retains explicit roles and source NULL guards, and rejects data-pointer
casts and scalar owners. Twelve Native-entry loads distinguish target
diagnostic progress from the retained image's EOPNOTSUPP load refusal.
Four compiled-call controls establish that literal NULL remains valid while
a scalar address is rejected. The accepted literal-NULL compiled caller is
then executed through BPF_PROG_TEST_RUN; the default fixture returns zero.
Refused objects remain load-only; Native target execution and publication are
separate checks.

EBPFOS_CALLBACK_OPTIONAL_OWNER checks nullable owners skipped by an independent
early return. Its volatile BSS selector exercises both paths: zero returns
zero through the NULL guard; nonzero returns 17 before the guarded access.

With EBPFOS_CALLBACK_OPTIONAL_OWNER, EBPFOS_CALLBACK_INPUT adds guarded
pointer-bearing callback data-argument contracts; scalar-only buffers keep
their ABI. It runs 16 Native-entry and 14 compiled-caller load controls. Explicit untrusted inputs,
scalar addresses, NULL data and incompatible callback prototypes remain
negative. Current-task callers clear the typed input boundary. The paired
EBPFOS_CALLBACK_NAMESPACE=before/after check compiles with the kernel's unsigned
plain-char ABI and distinguishes the preceding BTF-identity refusal from the
complete-object layout check. Equal record names or sizes cannot substitute
for member layout, qualifiers and nominal pointer targets. The two valid
current-task callers load after the repair; scalar, NULL-data and incompatible
callback inputs remain rejected. Data callers remain load-only; component
publication and Native target execution are separate checks. Only the preceding
NULL/early-return fixture executes.

EBPFOS_CALLBACK_JOIN extends the same paired check with callback PHI joins
under the source's original NULL guards. Use the optional-owner and data-input
modes with EBPFOS_CALLBACK_NAMESPACE=after on the matching callback-data kernel.
Its 30 controls retain the 16 Native-entry regressions and check four joined
owner callers plus ten callers forwarding data to joined callbacks. The
accepted NULL/early-return owner fixture executes; new data callers remain
load-only. Scalar, NULL-data and incompatible callback inputs remain negative.

## Function checks

Current operator priority is compiled-body loading and AOT boot matching, rung 1
first, then rung 2 and upward. Reuse the active owner run for each rung. TEST also
keeps runtime, replacement and scoped-version checks current when their code
changes; TESTCUT owns host-unit cleanup. Check A ends after the
production compile/load/export commands. Check B runs the existing production
AOT builder and then compares that rung's native/AOT workloads. Its result no
longer determines check A's result. The source recipes use the UNITS compiler
and `/var/tmp/ebpfos-source-cache`; completed source products are retained.

For rung 1, select each check through the existing marker and Make target:

```sh
PYTEST_ADDOPTS='-m function_check -k "rung_source_compiles_and_loads and 1"' \
make kvm-test GUEST_CONFIG=/workspaces/TEST-inputs/guest-cases.json
PYTEST_ADDOPTS='-m function_check -k "rung_aot_boot_matches_native and 1"' \
make kvm-test GUEST_CONFIG=/workspaces/TEST-inputs/guest-cases.json
```

Use the prepared Python environment with `PYTHON` when needed. Advance to the
next rung only after both results pass, replacing `1` with that rung number.
The per-rung status and actual errors are in the
[generated function table](function-status.md). Run
`python3 -m tools.eval function-table` to regenerate it from receipts.
The existing pytest runner records marked checks and refreshes this page
automatically; TEST runs checks rather than writing verdicts into Markdown.

The canonical rung 1 case uses the matching Native49 source/oracle and v6
backend for preparation and binding. Its native inputs, final export manifest
and passing AOT #51 image are populated under
`/workspaces/TEST-inputs/rungs/01-minimal/`. Future A and B consume that same
input/output chain. The completed real run matches BusyBox, console and block
output; networking is disabled in this rung
([results and limits](../experiments/testclean/analysis.md)). Coordinate use of
the borrowed `/workspaces/VERIFIER-inputs/build` before a future B link.

The canonical rung 2 case targets the current matched network capture under
`/workspaces/IMAGE-inputs/02-network-current-v6`, using the UNITS-based global-types
profile for Source, census and binding (the v6 downstream tools are unchanged). Future TEST A/B share the output chain
under `/workspaces/TEST-inputs/rungs/02-network/`. The completed owner recipe is
[the rung2 configuration](../experiments/aot/a3d/rung2/config.json): callback-repaired
A and Native42/AOT45 B both pass, including network output and console bytes.
Original raw is retained in `results/rung2-network.tar.gz` at its original member
paths. Rung3's matched-JIT production A and Native36/AOT50 B also pass, including
network, filesystem, block and console comparisons. The canonical TEST rung3
entry now uses that exact retained compiler/preparation/export/build chain.
For an explicit continuation, retain `--out results/rung3-filesystems/full-source`
so existing stage receipts can reuse successful preparation; the passing
recovery used the serial export transport. Original failures and the eviction
interruption remain separate from the completed result. IMAGE owns rung4;
use its existing journal resume rather than starting duplicate Source or export jobs.

The canonical rung4 entry follows IMAGE's durable Source journal resume,
matched export engine and existing image outputs. Its full A/B is pending.
Use the existing owner run and retain
`--out results/rung4-isolation/full-source` for continuation; its Source and
prepared outputs stay under the existing IMAGE workspace build.

The retained KVM check
`runtime/tests/test_section_metadata_kvm.py::test_source_constant_pools_reach_the_image_link`
exports and links the selected source body, retires its compiler scratch, and
compares its constant-table results with native execution. This check guards
the data needed by A and B; it does not establish a completed rung.
Set `SECTION_CENSUS_COMPILER` to the deployed `census-unit` when qualifying
a retained recipe; the existing fixture otherwise builds the current source.

`runtime/tests/test_section_metadata_kvm.py::test_native_provider_assembly_does_not_enter_bpf`
imports a Clang-native function provider without carrying its machine assembly
into BPF, while retaining and assembling a BPF provider's target assembly.
It uses the section recipe's exporter/backend and compiler selection, then
exports, links and compares the imported body with an independent native build.

The existing `runtime/tests/test_aot_jit_kvm.py::test_aot_jit_export` guards
singleton function-address and direct recursive-call relocations, including
bounded execution of its call control. The actual rung source check also
retains its call relocations: successful loading/export can hide an incorrect
call target, as the Native32 recursion failure demonstrated. The retained boot-visible
`do_clear_cpu_cap` case is also checked with the matching Native49 production
exporter: its self-call relocations are correct
([case and raw evidence](../experiments/aot/a3d/rung1/self-reference/analysis.md)).
Check B separately tests whether the complete resulting image boots.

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

```sh
PYTEST_ADDOPTS='-m function_check' \
EBPFOS_LIVEAOT_INPUTS=/workspaces/LIVEAOT-inputs \
EBPFOS_PTVIEW_INPUTS=/workspaces/ptview-inputs \
EBPFOS_PTVIEW_IMAGE=/workspaces/ptview-inputs/bzImage \
make kvm-test PYTHON=/workspaces/.agent-state/full-test/venv/bin/python \
  KERNEL_IMAGE=/workspaces/VERIFIER-inputs/build/arch/x86/boot/bzImage \
  GUEST_CONFIG=/workspaces/TEST-inputs/guest-cases.json
```

The guest configuration maps `tools/aot` to
`["--config", "/workspaces/repository/experiments/testclean/config.json"]`.
Use the original matched native/AOT images and source inputs for each rung;
do not replace a missing rung with another configuration.

| Function | Marked KVM test | What it checks |
|---|---|---|
| Compile per rung (A) | `tools/aot/test_rung.py::test_rung_source_compiles_and_loads` | Runs the production unit compile/cache, preparation and real KVM load/export commands on that rung's current objects. Absent recipes or outputs fail explicitly. AOT boot has its own result. |
| Native call boundary | `tools/componentizer/tests/native_abi/test_stack_link_guest.py::test_stack_link` | Production C/BTF compilation, normal component loads and direct entry publication; native, component and callx argument/result execution, plus load-only invalid-contract controls. Configure `tools/componentizer/tests/native_abi` with the existing `--work`, `--image`, `--kernel-build`, `--codegen`, `--pahole` and `--direct-entry` inputs recorded in the [call-boundary experiment](../experiments/verifier-call-boundary/config.json). Unproved field-only live variadic tails still use trusted execution. |
| Verification | `runtime/tests/test_default_scope_compiler_kvm.py::test_default_scope_compiler` | Production source extraction, lowering and code generation; a rejected untagged program and an accepted tagged program; verified execution equals native execution. Diagnostic-capable kernels also report and require production arm0. This is a finite source-protocol control. |
| AOT boot per rung (B) | `tools/aot/test_rung.py::test_rung_aot_boot_matches_native` | Builds the AOT image from that rung's exported compiled bodies through the existing production builder, then compares its own BusyBox, console, block, network and configured workloads with native. Missing exports or images fail. |
| Full-configuration AOT link | `tools/aot/test_rung.py::test_full_configuration_aot_boot` | Runs the production AOT builder in TEST's prepared Kbuild directory, including linking, objtool, BTF and boot compression, then boots that fresh image and compares BusyBox output with the matched native image. |
| Runtime path | `runtime/tests/test_aot_live_kvm.py::test_source_live_replace[runtime-view]` | Publishes the prepared compiled source bodies in a running native kernel, compares workload output and checks every transaction entry restores. |
| Live replacement and rollback | `runtime/tests/test_aot_live_kvm.py::test_source_live_replace[aot-entry]` and `[aot-view]` | Keeps a source-probe worker active through publication and rollback, inside the selected cgroup for view modes. Entry bytes recorded in each phase prove that this continuing worker sees the original, replacement and restored entries; every returned result and BusyBox/virtio output must match. `[runtime-view]` checks the native-image path. |
| BTF binding publication | `runtime/tests/test_generated_operations_kvm.py::test_generated_operations[constant_results]` | Native BTF storage and compiler-derived caller holders publish through table and function mappings, retain original addresses and code bytes, and roll back. The complete-holder input also publishes every holder of its changed member and records actual verified/trusted verdicts. Set `RT_CONSTANT_RESULT_INPUTS` to the prepared inputs and use their matching kernel interface; [storage setup](../experiments/v-linking/l9/module-storage/analysis.md), [complete-holder setup and limits](../experiments/v-linking/l9/source-cpu-holders/analysis.md). Direct Source entry verification and rollback also run with the production backend default on a matching mapping guest ([PoC](../experiments/v-linking/l9/direct-entry/analysis.md)). The same check includes the private inline allocation holder and compares every prepared member/caller/program copy with its actual text/table publication and rollback ([PoC](../experiments/v-linking/l9/private-inline-holders/analysis.md)). |
| Per-scope versions | `runtime/tests/test_image_canary_kvm.py::test_per_scope_versions_on_aot_image` | Two containers share lower-file pages while selecting different versions of an actual AOT overlay fsync body, continue reading through switch and rollback, and retire their BPF programs, links and maps. The check requires the workload component in the linked AOT entry records. Full-source conversion remains a separate check. The older `test_ptview[views]` remains the Native mapping control. |
| Performance baseline | `tools/aot/test_rung.py::test_native_aot_performance_baseline` | Times the same syscall workload on the matched native/AOT images, retains both times in `timings.csv`, and compares functional output. There is no performance threshold. The existing check honors declared `cycles` and named `aot_images` arms; the default remains one cycle. Recipes may rotate workloads and compare captured console bytes through the same runner. |

Full-rung A preparation/export and B build recipe stages apply the
[repository resource policy](../AGENTS.md) through the existing stage runner's
explicit `minimum_memory=12` option. Completed command receipts are reused
before waiting; actual new heavy stages use the shared memory helper. Other
stage callers retain their existing default behavior.

The retained live controls use different image pairs. For `aot-entry`, set
`EBPFOS_LIVEAOT_CONFIG=/workspaces/TEST-inputs/live-entry-control.json`. For
`runtime-view` and `aot-view`, set
`EBPFOS_LIVEAOT_CONFIG=/workspaces/TEST-inputs/live-scoped-control.json`.
Both use `EBPFOS_LIVEAOT_INPUTS=/workspaces/LIVEAOT-inputs`. The scoped pair
has cgroups enabled; using the entry-only Native2/AOT5 pair fails before
publication because `/sys/fs/cgroup` is unavailable. These existing checks
exercise continuing selected workers, an unselected peer, matching workloads
and rollback. Full-producer acceptance remains a separate function result.

The applied host keep set maps 213 pytest items and 57 lit cases to their
mechanisms in [experiments/testclean/keep.csv](../experiments/testclean/keep.csv).
The October 31 `TESTCLEAN-KEEP` approval was applied on November 3: cases outside
that set and unused test support were deleted, while active uncommitted tests
from other lanes were preserved. This is physical source cleanup, without a
collection filter. Seven direct lit wrappers duplicated pytest discovery; their
unchanged tests now run once through pytest, with the keep entries updated.
Shared-checkout additions must still follow the 300-item
pytest-plus-lit budget in [AGENTS.md](../AGENTS.md). All KVM function checks
and their imported fixtures remain; their actual execution status stays in the
[generated function table](function-status.md). See the
[cleanup results and limits](../experiments/testclean/applied/analysis.md).

The AOT container case uses its own image profile. Run it through the same
marker and Make target with the matched component-AOT image:
The reader override below is rebuilt for the current target-qualified
source-record format and this retained image's original public kernel-rule
header. Mixing the newer writer with the older retained reader makes its
receipt invalid JSON; a current-UAPI build on this older kernel fails
publication. The [matched KVM report](../experiments/testclean/analysis.md#matched-source-record-readers-on-the-retained-scoped-image-november-4)
retains both failures, the compatible build and its passing rerun.

```sh
PYTEST_ADDOPTS='-m function_check -k test_per_scope_versions_on_aot_image' \
EBPFOS_AOTDEMO_INPUTS=/workspaces/AOTDEMO-inputs \
EBPFOS_AOTDEMO_BTF=/workspaces/AOTDEMO-inputs/component-aot-fixed.vmlinux \
EBPFOS_AOTDEMO_LINKER=/workspaces/TEST-inputs/build/source-record-reader/image-link-kernel-matched \
make kvm-test PYTHON=/workspaces/.agent-state/full-test/venv/bin/python \
  KERNEL_IMAGE=/workspaces/AOTDEMO-inputs/component-aot-fixed.bzImage
```

The full-configuration case uses `full_build` in the shared function-check
configuration. TEST prepared its one Kbuild directory from SECTION's saved
build outputs and copied the matching native object, native vmlinux and
compiler flags into `/workspaces/TEST-inputs/full-configuration/`. Subsequent
checks reuse that directory through the existing builder's `--link-only`
option and boot its newly packaged AOT image.

TEST records each run in `/workspaces/.agent-state/full-test/<UTC timestamp>.log`
and its exit status in `<UTC timestamp>.rc`. The latest result of each function
is generated in [function-status.md](function-status.md) from its marked test
receipt, including the tested commit, time, failing case and raw path.
Receipts are under `results/function-checks/`; `measure` outputs supply the
verified shares. Missing receipts and unrecorded metadata remain explicit.
The old agent-state table is a pointer to this page. Focused host checks do not
replace a function's last KVM result. The existing Makefile lock serializes
TEST's function checks, focused checks and full suite. A full suite runs when
a change affects many modules or a schedule item finishes.

The nullable borrowed-result check in runtime/tests/test_readonly_result_kvm.py
executes both NULL and input alternatives and refuses wrong origins, wrong offsets,
conflicting contracts, unchecked NULL uses, read-only writes, out-of-bounds reads
and nullable interior views the verifier cannot yet represent.

The opt-in task-entry mode has a focused check at
`runtime/tests/test_kernel_rule_kvm.py::test_task_entry_versions`. Prepare the
existing `kernel_rule_fixture.c` module against the supplied PLT image, and
compile `kernel_rule_check.c` with pthreads and the normal link libraries.
Compile `kernel_rule_plt_versions.bpf.c` twice with `L6_PLT_BIAS=94` and `194`
as `body-101.o` and `body-201.o`. Point `EBPFOS_KERNEL_RULE_INPUTS` at these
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
allocation separately. Inputs are supplied through `EBPFOS_KERNEL_RULE_INPUTS`.
The no-rule branch runs before BTF parsing so the compared parents do not
retain route-dependent BTF heaps. The cost-only branch re-execs with
`ADDR_NO_RANDOMIZE`, preserving other personality flags. `process.csv` and
process maps record the parent layout before and after fork measurement;
`counter-cpus.csv` records counter coverage. Perf FDs add common child FD
references, and postinterval deferred cleanup is outside instruction totals.
The paired boot order and image preparation belong to the PLT experiment's
config and raw results, rather than to a second test runner.


`runtime/tests/test_kernel_rule_kvm.py::test_task_entry_dispatch_cost` uses
`EBPFOS_PLT_ROUTE=stock|current|plt` and the same prepared input directory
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
`EBPFOS_PLT_HELD=1`. Prepare `body-hold.o` from
`kernel_rule_plt_versions.bpf.c` with `L6_PLT_HOLD`, plus `body-18.o` and
the common probe/controller. It uses five guest CPUs: four held verified
callers and one controller. The component-owned state map is read through
the normal BPF lookup syscall; Linux's per-thread comm interface releases
the bounded polls. Its 64 rounds separate in-link switch/rollback from
held graph retirement, retain ID timelines, and capture unpatched/stubbed
ftrace controls and interrupted BPF caller stacks. For example:

```sh
EBPFOS_KERNEL_RULE_INPUTS=/workspaces/plt-inputs/retire EBPFOS_PLT_HELD=1 \
  python -m pytest --guest --kernel-image="$IMAGE" --guest-results="$OUTPUT" \
  -q runtime/tests/test_kernel_rule_kvm.py::test_task_entry_versions
```

The existing AOT container function check also accepts
`EBPFOS_PLT_FILE_INPUTS` pointing to the common controller/probe inputs.
This branch reuses the original normally verified `ovl_fsync` errno body
and tests the existing operations-only rule: parent task ID plus actual
file-object hash, with the task token remaining zero. Seven cases each
run three million-call samples; retained and inherited descriptors keep
their captured selection, fresh other-process/after-detach opens default,
and BPF identities return to baseline. This is process-at-open/file-object
selection, not a pathname or per-call process predicate. The PoC analysis
records the five-boot results and memory cost.

```sh
EBPFOS_PLT_FILE_INPUTS=/workspaces/plt-inputs/file \
EBPFOS_AOTDEMO_INPUTS=/workspaces/plt-inputs/function-inputs \
EBPFOS_AOTDEMO_BTF=/workspaces/plt-inputs/timing/plt/aot.vmlinux \
  python -m pytest --guest --kernel-image="$IMAGE" --guest-results="$OUTPUT" \
  -q runtime/tests/test_image_canary_kvm.py::test_per_scope_versions_on_aot_image
```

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
python experiments/plt-poc/2026-11-04/run.py build
python experiments/plt-poc/2026-11-04/run.py prepare
python experiments/plt-poc/2026-11-04/run.py boots
```

The request-aware PLT variant uses `run.py` with `--case requests` and
`--paired-inputs /workspaces/plt-inputs/worker-baseline`. After its `build`
and `prepare` steps, `prepare_version` compiles the committed
`image_canary_version.c` through the existing BTF/census/codegen path.
`boots` reuses the container function check with prepared inputs. It compares
five no-rule baseline boots with five candidate boots, alternating their
order. Each candidate performs twelve million FSYNC requests in eight-entry
batches, including four threads, another process with the inherited FD,
rollback and detach. The rule compares origin TGID, the process descriptor key (with the native
fixed-file marker), and request-ID parity. Native `f_op` and its method stay unchanged.
Sequential cases count kernel instructions on all guest CPUs; concurrent
thread stress records correctness and elapsed time without overlapping PMU
windows. These are full request protocols, not isolated selector costs.
File lookups performed inside an opcode, SQPOLL's unobserved producer, and
queued work outside the native request remain limits. No worker-context
filter or production validation is added.

Forwarding-only callback data uses the same source-derived nominal protocol.
EBPFOS_CALLBACK_FORWARD=1 in the existing callback-owner KVM check removes
the independent data read, retains the original task and callback NULL guards,
and offers a typed task, literal NULL, scalar address and incompatible callback.
The descriptor preserves nullable typed data; it adds no instructions and
does not establish callback effects, target sets or component publication.
The existing host harness also checks erased/different/scalar-only formals,
read-only roles and LLVM non-NULL promises without increasing the test count.

Conditional callback/count protocols use the existing required-callback check.
EBPFOS_CALLBACK_COUNT=1 offers 60 paired loads: unsigned 32/64-bit counts,
independent callback/count pairs, multiple counts for one callback, stack
arguments, NULL with zero/nonzero/unknown counts, scalar addresses and malformed
tags. Five zero-count callers also execute 256 inputs each without invoking a
Native callback. The existing host harness covers the source CFG derivation,
including loops, call-path unions, signed/short counts and partial conditions.
The compiler emits checked BTF preconditions only; the verifier partitions
entry states and checks ordinary callers, without inserting runtime branches.

EBPFOS_CALLBACK_DATA_PROTOCOL=1 extends that same count check with exact
pointer-bearing data records forwarded to mandatory/count-checked callback
formals. Set EBPFOS_UNUSED_ARGUMENT_BTF to the matching image BTF. The paired
controls retain explicit untrusted roles, scalar-address and prototype
refusals, and the next NULL-data refusal for forwarding without an access.
Only zero-count controls execute; no Native callback executes.

EBPFOS_CALLBACK_SCALAR_DATA=1 additionally checks complete scalar-only records
in that same required-callback test, with both preceding protocol flags set.
The positive callers use an exact scalar subrecord of the trusted current task;
all bodies use paired production codegens. Zero-count callers execute without
invoking a Native callback. Scalar addresses, explicit roles, wrong prototypes
and nullable forwarding remain negative. This extends the nominal callback
data protocol to complete records independently of pointer-bearing storage.

The existing source-environment record-reader smoke check requires matching
BTF that contains both `anon_inode_getfile` and `try_module_get`; the minimal
callback candidate lacks the latter. Its current adapter executes the actual
C entry emitted by production, preserving instructions and source contracts.
The matched retained Native1 invocation is:

```sh
EBPFOS_RECORD_READER_BTF=/workspaces/nums-inputs/build/runtime-native/native.vmlinux \
PYTEST_ADDOPTS='-m guest -k test_record_reader_environment_path' \
make kvm-test PYTHON=/workspaces/.agent-state/full-test/venv/bin/python \
  KERNEL_IMAGE=/workspaces/nums-inputs/build/runtime-native/native.bzImage
```

This verifies original record-read execution and refuses unsafe trust
forwarding; it does not publish a complete runtime image.

The existing Native callable-argument check also offers unselected source
imports: a matching function address, an incompatible callback prototype,
a code-byte read and an explicit integer address. Packaging matches the
complete source declaration against the actual image BTF before the address
is converted. EBPFOS_UNUSED_ARGUMENT_PACKAGER selects the paired packaging
binary; EBPFOS_CALLBACK_ADDRESS_BASELINE records the old scalar-address
expectation. These are load checks and do not execute a Native callback.

EBPFOS_CALLBACK_CALL_UNION=1 extends the same paired check with callbacks
invoked at different sites on every returning branch. Set the preceding
count/data/scalar fixture flags too. Original helper calls keep the branches
distinct through production compilation. Missing-call paths retain their
optional/count protocol; explicit declarations and invalid callback values
remain checked. The new mandatory callers are load-only; the optional
callback-NULL zero-count caller also executes without a Native callback.
