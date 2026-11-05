# Engineering: one layout, one pipeline, one toolchain

Operator, 2026-11-05: "你去设计一下完整的目录结构和开发框架, 包括编译框架和编译工具链? 确保只有一条, 工程化也做好. 这个最高优先级"

This document is the target for how the project is built, tested and measured. It governs layout and process only. It adds no check to the kernel, compiler or runtime ([changes.md](changes.md), 2026-11-04).

## Why

Measured on 2026-11-04:

- 36 of 39 runnable processes were compiling, and no guest was running.
- 32 `/workspaces/*-inputs` folders, 20 private `build` folders and 33 compiler folders: each lane builds its own kernel, tools and inputs.
- One complete Source stage takes 2 to 5 hours, and it was repeated per lane and per commit.
- Several entry points do the same job: 85 `tools.eval` commands, 11 `tools/compiler.py` areas with their own commands, `tools/aot/rung.py`, `build.py`, `prepare.py` and `census.py`, `whole_kernel/build*.sh`, `scripts/*.sh`, `tests/toolchain.py`.
- Tools are built in several places (`tools/aot/build.py::compile_pass`, shell recipes, test setup). Guests start in several places (`tools/kvm_guest`, `whole_image/run.py`, `native_set/run_kvm.py`, `capture-features.sh`).
- Behaviour is passed through 251 distinct `EBPFOS_*` variables and 392 `os.environ` uses.
- Of 143 review rows, 89 are duplicate implementations. Lanes do not find what exists.
- About a fifth of a week's commits were restarts, cleanup, re-preparation or re-qualification, and roughly half of the tokens on local lanes went to turns that mostly waited.

## Principles

1. **One path.** Every result (a rung's A and B, the six numbers, a function check, a lane's experiment) comes from the same stages, run by the same command, with the same tools.
2. **Nothing is built twice.** A stage's output is stored under the hash of everything it depends on. Same inputs, same output, no work.
3. **Lanes own code, not builds.** No lane keeps private inputs or starts a heavy build by itself. It submits a job and ends its turn.
4. **Waiting costs nothing.** A finished job wakes the lane. No model call polls.
5. **Generated, not written.** Verdicts and numbers come from receipts.

## Directory layout

```
kernel/            pinned Linux fork, a submodule
configs/           rungs/<name>.toml plus the Kconfig fragments they name
tools/
  __main__.py      the one command line
  toolchain/       builds and locates every tool; versions.toml pins them
  pipeline/        the stages, stage keys and receipts
  store/           content-addressed outputs and garbage collection
  queue/           the one job queue and its resource rules
  guest/           the one KVM launcher
  compiler/        source to BPF objects: passes, plugins, backend (was tools/componentizer)
  image/           export, placement, link into the boot image (was tools/aot)
  measure/         six numbers, class table, function table (was tools/eval)
runtime/           loaders, entry links, scoped versions, workload interfaces
workloads/         BusyBox, block, network, filesystem and application workloads, in one place
tests/             host tests (at most 300) and the function checks
verifier/          standalone checks and proofs of concept; nothing outside uses it
docs/              living documents; design/, measurement.md, testing.md, code-map.md, function-status.md
experiments/<name>/  analysis and small CSV for results that matter, plus scripts only that experiment needs
archive/           historical documents and experiments, skipped by ordinary searches
formal/            Lean models and proofs
```

`scripts/` folds into `tools/toolchain` and `tools/pipeline`. Inside `tools/compiler`, the flat piles (`idioms` 341 files, `native_set` 257, `plan` 164) are grouped by job, and `docs/code-map.md` lists each module under its job, so one search finds it.

Outside the repository:

```
/workspaces/store/        immutable stage outputs, one writer per key
/var/tmp/ebpfos/<job>/    scratch of one job, removed when it ends
```

`/workspaces/*-inputs` are retired. Accepted cohorts that must stay are imported into the store.

## The pipeline

| Stage | Input | Output | Today |
|---|---|---|---|
| `toolchain` | `versions.toml`, compiler sources | every tool, by name | `compile_pass`, `whole_kernel/build*.sh`, `tests/toolchain.py` |
| `config` | rung file, kernel commit | `kernel.config` | `tools/aot/rung.py` |
| `native` | config, kernel | native image, optimized IR, BTF, source modules | `tools/aot/build.py --native-only` |
| `source` | native output, toolchain | one lowered unit per function | `whole-kernel compile-source` |
| `corpus` | source | packaged objects | `census.py` |
| `bind` | corpus, native image | bound objects, pools | `prepare_image_inputs.py`, `constant_pools.py` |
| `export` (check A) | bound objects, matching engine | JIT objects and per-function tier, in KVM | `census_export.py`, `runtime/aot/image_export.c` |
| `link` | export, native inputs | AOT image | `tools/aot/link.py`, `ld.py` |
| `boot` (check B) | native and AOT images, workloads | paired workload comparison | `tools/aot/rung.py`, function checks |
| `measure` | all of the above | six numbers, failure table by class | `tools/eval/measure.py` |

