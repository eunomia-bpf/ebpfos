# Four guests launched with no staged BPF objects

Booting a loader guest does not establish a load experiment when its expected object set was never staged. Parsing such a guest's setup output as program failures creates verdicts for programs that were not tested.

## What happened

The 2026-10-05 d7925cea incomplete-graph record preserves four empty guest launches and their erroneous parsed diagnostics, excluded from counts. The corrected orchestration required selected files and completed expected cases. Each of three actual candidates then loaded 150 objects in four real KVM batches: 450 completed loads, seven admissions per candidate, zero gain. Raw failed and completed runs: results/v-btf-incomplete-20261005.tar.gz. [Complete incomplete-graph record](https://github.com/eunomia-bpf/ebpfos/blob/d7925cea/experiments/v-verifier/BTF-INCOMPLETE-GRAPHS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/d7925cea).

## Root cause

The record identifies an empty staged set before the attempted guest loads. Inference: guest startup was accepted without establishing the loader's actual inputs. [Complete incomplete-graph record](https://github.com/eunomia-bpf/ebpfos/blob/d7925cea/experiments/v-verifier/BTF-INCOMPLETE-GRAPHS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/d7925cea).

## Options and trade-offs

Checking that expected selected objects are staged catches this observed orchestration bug at small host cost. Guessing program verdicts from generic guest errors hides missing work. Requiring actual per-case completion preserves partial failures without discarding valid completed loads. These checks serve experiment coverage, not a product identity gate; they change no Linux behavior, verifier rule or runtime performance. [Complete incomplete-graph record](https://github.com/eunomia-bpf/ebpfos/blob/d7925cea/experiments/v-verifier/BTF-INCOMPLETE-GRAPHS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/d7925cea).

## Decision and rule location

The empty launches remain diagnostics; only actual complete loads enter the measured table. [Design Measurement](../../docs/design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own executed evidence. The staging defect was repaired; the tested graph candidates remained unadopted with zero gain. [Complete incomplete-graph record](https://github.com/eunomia-bpf/ebpfos/blob/d7925cea/experiments/v-verifier/BTF-INCOMPLETE-GRAPHS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/d7925cea).

## Notice it early

Compare the expected object list with files inside the guest before boot. Report absent inputs separately from stock rejections, and require an actual program FD for an admission. [Complete incomplete-graph record](https://github.com/eunomia-bpf/ebpfos/blob/d7925cea/experiments/v-verifier/BTF-INCOMPLETE-GRAPHS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/d7925cea).
