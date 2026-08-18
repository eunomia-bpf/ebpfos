# Signed file split-pair seal result

Date: 2026-08-18

## Scope and claim

This slice carries a paired reader/writer split from the runtime policy compiler
through the signed package loader into kernel admission.  Both descriptors name
the exact E4 predecessor and transition `513`, but receive distinct grants and
least-authority capability masks:

- reader: `file.read | file.migrate` (`5`)
- writer: `file.append | file.migrate` (`6`)

The kernel uses internal experiment IDs `6` and `7`; this slice deliberately
does not freeze them into UAPI.  The signed ELF still has the full
ELF-derived effect inventory, while the descriptor capability mask limits the
role's admitted authority.

This is a seal gate only.  It does not yet claim or consume both grants as one
transaction, publish a split provider graph, or dispatch file operations to two
providers.  Atomic sibling claim/consume and split publication are the next
implementation gate.

## Revisions

- eBPFOS: `5688ac0ce22099ad85cca950721735be071c72b6`
- ebpfos-linux: `fff399ed2f8b44a76661f92024682eaf8d0bd36d`
- Branches: `whole-os-composition` and `ebpfos/v7.1.8`
- Both Will worktrees matched their origin revisions and were clean for the
  committed KVM run.

## Validation

Focused policy/compiler gates in the Will dev container passed before the KVM
run:

```sh
tests/component-gen/check.sh
tests/admission-loader/check.sh
tests/admission-shell/check.sh
```

The component generator completed 47 tests, including falsifiers for reader
authority amplification, divergent pair predecessors, mismatched pair
transitions, and unrelated duplicate transitions.  The loader gate verified
five descriptors backed by three artifacts and seven signatures/requests.
Kernel `checkpatch.pl --strict` reported zero errors, warnings, and checks for
the two kernel files.

Canonical committed KVM gate:

```sh
EBPFOS_ADMISSION_PROFILE=fault-test \
  make KERNEL_OUT=.build/kernel-x86_64-fault-split-seal-20260818a \
  RUN_ID=split-pair-seal-committed-20260818a kvm-test
```

Raw evidence is retained on Will at:

```text
/home/will/workspace/ebpfos/results/split-pair-seal-committed-20260818a
```

The result recorded `completed`, exit code `0`, both exact revisions with
`dirty: false`, Linux release `7.1.8-gfff399ed2f8b`, and these artifact digests:

- kernel image: `30b068c9ccd391e9938eff484e9c2f7994ae6f3a120e519eb087ef436affcbf9`
- initramfs: `3d410550407217bc98fba5bbe8f15d1f131412251149285e90e601f5503d053b`

Required markers included `EBPFOS_SPLIT_PAIR_SEAL_PASS`,
`EBPFOS_SIGNED_ADMISSION_PASS`, `EBPFOS_RECOVERY_ADMISSION_PASS`,
`EBPFOS_RECOVERY_FORENSIC_PASS`, `EBPFOS_RECOVERY_E4_PASS`,
`EBPFOS_RECOVERY_RETIRE_PASS`, `EBPFOS_PROVIDER_VERIFIER_KVM_PASS`, and
`EBPFOS_TEST_PASS`.

## Operational findings

The previous fault-test admission profile was moved to the recoverable backup
`.build/admission/fault-test.before-split-20260818` before generating the new
seven-signature profile.  An ignored generated kernel include directory left by
the loader test would have violated the cold out-of-tree build's clean-source
guard; after verifying its contents, it was moved to
`.build/source-generated-backup-20260818`.  No source file, generated artifact,
private key, credential, or backup was added to Git.

GitHub exposed no check runs, commit statuses, or branch PRs for either
revision at inspection time.  The claim above therefore rests on the retained
Will evidence, not on nonexistent hosted CI.
