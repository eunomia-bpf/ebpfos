# Atomic split-pair publication result

Date: 2026-08-18

## Scope and claim

This slice turns the signed reader/writer pair into one failure-atomic graph
publication.  A kernel-private experimental ioctl claims both fresh grants,
closes the route acquisition gate, drains calls, fixes one quiescent frontier,
copies the result to userspace, then consumes both grants and swaps one
immutable split graph at the final linearization point.  A failed claim or
pre-publication fault burns both grants and reopens the unchanged combined
route; a partial graph is not representable.

The split graph selects distinct least-authority identities for read and append
acquisitions.  Each admitted call pins both the current E4 implementation and
the selected signed authority-view binding.  This slice deliberately executes
both logical edges through the same E4 program and map, so the live abstract
state cannot diverge while topology and authority publication are established.
The experiment remains outside public UAPI through private ioctl number `0x38`.

This is not yet a claim of two independent implementations or replicated
state.  Split-aware migration, separate reader/writer programs and maps,
frontier catch-up, reader fault recovery, and retirement of the combined E4
implementation remain later gates.  Replacement on a split graph therefore
fails closed with `EOPNOTSUPP` in this slice.

## Revisions

- eBPFOS: `485d1dc7a0dbc3ccdcff47fb3290ac8fdbd28bb4`
- ebpfos-linux: `f7467db74bb6ae42d18aea7ee16b08df71fa0ae3`
- Branches: `whole-os-composition` and `ebpfos/v7.1.8`
- Both Will worktrees matched their origin revisions and were clean for the
  canonical committed run.

## Validation

Focused gates in the Will dev container passed before KVM:

```sh
tests/component-gen/check.sh
tests/admission-loader/check.sh
tests/admission-shell/check.sh
```

The component generator completed 47 tests.  The offline loader mutants and
admission shell gate passed.  `checkpatch.pl --strict` reported zero errors,
warnings, or checks across all four changed kernel files, and the signed
fault-test kernel compiled successfully.

The dirty preflight run
`split-pair-publish-preflight-20260818a` passed before either code commit was
created.  After pushing both commits and matching Will to the exact clean
revisions, the canonical gate was rerun as:

```sh
EBPFOS_ADMISSION_PROFILE=fault-test \
  RUN_ID=split-pair-publish-committed-20260818a \
  make KERNEL_OUT=.build/kernel-x86_64-fault-split-seal-20260818a kvm-test
```

Raw evidence is retained on Will at:

```text
/home/will/workspace/ebpfos/results/split-pair-publish-committed-20260818a
```

The result recorded `completed`, exit code `0`, parent and kernel
`dirty: false`, and Linux release `7.1.8-gf7467db74bb6`.  Artifact digests:

- kernel image: `9bbb0d8e28b681521854a6db185af7c250f25bf60fc5e00f532c617019b7f33f`
- initramfs: `71366ae6f9d105a7d67f6f0ddd68693adeb4b351244626fd9719eec209641fff`

The decisive runtime evidence was:

```text
EBPFOS_SPLIT_PAIR_PUBLISH_PASS implementation=5 reader=7 writer=8 grants=4,5 epoch=3 frontier=16386 shared_prog=3 shared_map=3 bytes=18350176 swapped=EPROTOTYPE reuse=EALREADY
```

The swapped role order failed without consuming either grant, the correct
publish consumed both, reuse failed with `EALREADY`, and a subsequent real
96-byte append followed by a read observed one shared E4 state.  Required
regression markers also included `EBPFOS_SPLIT_PAIR_SEAL_PASS`,
`EBPFOS_SIGNED_ADMISSION_PASS`, `EBPFOS_RECOVERY_ADMISSION_PASS`,
`EBPFOS_RECOVERY_FORENSIC_PASS`, `EBPFOS_RECOVERY_E4_PASS`,
`EBPFOS_RECOVERY_RETIRE_PASS`, `EBPFOS_PROVIDER_VERIFIER_KVM_PASS`, and
`EBPFOS_TEST_PASS`.

## Operational findings

The first incremental build stopped before compilation because old ignored
in-tree kernel build products violated the out-of-tree clean-source guard.
After confirming that the only tracked changes were the four intended source
files, `make mrproper` removed the disposable generated `usr/include`,
`scripts`, `include/generated`, and x86 generated trees.  The tracked changes
were preserved, and the build then passed.  No generated artifact, signing
material, credential, result log, or backup entered Git.

GitHub exposed no check runs, commit-status contexts, or branch PRs for either
code revision at inspection time.  The claim above therefore rests on the
retained Will KVM evidence, not on nonexistent hosted CI.