`python3 -m tools.eval measure --rung 01-minimal` already drives most of this as one command. It is the base: its steps become these stages, and other routes move onto it or are removed.

**Stage key.** The hash of the stage name, the content of the code that implements it, its configuration, the keys of its input stages and the toolchain key. A documentation change rebuilds nothing. A `verifier.c` change rebuilds `native` and what depends on its output, but `source` reuses each unit whose own input hash is unchanged. The existing content-addressed cache (`tools/eval/whole_image/cache.py`) is the starting point.

**Receipts.** Each stage writes `receipt.json` beside its output: key, commits, inputs, command, start and end, exit status, first failure. `function-table` and `measure` read only these.

**A lane's experiment** uses the same stages with a changed input: a kernel patch, a compiler change, or a function list for a focused replay. It gets its own keys and shares everything unchanged. There is no second recipe for an experiment.

## The toolchain

`tools/toolchain/versions.toml` pins LLVM and Clang 18.1.3, the modified BPF target archive, pahole, libbpf, bpftool and the BusyBox build. `python3 -m tools toolchain` builds everything once, under one key, into the store. Code gets a tool only through `toolchain.path("name")`. Tests use the same tools as production. Nothing else compiles a pass or plugin or calls `llvm-config`.

## The command line

```
python3 -m tools toolchain
python3 -m tools build <rung> [--to STAGE] [--kernel-patch P] [--functions FILE]
python3 -m tools test [host | function] [-k EXPR]
python3 -m tools measure <rung>
python3 -m tools status
python3 -m tools run <workload> --image KEY
python3 -m tools gc
```

`make test` and `make` forward to it. The 85 `tools.eval` commands and the `tools/compiler.py` areas become library functions behind these verbs, or move to `archive/`. Configuration comes from the rung file and arguments. The `EBPFOS_*` variables go.

## The queue

`python3 -m tools build` and `measure` submit a job and return.

- **Heavy** (a whole-image stage or more than 8 GB): one at a time, in priority order. Priority is the operator's: the use cases, then the next unfinished rung, then the rest.
- **Light** (a focused replay under 2 GB): several at once.
- Memory, disk and scratch rules live here and nowhere else. They replace the memory rule in AGENTS.md, the 15 GB rule, vol-throttle and the lock file.
- When a job ends, the queue writes its receipt and wakes the lane that submitted it. A lane ends its turn after submitting.
- A second machine, if there is one, is another queue worker. Nothing else changes.

## Tests and results

- Function checks read images from the store by key. They do not name paths.
- `docs/function-status.md` is generated from receipts. Nobody edits it.
- `experiments/<name>/` gets an analysis only when a result changes a function row or a paper number.
- Raw output lives with its stage in the store. Garbage collection keeps accepted cohorts and the latest of each rung, under a fixed budget.

## Git

One helper, `python3 -m tools publish PATHS`, commits only the named paths with a private index, pushes, and updates those paths in the shared worktree. This ends lanes reading stale files after another lane's commit.

## Migration

Each step ends with its acceptance. Rung 6, LINK's complete run and other jobs already running finish on the old path, and their accepted results are imported.

1. **Toolchain.** `tools/toolchain` builds every tool once. Accepted when the current build of each tool comes from it and the rung 1 tests pass with those tools.
2. **Pipeline and store.** The stages from `measure --rung` run on the store. Accepted when rung 1 A and B pass from one command on an empty store, and running it again finishes in under a minute with no work done.
3. **All rungs.** Rung files for 1 to 6 on the same path. Accepted when each runs from `python3 -m tools build <rung>`, with new numbers and a failure table by class from `measure`. This is the re-measure that follows the deleted checks.
4. **Queue.** Accepted when lanes submit jobs and are woken, and the old lock, guard and memory rules are gone.
5. **Move.** One short window with lanes quiet: `git mv` into the layout above, paths updated in the same commit.
6. **Remove.** Accepted when these searches outside the owning module find nothing: `compile_pass`, `qemu-system`, `llvm-config`, `-inputs`, `EBPFOS_`, and when `tools.eval` and `tools/compiler.py` have no public commands left.
7. **Lanes.** Every lane's task text uses only these commands. `/workspaces/*-inputs` are removed.

Compiler and image work by other lanes holds at the step 5 window. From step 2 on, no lane starts a new private build.
