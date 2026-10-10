# Public benchmark tasks omitted the environments needed to execute them

A benchmark dataset can publish tasks and patches while omitting the generated environments its evaluator consumes. Downloading every task row or running a synthetic environment does not reproduce the missing environment-construction stage.

## What happened

The July 1 [Multi-Docker-Eval probe](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-multi-docker-eval-evaluator-probe.md) inspected all published dataset fields and repository files: 334 tasks lacked Dockerfile/eval-script outputs, while the evaluator required `docker_res`. A locally constructed Go environment for `uber-go__atomic-90` successfully produced the expected fail-before/pass-after result through the upstream evaluator, but the report withheld full benchmark reproduction. Raw: `results/reproduction/2026-07-01-official-workloads/multi-docker-eval-evaluator-probe/`. The [environment update](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-environment-dataset-and-partial-fs-reproduction-update.md) similarly distinguished available MEnvAgent/DockSmith data from unavailable full runtimes/evaluators.

## Root cause

The released task schema and evaluator input contract covered different stages. A synthetic substitute exercised the evaluator without reconstructing the authors’ missing outputs.

## Options and trade-offs

Generating environments through the official builder may reproduce that stage but needs its actual code/configuration, time and possibly credentials. A declared synthetic environment is useful diagnostic input at lower effort; official executable rows from another dataset can seed workloads but measure a different source. None establishes current stock admission or product performance. Fidelity requires labeling exactly which source and stage executed.

## Decision and rule location

The probe retained synthetic evaluator success and the missing official artifact boundary separately. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own honest bounded claims; the retired dataset does not become a current compiler prerequisite.

## Notice it early

Read the evaluator’s required fields and trace where they are produced before a large download. Separate released tasks, generated environments, executable evaluations and unexecuted generator stages.
