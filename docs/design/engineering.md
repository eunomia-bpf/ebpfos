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
  common.py        the few helpers the standard library lacks
  toolchain/       one CMake project for every tool we compile; path(name) locates any tool
  pipeline/        the stages, stage keys and receipts
  store/           content-addressed outputs and garbage collection
  jobs/            thin wrapper over Pueue: submit, job start, resource rules, wake-up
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
| `toolchain` | container image, CMake project, compiler sources | every tool, by name | `compile_pass`, `whole_kernel/build*.sh`, `tests/toolchain.py` |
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

**Stage key.** The hash of the stage name, the code that implements it, its configuration, the tools it actually uses and the digests of the input files it actually reads. It does not inherit upstream keys, so a rebuilt stage with an unchanged output stops the rebuild there. A documentation change rebuilds nothing. Inside `source`, a unit's key covers only the stages that unit runs, and each stage by the source code and flags of its pass, not by the bytes of every tool. A toolchain change that leaves those unchanged rebuilds nothing, and when a changed stage gives a unit byte-identical output, the later stages reuse it (operator, 2026-11-05: "改工具链能不重新编译的也不应该重新编译, 而不是全部缓存失效"). A `verifier.c` change rebuilds `native` and the engine, and `source` reuses each unit whose lowered input, target flags and lowering code are unchanged. Numeric addresses bind late, in `bind` and `link`. `export` is keyed by the exact engine: its kernel build, configuration, BTF and guest target. `link` takes the export's digest as input, so a mismatched pair cannot be assembled; no check is needed. The existing content-addressed cache (`tools/eval/whole_image/cache.py`) is the starting point.

**Source snapshots.** A job builds from a commit plus optional patch files, exported read-only for that job, never from the shared checkout. Other lanes' edits cannot change a running job.

**Atomic outputs.** A stage writes into a temporary directory, then a checksummed manifest, then renames it into the store under a per-key lock. An interrupted job leaves nothing under the key; its leftovers are removed on restart.

**One build per key.** Every lane uses the same stage outputs from the store. A request for a key already being built waits for that build under the per-key lock and then reuses it. No lane compiles a private Source; a lane whose kernel or compiler differs gets a different key and still reuses every unit that did not change (operator, 2026-11-05: "禁止这样. 编译是不是有 lock? 全部共享一份编译?").

**Receipts.** Each stage writes `receipt.json` with its output: key, commits, inputs, tools, command, start and end, exit status, first failure, what it covered and what it excluded. `function-table` and `measure` read only these.

**Build outputs and trials differ.** Compiled artifacts are cached. Boot comparisons and timings are observations: each trial is fresh, with its own identity, repetition count, host conditions and paired order, and is never answered from the cache.

**One version.** The repository main, the kernel commit it pins and the toolchain key are the only version. A pass is recorded against that version, and a change builds on the version that last ran through (operator, 2026-11-05: "最后只留下一个版本, 并且明确记录禁止很多版本 ... 重点是之前跑通的是什么版本, 要在这个上面改").

**A lane's experiment** uses the same stages with changed inputs, each a tracked argument: kernel patch, compiler change, runtime change, engine, compiler flags, workload, measurement settings, or a function list. A focused replay computes only what those functions need. It shares everything unchanged. There is no second recipe for an experiment.

## The toolchain

We do not write a builder. `.devcontainer/Dockerfile` pins what comes from outside: LLVM and Clang 18.1.3, CMake, Ninja, pahole, and Pueue by version and checksum. Everything we compile ourselves (passes, plugins, helpers, the modified BPF target) is one CMake project, grown from the existing `tools/componentizer/whole_kernel/llvm_bpf/CMakeLists.txt` and built with Ninja. libbpf and bpftool come from the pinned kernel tree (`make bpftool`), and BusyBox from a pinned source with its own Makefile. Ninja decides what to rebuild from its own dependency files, and ccache makes a new snapshot's build cheap; we compute no tool keys ourselves (operator, 2026-11-06: "工具链干嘛不是用成熟的? 我们自己做有必要吗? 实在不行用 make?"). `python3 -m tools toolchain` runs that build in the store. Code gets a tool only through `toolchain.path("name")`. Tests use the same tools as production. Nothing else compiles a pass or plugin or calls `llvm-config`.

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

Every verb that uses real resources (`toolchain`, `build`, `test function`, `measure`, `run`) submits a job to one executor and returns. During migration the old commands forward to it.

The executor is Pueue. `tools/jobs` is a thin wrapper around it, not a job system. It is not named `queue`, because `tools/` on an import path would then shadow the standard library module.

