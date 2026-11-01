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

## Function checks

Current operator priority is compiled-body loading and AOT boot matching, rung 1
first, then rung 2 and upward. Run only those checks until both pass for a rung;
other smoke checks and the approved unit cleanup wait. Check A ends after the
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
The per-rung status and actual errors are in
`/workspaces/.agent-state/full-test/functions.md`.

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
under `/workspaces/TEST-inputs/rungs/02-network/`; no older manifest or AOT
image is used in place of unfinished outputs. The active IMAGE run remains
the sole continuation in the function table. Its IMAGE build directory is
reserved through that run's automatic B link. A/B2 are still incomplete.

The existing `test_prepared_export_keeps_source_constant_sidecars` host check
guards object-path and entry-label sidecars through selection and rebasing.
The focused KVM check
`runtime/tests/test_section_metadata_kvm.py::test_source_constant_pools_reach_the_image_link`
exports and links the selected source body, retires its compiler scratch, and
compares its constant-table results with native execution. These checks guard
the data needed by A and B; they do not establish a completed rung.

The existing `runtime/tests/test_aot_jit_kvm.py::test_aot_jit_export` guards
singleton function-address and direct recursive-call relocations, including
bounded execution of its call control. The actual rung source check also
retains its call relocations: successful loading/export can hide an incorrect
call target, as the Native32 recursion failure demonstrated. The retained boot-visible
`do_clear_cpu_cap` case is also checked with the matching Native49 production
exporter: its self-call relocations are correct
([case and raw evidence](../experiments/aot/a3d/rung1/self-reference/analysis.md)).
Check B separately tests whether the complete resulting image boots.

`test_native_sequence_inputs.py::test_compiler_stack_contract` guards carried
assembly addresses for local alignments 2, 8 and 32. The existing
`test_native_sequences.py::test_backend_native_sequences` packages its
high-register fixture through the production packager and checks that output
captures preserve their shared address. The untyped fixture alone missed this
failure. The focused KVM control uses the existing exporter, AOT linker and
native/JIT execution comparison; it caught code that emitted successfully but
crashed when its first output overwrote a still-needed address
([repair and execution evidence](../experiments/p-compiler/native-transfer-frame/analysis.md)).
The same frame test requires increasing BTF source-line offsets; both verified
and trusted loads rejected duplicate offsets in the full run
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
| Verification | `runtime/tests/test_default_scope_compiler_kvm.py::test_default_scope_compiler` | Production source extraction, lowering and code generation; a rejected untagged program and an accepted tagged program; verified execution equals native execution. This is a finite source-protocol control. |
| AOT boot per rung (B) | `tools/aot/test_rung.py::test_rung_aot_boot_matches_native` | Builds the AOT image from that rung's exported compiled bodies through the existing production builder, then compares its own BusyBox, console, block, network and configured workloads with native. Missing exports or images fail. |
| Full-configuration AOT link | `tools/aot/test_rung.py::test_full_configuration_aot_boot` | Runs the production AOT builder in TEST's prepared Kbuild directory, including linking, objtool, BTF and boot compression, then boots that fresh image and compares BusyBox output with the matched native image. |
| Runtime path | `runtime/tests/test_aot_live_kvm.py::test_source_live_replace[runtime-view]` | Publishes the prepared compiled source bodies in a running native kernel, compares workload output and checks every transaction entry restores. |
| Live replacement and rollback | `runtime/tests/test_aot_live_kvm.py::test_source_live_replace[aot-entry]` and `[aot-view]` | Keeps a source-probe worker active through publication and rollback, inside the selected cgroup for view modes. Entry bytes recorded in each phase prove that this continuing worker sees the original, replacement and restored entries; every returned result and BusyBox/virtio output must match. `[runtime-view]` checks the native-image path. |
| BTF binding publication | `runtime/tests/test_generated_operations_kvm.py::test_generated_operations[constant_results]` | Native BTF storage and compiler-derived caller holders publish through table and function mappings, retain original addresses and code bytes, and roll back. The complete-holder input also publishes every holder of its changed member and records actual verified/trusted verdicts. Set `RT_CONSTANT_RESULT_INPUTS` to the prepared inputs and use their matching kernel interface; [storage setup](../experiments/v-linking/l9/module-storage/analysis.md), [complete-holder setup and limits](../experiments/v-linking/l9/source-cpu-holders/analysis.md). Direct Source entry verification and rollback also run with the production backend default on a matching mapping guest ([PoC](../experiments/v-linking/l9/direct-entry/analysis.md)). The same check includes the private inline allocation holder and compares every prepared member/caller/program copy with its actual text/table publication and rollback ([PoC](../experiments/v-linking/l9/private-inline-holders/analysis.md)). |
| Per-scope versions | `runtime/tests/test_image_canary_kvm.py::test_per_scope_versions_on_aot_image` | Two containers share lower-file pages while selecting different versions of an actual AOT overlay fsync body, continue reading through switch and rollback, and retire their BPF programs, links and maps. The check requires the workload component in the linked AOT entry records. Full-source conversion remains a separate check. The older `test_ptview[views]` remains the Native mapping control. |
| Performance baseline | `tools/aot/test_rung.py::test_native_aot_performance_baseline` | Times the same syscall workload on the matched native/AOT images, retains both times in `timings.csv`, and compares functional output. There is no performance threshold. |

The proposed host keep set maps every pytest item and lit case to its mechanism
in [experiments/testclean/keep.csv](../experiments/testclean/keep.csv).
Removal requires coordinator approval of `TESTCLEAN-KEEP` in
`/workspaces/.agent-state/ebpfos-lanes/TEST/review/approved.txt`; the proposed
`keep.csv` and `candidates.csv` are beside it. All KVM function tests and
helper code used by retained tests remain.

The AOT container case uses its own image profile. Run it through the same
marker and Make target with the matched component-AOT image:

```sh
PYTEST_ADDOPTS='-m function_check -k test_per_scope_versions_on_aot_image' \
EBPFOS_AOTDEMO_INPUTS=/workspaces/AOTDEMO-inputs \
EBPFOS_AOTDEMO_BTF=/workspaces/AOTDEMO-inputs/component-aot-fixed.vmlinux \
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
is in `/workspaces/.agent-state/full-test/functions.md`, including the tested
commit, time, failing case and evidence limits. Focused host checks do not
replace a function's last KVM result. The existing Makefile lock serializes
TEST's function checks, focused checks and full suite. A full suite runs when
a change affects many modules or a schedule item finishes.
