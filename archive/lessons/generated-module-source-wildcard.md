# A source wildcard compiled generated module files

External kernel-module builds leave C files beside sources. A broad source wildcard can compile those generated files as original inputs on the next build and fail against a different kernel.

## What happened

The [July 2 compat reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-yolofs-compat-e2e-vm-reproduction.md) first lacked guest `make`, then failed module compilation because `kmod/*.c` included an earlier generated `yolofs.mod.c`, producing a `____versions` layout error. The operator archived 35 generated files, removed them from the source directory and cleaned the stale build directory. The final guest 6.8.0-124-generic run built, loaded, tested and unloaded the module: 593 passed. Raw: `results/reproduction/2026-07-02-official-workloads/yolofs-compat-e2e-vm/`, including `kmod-generated-before-cleanup.tar.gz`, before/after lists and `make-test-e2e-vm-clean-kmod.log`.

## Root cause

The upstream Makefile selected every C file in the module directory, mixing generated version metadata with source. This cause and the successful cleanup are directly reported.

## Options and trade-offs

Removing only identified generated products is a small repair that preserves source; the compressed archive retains diagnosis without copying large canonical inputs. An explicit source list or separate output directory prevents recurrence with maintenance effort. A blanket clean risks other agents’ work. This fixes build inputs, not verifier admission or Linux semantic equivalence; no performance conclusion follows.

## Decision and rule location

The recorded artifact pollution was repaired; no upstream Makefile fix is established here. [AGENTS.md Git workflow](../../AGENTS.md) protects shared work, while [design Measurement](../../docs/design.md) owns source/oracle fidelity.

## Notice it early

Inspect the expanded source list after a prior module build. Generated `.mod.c` and kernel-version products should not silently become original compiler inputs.
