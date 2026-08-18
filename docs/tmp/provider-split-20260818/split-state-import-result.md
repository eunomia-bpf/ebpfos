# Dual-provider state import result

Date: 2026-08-18

## Scope and claim

This slice makes the independently signed reader and writer bindings
state-ready before the existing atomic split-graph publication.  With the
route drained, the kernel fixes one E4 frontier, exports its complete bounded
image, independently imports that image through the reader and writer programs
into their private maps, validates both images byte-for-byte, and only then
consumes the pair and publishes the graph.

Failure before publication burns both sibling grants, reopens the unchanged E4
route, and never exposes an imported candidate map.  The private experiment
remains outside public UAPI.

The claim is deliberately bounded to the publication instant.  Foreground
reads and appends still execute through the shared E4 implementation, so a
later append does not keep the two role maps coherent.  This result does not
yet prove independent foreground dispatch, synchronous writer-to-reader
replay, separate live frontiers, reader repair, or E4 retirement.

## Revisions

- eBPFOS: `1614906b18cf57db36f221a75a563163c576f30b`
- ebpfos-linux: `2e5455f3dabbc2cd0234bfa0474b0b59e5350292`
- Branches: `whole-os-composition` and `ebpfos/v7.1.8`
- Both Will worktrees matched their origin revisions and were clean for the
  committed run.

## Validation

Before commit, the focused component generator completed 47 tests, the
offline admission-loader mutant gate passed, the admission shell gate passed,
the fault-test kernel compiled, and strict `checkpatch.pl` reported zero
errors, warnings, or checks for the kernel change.  The dirty preflight run
`split-state-import-preflight-20260818a` then completed with exit code `0`.

After both code commits were pushed and Will was aligned to the exact clean
revisions, the canonical gate was rerun as:

```sh
EBPFOS_ADMISSION_PROFILE=fault-test \
  RUN_ID=split-state-import-committed-20260818a \
  make KERNEL_OUT=.build/kernel-x86_64-fault-split-seal-20260818a kvm-test
```

Raw evidence is retained on Will at:

```text
/home/will/workspace/ebpfos/results/split-state-import-committed-20260818a
```

The result recorded `completed`, exit code `0`, parent and kernel
`dirty: false`, and Linux release `7.1.8-g2e5455f3dabb`.  Artifact digests:

- kernel image: `8efdc5db639b9d61fe54f92dcd4192ce5cd60ef56373f3f3f0e3af882537788b`
- initramfs: `17c08b399a82719003d623e4575885ed9ab4d61c5970dea8f2d8264a79f0330e`

The decisive markers were:

```text
EBPFOS_SPLIT_PAIR_PUBLISH_PASS implementation=5 reader=7 writer=8 grants=4,5 epoch=3 frontier=16386 shared_prog=3 shared_map=3 bytes=18350176 swapped=EPROTOTYPE reuse=EALREADY
EBPFOS_SPLIT_STATE_IMPORT_PASS frontier=16386 bytes=18350080 reader_prog=4 reader_map=4 writer_prog=5 writer_map=5 exact=1
EBPFOS_TEST_PASS
```

The reader and writer program IDs were distinct, their map IDs were distinct,
and direct inspection of both private maps matched all 18,350,080 source bytes
at frontier 16,386 with empty forensic state.  The earlier signed admission,
recovery, provider-verifier, streaming catch-up, bounded-freeze, and real-file
continuity markers also remained green.

GitHub exposed no check runs, commit-status contexts, or branch PRs for either
code revision at inspection time.  The claim therefore rests on the retained
Will KVM evidence, not on nonexistent hosted CI.

## Next gate

Switch foreground dispatch to the independent role programs while preserving
one abstract file state: make each writer commit authoritative, synchronously
replay its exact committed delta into the reader before reopening reads,
publish and check separate frontiers, and repair a failed reader without
replaying or rolling back the writer.
