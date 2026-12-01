# Contributing to eBPFOS

You can report a reproducible problem, improve a guide, or submit a focused
change through [issues](https://github.com/eunomia-bpf/ebpfos/issues) and
[pull requests](https://github.com/eunomia-bpf/ebpfos/pulls).
For a security issue, use the private contact in [SECURITY.md](SECURITY.md).

## Build your checkout

Start with the [light checkout and development container](README.md#build-from-source).
Inside the checkout, install the command and test dependencies:

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e . -r requirements-test.txt
ebpfos --help
```

The help lists `fetch`, `vm`, `component`, `publish`, `list`, and `rollback`.
For a kernel image, initialize the pinned source:

```sh
git submodule update --init --depth 1 kernel
```

Then follow the [AOT image build guide](tools/aot/README.md) and its shared
build prerequisites. Its `make kernel-image` entry submits the image build
through the existing scheduler. Installing the Python package alone does
not build a kernel. See the [developer index](docs/dev/README.md) for the
compiler, runtime, and test entry points.

## Test your change

The [host CI workflow](.github/workflows/components.yml) runs this focused
suite on Linux with Python 3.12 or newer, without KVM, a kernel build, or
retained experiment data:

```sh
make test PYTEST_ARGS='-p no:tools.eval.function_receipts runtime/tests/test_cli.py runtime/tests/test_kvm_guest.py::GuestLifecycle::test_controller_sigkill runtime/tests/test_kvm_guest.py::GuestLifecycle::test_shell_controller_sigkill tools/eval/whole_image/test_cache.py'
```

This checks bundle validation, catalog streaming, process cleanup, and build
input selection. The observer disabled by `-p no:tools.eval.function_receipts`
aggregates local kernel-run records; these host tests do not produce them.
Use `PYTHON=/path/to/venv/bin/python` if Make should use another environment.
Choose additional tests for the behavior you change using the
[test guide](docs/testing.md). Compiler tests can need LLVM, headers, and
matching prepared inputs beyond the lightweight CI checkout.

For a kernel behavior change, use the existing guest tests with a matching
image and inputs. Record the command, kernel revision, output, and failures.
Host mocks and process checks do not establish kernel execution or verifier
acceptance. The test guide describes the separate KVM setup.

## Keep one implementation path

When you replace or relocate an implementation, move its callers to the
canonical path and delete the old path in the same change. Update imports,
commands, tests, and documentation links together. Extend the existing
compiler or runtime entry point instead of leaving a second implementation
or an adapter for an obsolete path. The [code map](docs/code-map.md) helps
you find the shared implementation.

## Submit a change

Keep your patch focused on one behavior. In your pull request, explain the
problem, the resulting behavior, and how you tested it. Include relevant
failures and tests you could not run. Update the user guide or example when
the public command or behavior changes. Preserve existing result data and
distinguish verified, trusted, and native execution in any result you report.

When you work in a shared checkout, stage only your own paths and preserve
other contributors' edits. The project's internal coordination instructions
describe that environment; you do not need it to send a pull request.
