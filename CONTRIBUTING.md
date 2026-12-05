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

The help lists `fetch`, `vm`, `component`, `publish`, `list`, `rollback`, and `mcp`.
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

The [host CI workflow](.github/workflows/components.yml) runs the whole host
suite on Linux with Python 3.12 or newer, without KVM. It needs the pinned
kernel source (`git submodule update --init --depth 1 kernel`), LLVM/Clang 18
with its development headers, FileCheck 18, CMake, libelf, libbpf and pahole
(the [test guide](docs/testing.md) lists them):

```sh
make test PYTEST_ARGS='-p no:tools.eval.function_receipts -m "not guest and not function_check"'
```

The suite covers bundle validation, catalog streaming, process cleanup, build
input selection, the build scripts and the compiler tests. The observer
disabled by `-p no:tools.eval.function_receipts` aggregates local kernel-run
records; these host tests do not produce them.
Use `PYTHON=/path/to/venv/bin/python` if Make should use another environment.
Choose additional tests for the behavior you change using the
[test guide](docs/testing.md).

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

When several people work in one checkout, stage only your own paths and
preserve other contributors' edits.

## Project conventions

- **Design.** [docs/design.md](docs/design.md) is the baseline. Change it only
  through a dated entry in [docs/design/changes.md](docs/design/changes.md),
  editing just the sentences the change affects.
- **Verifier and compiler.** Change the upstream verifier, JIT and LLVM; do not
  connect a separate project-specific verifier, interpreter or JIT to the
  pipeline. Nothing runs on the call path that the original Linux function did
  not run; checks happen at link time.
- **Classes, not functions.** Take failure classes from the whole-image failure
  table, largest first, and fix each class with one generic rule. Do not fix
  function by function.
- **One implementation.** Before writing code, find the module in `tools/` or
  `runtime/` that already does the job and extend it. Update
  [docs/code-map.md](docs/code-map.md) when you add, move or merge a module.
- **Scripts are code.** Reusable steps live in `tools/` or `runtime/`; a step
  only one experiment needs lives in `experiments/<name>/`, committed before it
  runs.
- **Builds.** Each configuration has one persistent build tree that make
  updates in place. Toolchain scripts never delete build outputs to force a
  rebuild. Submit heavy work with `python3 -m tools.jobs submit` (see
  [tools/README.md](tools/README.md)).
- **Identity.** Do not add digests of your own for identity, caching, naming or
  provenance; paths, names, make timestamps and git identify things.
- **Resources.** Before a job that may use more than 8 GB, check `free -g`; run
  one kernel link at a time; keep scratch under `/var/tmp`.
- **Experiments.** An experiment directory holds a config, a results CSV and an
  `analysis.md` with the question, setup, results table, limits and conclusion.
  Execution claims need a real KVM run with raw output under `results/<run>/`.
  Report coverage only as the six numbers of
  [docs/measurement.md](docs/measurement.md).
- **Tests.** Keep host unit tests focused (at most 300), with one KVM function
  check per needed function, listed in [docs/testing.md](docs/testing.md).
- **Safety.** Never print process environments or credentials in diagnostics.
  Raw data is never deleted; move it.

## Recording results

Every measurement, record and report follows [docs/dev/recording-results.md](docs/dev/recording-results.md).
