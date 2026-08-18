# Immutable file provider graph result

Date: 2026-08-18

## Scope and claim

This slice adds an immutable internal file-provider graph descriptor without
freezing a userspace ABI.  The current route publishes a one-slot combined
reader/writer graph at enrollment, replacement, and recovery publication.
Admission checks the graph under the global admission gate and fails closed if
its epoch, provider identity, schema, kind, rights, or publication frontier do
not match the mutable route.

The descriptor and host test also represent a two-slot split graph with a
read-only reader and append-only writer.  Kernel dispatch deliberately accepts
only the combined shape in this slice.  Split publication, pair admission, and
dual-provider dispatch remain the next implementation gate.

## Revisions

- eBPFOS: `16e153411f947edab9c9025eaa44f8ec8d35b90a`
- ebpfos-linux: `12c47d2e4f9fea24deeb2cefaef8201978f4f118`
- Branches: `whole-os-composition` and `ebpfos/v7.1.8`
- Both Will worktrees matched their origin revisions and were clean for the
  committed KVM run.

## Validation

Focused descriptor API test in the Will dev container:

```sh
make file-graph-check
```

Result: `file-graph: PASS`.  It covers combined aliasing, split role selection,
distinct provider identity, exact rights, and fail-closed invalid graphs.

Kernel build in the signed fault-test profile:

```sh
EBPFOS_ADMISSION_PROFILE=fault-test \
  make KERNEL_OUT=.build/kernel-x86_64-fault-signed-20260817g kernel-image
```

Result: Linux `7.1.8-g12c47d2e4f9f` produced a bootable `bzImage`.
Kernel `checkpatch.pl --strict` reported zero errors and zero warnings; its
remaining checks concern existing multiline-call style and the intentional
userspace typedefs in the shared host-test header.

Canonical committed KVM gate:

```sh
EBPFOS_ADMISSION_PROFILE=fault-test \
  make KERNEL_OUT=.build/kernel-x86_64-fault-signed-20260817g \
  RUN_ID=provider-graph-combined-committed-20260818a kvm-test
```

Raw evidence is retained on Will at:

```text
/home/will/workspace/ebpfos/results/provider-graph-combined-committed-20260818a
```

The result recorded `completed`, exit code `0`, the two exact clean revisions
above, and these artifact digests:

- kernel image: `8fff86a8f5697059a9c070f3eb9db0e2b72526e0f0d1d9f41c124f0652472f4a`
- initramfs: `698f59fc1091dd9ab2c82c2eb87b0a02f2f759139f5c304f678d8a4269c2be3b`

Required markers included `EBPFOS_SIGNED_ADMISSION_PASS`,
`EBPFOS_RECOVERY_ADMISSION_PASS`, `EBPFOS_RECOVERY_FORENSIC_PASS`,
`EBPFOS_RECOVERY_E4_PASS`, `EBPFOS_RECOVERY_RETIRE_PASS`,
`EBPFOS_PROVIDER_VERIFIER_KVM_PASS`, and `EBPFOS_TEST_PASS`.

## Operational finding

An initial committed-SHA rerun correctly failed before QEMU because an earlier
root invocation had left generated BPF objects unwritable by the container's
`vscode` user.  After verifying that `.build` and `results` resolved inside the
workspace, their generated-file ownership was normalized to `vscode:vscode`.
The canonical rerun then completed as that user.  No generated artifact or
credential was added to Git.

GitHub exposed no check runs or commit statuses for either branch at the time
of inspection.  The claim above therefore rests on the retained Will evidence,
not on nonexistent hosted CI.
