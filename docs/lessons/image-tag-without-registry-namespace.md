# A bare image name looked unavailable until its namespace was found

An image tag without its publisher’s registry namespace can resolve to the wrong repository and produce access-denied or not-found errors. Those errors do not establish that the intended public artifact is unavailable.

## What happened

The [July 1 environment-artifact update](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-environment-dataset-and-partial-fs-reproduction-update.md) records failed MEnvData probes using a bare image name and guessed registry prefixes. Reading the dataset README supplied the `mcatwj/<image_name>` convention; the intended systemd and attrs manifests were public, and the selected attrs image/eval ran 21 passing tests. Raw: `results/reproduction/2026-07-01-official-workloads/menvdata-image-registry-probe.log`, `menvdata-mcatwj-registry-probe.log` and `menvdata-python-attrs-586/`. These are historical host/container observations, not new image downloads or KVM evidence.

## Root cause

The initial requests identified different repositories from the documented publisher namespace. The corrected resolution is directly recorded.

## Options and trade-offs

Guessing registry names is fast but produces ambiguous negatives. Following publisher instructions costs a source read and identifies the intended artifact. Rebuilding or substituting a different image costs more and changes the experiment subject. Correct resolution restores input identity without proving Linux fidelity, verifier acceptance or compiler performance.

## Decision and rule location

The reproduction used the documented names and retained failed probes. [AGENTS.md Safety invariant](../../AGENTS.md) owns honest identities; [design Measurement](../design.md) owns the actual compared subjects. No registry dependency is added to the current product.

## Notice it early

Before treating an image error as a credential blocker, compare the exact requested repository with the published namespace/tag. Record resolution errors separately from pull, execution and test outcomes.
