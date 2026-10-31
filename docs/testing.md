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
| Compile per rung | `tools/aot/test_rung.py::test_rung_source_compiles_and_loads` | Runs the supplied production compile/preparation commands, then the existing native/linked workload comparison. Each recipe must consume its new compilation's objects. The current missing recipes fail explicitly. |
| Native call boundary | `tools/componentizer/tests/native_abi/test_stack_link_guest.py::test_stack_link` | Production C/BTF compilation, normal component loads and direct entry publication; native, component and callx argument/result execution, plus load-only invalid-contract controls. Configure `tools/componentizer/tests/native_abi` with the existing `--work`, `--image`, `--kernel-build`, `--codegen`, `--pahole` and `--direct-entry` inputs recorded in the [call-boundary experiment](../experiments/verifier-call-boundary/config.json). Unproved field-only live variadic tails still use trusted execution. |
| Verification | `runtime/tests/test_default_scope_compiler_kvm.py::test_default_scope_compiler` | Production source extraction, lowering and code generation; a rejected untagged program and an accepted tagged program; verified execution equals native execution. This is a finite source-protocol control. |
| AOT boot per rung | `tools/aot/test_rung.py::test_rung_aot_boot_matches_native` | Each rung's own BusyBox, console, block, network and configured subsystem workloads match its native image. Missing images fail. |
| Full-configuration AOT link | `tools/aot/test_rung.py::test_full_configuration_aot_boot` | Repeats the production relocatable link on SECTION's complete configured input, then boots its retained packaged AOT/native pair and compares BusyBox output. Packaging the freshly relinked object into a new boot image is outside this test. |
| Runtime path | `runtime/tests/test_aot_live_kvm.py::test_source_live_replace[runtime-view]` | Publishes the prepared compiled source bodies in a running native kernel, compares workload output and checks every transaction entry restores. |
| Live replacement and rollback | `runtime/tests/test_aot_live_kvm.py::test_source_live_replace[aot-entry]` and `[aot-view]` | Keeps a source-probe worker active before, during and after publication, checks every returned result, and checks BusyBox/virtio output and restored entry bytes in the AOT image; `[runtime-view]` checks the native-image path. |
| Per-scope versions | `runtime/tests/test_ptview_kvm.py::test_ptview[views]` | Two containers use different code mappings and share actual file-cache pages, with version-specific output and rollback. The mapping mechanism remains a Native staged prototype. |
| Performance baseline | `tools/aot/test_rung.py::test_native_aot_performance_baseline` | Times the same syscall workload on the matched native/AOT images, retains both times in `timings.csv`, and compares functional output. There is no performance threshold. |

The proposed host keep set maps every pytest item and lit case to its mechanism
in [experiments/testclean/keep.csv](../experiments/testclean/keep.csv).
Removal requires coordinator approval of `TESTCLEAN-KEEP` in
`/workspaces/.agent-state/ebpfos-lanes/TEST/review/approved.txt`; the proposed
`keep.csv` and `candidates.csv` are beside it. All KVM function tests and
helper code used by retained tests remain.

TEST records each run in `/workspaces/.agent-state/full-test/<UTC timestamp>.log`
and its exit status in `<UTC timestamp>.rc`. The latest result of each function
is in `/workspaces/.agent-state/full-test/functions.md`, including the tested
commit, time, failing case and evidence limits. Focused host checks do not
replace a function's last KVM result. The existing Makefile lock serializes
TEST's function checks, focused checks and full suite. A full suite runs when
a change affects many modules or a schedule item finishes.
