# A workspace bind mount concealed missing image inputs

A container that succeeds with the source checkout mounted can still lack the files required to run as its built image. Build dependencies and runtime inputs must describe that real deployment.

## What happened

The 2026-06-13 [artifact-gate report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-phase1-validation-and-artifact-gates-implementation.md) found incomplete Docker copy dependencies and no standalone Makefile entrypoint test. The repair copied the top-level Makefile, tracked copied context files and ran make bpf inside the image without a checkout bind mount. Raw `results/phase1/20260613T161016Z-0effa4f9/docker.jsonl`; this was packaging evidence, separate from that run’s KVM results.

## Root cause

The development mount supplied missing files and hid omissions in the container build’s dependency set.

## Options and trade-offs

Bind mounts are useful for development but cannot establish image completeness. Testing the real built image adds modest setup effort and catches missing/obsolete inputs. Copying all canonical IR or kernel images would waste the shared disk; include only actual deployment requirements. Packaging success alone establishes neither Linux behavior, stock verifier admission nor runtime performance.

## Decision and rule location

[AGENTS.md Git workflow and Execution evidence](../../AGENTS.md) owns verified delivery and actual execution; [design Bootstrap](../../docs/design.md) owns the real load environment. The historical Docker omission was repaired.

## Notice it early

Run the entrypoint with only the image’s own inputs, then change a copied source file and verify that its consumer rebuilds.
