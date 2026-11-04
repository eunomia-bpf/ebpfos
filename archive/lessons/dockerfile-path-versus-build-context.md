# Fixing the Dockerfile path would have broken its build context

A Docker build’s Dockerfile location and input context are separate. Changing the working directory to find the file can hide the source tree needed by commands inside that file.

## What happened

The July 2 [SWE-ReX Docker report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-swe-rex-docker-backend-reproduction.md) found `tests/setup_test_docker.sh` referred to swe_rex_test.Dockerfile without the tests prefix when invoked at the repository root. Invoking from tests would make the context too small for `pip install -e .`. The explicit `-f tests/swe_rex_test.Dockerfile` with repository-root context built the original image/tag; six Docker/config tests then passed. Raw: `results/reproduction/2026-07-02-official-workloads/swe-rex-docker-backend/docker-script-probe.log`, build and pytest logs.

## Root cause

The helper mixed an assumed Dockerfile working directory with a repository-wide build-input requirement. Missing file location was observed; the too-small alternative context is the report’s source-based diagnosis, not a separately claimed executed failure.

## Options and trade-offs

Selecting the Dockerfile explicitly while keeping the original root context is a small faithful invocation repair. Copying sources into another context costs disk and can omit inputs; changing image contents may change the workload. A clean image build plus actual tests provides backend evidence, not full cloud coverage, faithful Linux-source compilation or stock BPF admission. Build duration is distinct from runtime performance.

## Decision and rule location

The historical Docker invocation was repaired, with broader backend scope retained. [AGENTS.md Execution evidence](../../AGENTS.md) owns executed evidence and [design Measurement](../../docs/design.md) owns matching inputs.

## Notice it early

Resolve Dockerfile location and context independently. Inspect COPY and local package-install inputs before changing the working directory.
