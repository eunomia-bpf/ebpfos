# Signed split restore adapter package result

Date: 2026-08-21

## Scope and claim

This slice closes the compiler and signed-package obligation left by the split
restore adapter model.  The fault-test package now contains one deterministic,
bounded `split-v1-to-v2` state-adapter record.  It binds the exact sealed v1
reader and writer descriptor content digests, distinct v2 target role digests,
source and target runtime schema hashes, exact migration authority, and the
conversion program.  The canonical record and a domain-separated signing
payload are trusted package artifacts covered by a detached CMS signature.

This is fail-closed compiler, package, and non-regression evidence.  The kernel
does not yet parse or execute this adapter, the current checkpoint ABI still
requires the original component digests, and the KVM run therefore does not
establish a digest-changing restore or runtime correspondence for `mu`.

## Model-to-package correspondence

The compiler materializes the adapter only after all component descriptors
have their final content digests.  Its generated record instantiates the model
premise

```text
signed(adapter)
  /\ source = (reader_digest_v1, writer_digest_v1, schema_v1)
  /\ target = (reader_role_v2, writer_role_v2, schema_v2)
  /\ authority(adapter) = {file.migrate}
  /\ AlphaV1(input) = AlphaV2(MuV1ToV2(input))
```

with these concrete bindings:

- source schema `0xeee4a07cb179aee4`, reader content digest
  `3194b251...1d1c525`, and writer content digest
  `c79a1945...1f42bf4`;
- target schema `0x303244deb5c78866`, transition 514, read/migrate reader
  role digest `09de7836...1c90ba6`, and append/migrate writer role digest
  `41ae4f74...65cde5f`;
- adapter capability mask 4, exactly `file.migrate`, and effect mask 51; and
- a single `copy-input` operation bounded to 33,554,432 input and output bytes,
  with program digest `93ce95eb...ba45d2` and refinement rule
  `copy-input-preserves-visible-bytes`.

The source descriptor digests cannot be predicted or substituted by policy
text: they are resolved from the sealed descriptor artifacts.  Target role
digests are independently recomputed from role, provider type, transition,
schema, and capability fields.  Production policy accepts no adapter record;
the one-record form is restricted to the signed fault-test profile.

No epoch or route is changed by this slice.  The model's only observable
linearization point remains a future atomic graph publication after private
conversion, validation, and admission revalidation.

## Fail-closed compiler and package boundary

Schema and semantic validation require exactly one known adapter and one
canonical bounded operation.  Unit mutants change the program digest, target
schema, or target capability mask.  All three are rejected before
`_materialize_map_images` is called, so neither target map image exists after
failure.  This preserves the model's pre-mutation rejection boundary rather
than relying on a later loader error.

The emitted adapter has content digest
`sha256:90a17f8f1e16fdf4b2d802d05d232249f46456318658448de097b9bb28264139`.
The signing request binds the 1,460-byte canonical record and 1,484-byte
domain-separated payload.  Their file SHA-256 values are respectively
`a6b87dc69ab714a934c7bc4f1cbd6a4a3e0a07f078d0a2cbd60f3d493055cd30`
and `4d0bd06a2f6247b8cc91463d45cc73421a49e58474e103b509cf2972e7e8d361`.
Offline CMS verification against the freshly generated fault-test root passed;
the detached signature file SHA-256 is
`b52979b0739edf0d93173fe9573cfb648ed0f13875d5ac3dea67c2e0e6ff4711`.
The package inventory contains eight signature requests, and the package
loader now requires the exact state-adapter kind, identity, trusted payload,
and signature rather than accepting it as an unclassified extra file.

## Focused and formal validation

The 48-test component-generator suite passed, including deterministic package
generation and all three pre-map adapter mutants.  The admission shell gate,
the admission loader's UAPI and offline mutation checks, and
`make file-graph-check` also passed.  The C package loader compiled with
`-Wall -Wextra -Werror` through that gate.

Repository-wide `make formal-check` passed unchanged: `EpochReplace` at
4,219/2,620 states and depth 20, `StreamingCatchup` at 3,453/2,025 and depth
22, `RecoveryAdmission` at 50,628/26,052 and depth 27, and `ProviderSplit` at
66,531/30,500 and depth 20.

## Canonical KVM evidence

An initial preflight stopped before QEMU and before a result directory was
created because ignored generated headers remained in the kernel source tree.
`make -C kernel mrproper` removed only that generated residue; the pinned
kernel worktree remained clean.  The passing dirty-tree pre-commit run is
preserved as `results/split-adapter-package-precommit-20260821b/`.

After parent commit `29d7e95915804b2814d96a73a9eff0a03aacb63e`, the canonical clean-tree
command passed with exit code zero:

```sh
EBPFOS_ADMISSION_PROFILE=fault-test \
  RUN_ID=split-adapter-package-committed-20260821a \
  make KERNEL_OUT=.build/kernel-x86_64-fault-split-adapter-20260821a \
  kvm-test
```

Raw evidence is preserved under
`results/split-adapter-package-committed-20260821a/`.  It records clean source
and kernel trees, pinned kernel commit
`a693103ad6320082ca8cfa09713c90ad14f838a7`, Linux release
`7.1.8-ga693103ad632`, kernel image SHA-256
`575b83ba38a4ab80a63bf8ccc4225d70523f495afa4c1e90c6c407ee7e3422be`,
and initramfs SHA-256
`7a35b5a77f80d68bd0f534e79df4caa4f1b69a4106cacccaa993f9a625de091b`.
The preserved initramfs inventory contains the adapter record, signing payload,
and detached signature, with zero private paths and zero private-key markers.

The guest completed the split restore rollback and checkpoint restore oracles
with `abstract_state_exact=1`, `full_read_exact=1`,
`authority_preserved=1`, and `native_delta=0`.  Signed admission passed; the
historical E3 recovery marker was observed (`marker_observed=1`) and
`EBPFOS_RECOVERY_FORENSIC_PASS` completed.  E4 and retirement both reported
`native_body_delta=0`, followed by `EBPFOS_TEST_PASS`.  The independent
TSC/watchdog instability warning recurred, but it did not hide the forensic
marker or any required completion oracle.

## Boundary and next step

The JSON package record is not a kernel wire ABI or proof-carrying executable.
The bounded copy instruction currently states the conversion and refinement
obligation; it has not run against checkpoint bytes, been checked inside the
kernel, or survived a rollback cut after conversion.  Target program and map
artifacts also do not yet exist for the v2 role digests.

The next narrow obligation is a fixed, versioned kernel state-adapter UAPI and
loader bridge for this signed record.  Admission must verify the detached
signature and content digest, exact source descriptor digests and schemas,
target role digests and grants, and exact `file.migrate` authority before
either target map import.  Execute the bounded copy into private candidate
state, validate `AlphaV1(input) = AlphaV2(output)`, and publish both roles only
through the existing atomic epoch transition.  Add wrong adapter digest,
schema, and capability negatives before map mutation plus a rollback cut after
conversion.  The positive and rollback KVM paths must then prove the same
inode and OFDs, exact bytes and sequence, one epoch linearization, destroyed
failed candidates, authority preservation, and zero calls into the retired
lineage and native implementations.
