# Tests

Install `requirements-test.txt` in the Python environment used by Make. The
host needs LLVM/Clang 18, FileCheck 18, a C compiler, libelf and zlib development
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
An omitted prepared case is reported as skipped. These cases neither replace
nor rebuild the kernel image automatically.

Host tests and mocks are diagnostics. Kernel execution evidence comes from
real KVM tests, with an analysis and a small result CSV committed separately
from raw output, as required by [AGENTS.md](../AGENTS.md).