- Pueue keeps the queue on disk, so it survives a container restart. At daemon start the wrapper requeues a job that was running.
- **Heavy** (a whole-image stage or more than 8 GB): Pueue group `heavy`, limit two, in priority order, so that a compile stage can run beside a KVM stage. Each still waits for the memory and disk it needs before doing any work. Priority is the operator's: the use cases, then the next unfinished rung, then the rest.
- **Light** (a focused replay under 2 GB): group `light`, with a fixed limit. A timing trial runs in `heavy` with `light` paused.
- A job's key is its stage key. A key already queued is not submitted twice, and a key already in the store ends at once with no work.
- Memory, disk and scratch rules live in the wrapper and nowhere else. Before it does any work, a job waits until the memory and disk it needs are free, which also counts jobs started on the old path. These rules replace the memory rule in AGENTS.md, the 15 GB rule, vol-throttle and the lock file.
- When a job ends, Pueue's callback writes its receipt and wakes the lane that submitted it. A lane ends its turn after submitting.
- A second machine, if there is one, runs its own daemon and the wrapper chooses between them. Nothing else changes.

## Framework code

Operator, 2026-11-05: "按你说的去做. 大幅度减少重复的框架代码, 保持功能不变, 减少 70% 重复的, 让 assistant 去做"

Framework code is everything that is not the research: how a step hashes, writes a file, runs a command, runs workers, starts a guest, reads an ELF or BTF file, or is invoked. Prefer a standard tool or the standard library, then one shared implementation. There is no second implementation. Behaviour stays the same.

Baseline at `5f8f1b4211`, counted by pattern in `tools`, `runtime`, `tests` and `scripts`, so approximate: 388 environment reads, 252 `EBPFOS_` variables, 167 command wrappers, 121 files that compile tools or call `llvm-config`, 34 files with their own worker pool, 14 file locks, 11 guest starts, 10 ELF readers, 10 hash helpers, 3 atomic writers and 2 BTF readers. The target is 70% fewer in each class. The framework directories hold 34,275 lines, tracked but not a target. The coordinator counts this on `origin/main`; lanes do not.

- ELF and BTF are read through one module, on `llvm-readelf` or pyelftools and `bpftool`. A hand-written reader stays only where a whole-image batch would be too slow with those, and then there is one.
- Guests start only through `tools/kvm_guest`. It stays; it already runs export and boot.
- The store and stage keys stay ours, because ccache and sccache cover one compile call and Nix keys inherit upstream. Stages stay a plain list of functions, because Ninja decides by timestamps.
- Lowering, the backend, export and link are the research, not framework.

## Tests and results

- Function checks read images from the store by key. They do not name paths.
- `docs/function-status.md` is generated from receipts. Nobody edits it.
- `experiments/<name>/` gets an analysis only when a result changes a function row or a paper number.
- Raw output lives with its stage in the store. Garbage collection pins accepted cohorts, whatever a paper number cites, and everything a queued or running job needs, and removes the rest oldest first under a fixed budget.

## Git

One helper, `python3 -m tools publish PATHS`, commits only the named paths with a private index and pushes, one publisher at a time. It updates those paths in the shared worktree only where they have no other lane's edit. This ends lanes reading stale files after another lane's commit without overwriting anyone's work.

## Migration

The risk is weeks of infrastructure before the 2026-11-22 freeze, so value comes first and moves come late. Each step ends with its acceptance. Jobs already running finish on the old path, and their accepted results are imported.

1. **Queue and snapshots around the existing command.** `measure --rung` runs through Pueue from a source snapshot, with durable jobs and one set of resource rules. Accepted when rung 1 runs this way, survives a killed worker, and a lane is woken at the end with no polling. From here on, no lane starts a heavy job outside the queue.
2. **Store.** Stage outputs and unit-level reuse on the store. Accepted when rung 1 A and B pass from one command on an empty store, and running it again finishes in under a minute with no work done.
3. **Toolchain.** One CMake project builds every tool we compile, once. Accepted when each current tool comes from it and the rung 1 tests pass with those tools.
4. **All rungs.** Rung files for 1 to 6 on the same path, each with its check coverage recorded. Accepted when each runs from one command, with new numbers and a failure table by class from `measure`. This is the re-measure after the deleted checks.
5. **Experiments.** Focused replays and the two use cases run on this path. `/workspaces/*-inputs` stop growing.
6. **Move.** One short window with lanes quiet: `git mv` into the layout above, paths updated in the same commit.
7. **Remove.** Old commands, routes and `EBPFOS_` variables go once their consumers have moved and been run on the new path. `/workspaces/*-inputs` are removed.

Steps 1 and 2 are the priority. Steps 6 and 7 may follow the freeze if steps 1 to 5 use the time.
