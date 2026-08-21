# Split-v2 state-adapter target-grant result

Date: 2026-08-21

## Scope and claim

This slice materializes the two target component roles named by the signed
`split-v1-to-v2` state-adapter record and adds a read-only, fail-closed kernel
correspondence check.  The generated split-v2 reader and writer are distinct
program/map instances with 2 KiB extents, 2080-byte values, 16,386 entries,
and the same 32 MiB abstract capacity as the 1 KiB source layout.  The package
loader obtains fresh admissions for both targets and asks the kernel to prove
that they exactly match the immutable adapter target roles.

This is target authority preparation, not a schema-changing restore.  The
adapter is not executed, neither target map receives source state, no target
grant is consumed, and no route or epoch changes.  The existing KVM workload
continues to prove application continuity, state, authority, rollback, and
retired-body properties independently; those properties are not evidence that
the split-v2 targets have replaced the active split-v1 implementation.  This
is not whole-OS replacement.

## Model correspondence

For sealed adapter `a` and fresh target admissions `r2` and `w2`, the new
private check establishes the pre-publication premise:

```text
TargetPair(a, r2, w2) =
  fresh(r2) /\ fresh(w2)
  /\ r2 != w2
  /\ identity(r2) = a.target_reader
  /\ identity(w2) = a.target_writer
  /\ schema(r2) = schema(w2) = a.target_schema
  /\ layout(r2) = layout(w2) = (2080, 16386)
  /\ authority(r2) = {file.read, file.migrate}
  /\ authority(w2) = {file.append, file.migrate}
```

The kernel additionally requires transition `0x202`, the active adapter
policy and immutable role-content digest, the recorded split-v1 predecessor,
the exact target provider types, distinct grants, programs, maps, and content,
and the split-v2 schema/layout tuple.  A reader/writer swap returns
`EPROTOTYPE`.  Successful inspection returns only kernel identities; it does
not mutate a map or consume an admission.  Both grants therefore remain
`FRESH`, and the component graph, stable object identity, application-visible
abstract state, and current epoch are unchanged.

The authority lattice is checked at exact role capabilities: reader mask 5 is
read plus migrate, while writer mask 6 is append plus migrate.  Neither target
may inherit the union of those rights.  The future restore may consume these
rights only after it proves the refinement obligation
`AlphaV1(source) = AlphaV2(converted_target)`; this slice does not discharge
that obligation.

## Concrete target artifacts

`components/file/file_split_v2.bpf.c` now builds the provider declared by the
contract instead of aliasing the old split-v1 object.  Its shared
implementation is parameterized by the selected layout header, while
`file_split_v2.h` pins the metadata, extent, forensic, and union sizes and the
32 MiB capacity relation with static assertions.  The verifier and admission
paths recognize exactly one new ARRAY tuple: 2080-byte values and 16,386
entries.

The compiler emits signed split-v2 reader and writer role descriptors,
runtime-policy hashes, package inventory entries, and independent pin paths.
The component-generator gate checks their map layout, zero initial-map digest,
provider identity, target role correspondence, and parity with every
kernel-pinned identity.

## Fail-closed guest oracle

The guest seals fresh split-v2 reader and writer admissions, hashes every key
and exact raw value in both maps, and submits a swapped pair before the valid
request.  The swap fails with `EPROTOTYPE`; the positive request returns the
exact grant, program, and map identities; both full-map hashes remain
unchanged; and both grants remain fresh.  The canonical record is:

```text
EBPFOS_STATE_ADAPTER_TARGET_PASS target_schema=303244deb5c78866 transition=514 reader_grant=6 writer_grant=7 reader_prog=6 reader_map=6 writer_prog=7 writer_map=7 layout=2080x16386 swapped=EPROTOTYPE maps_mutated=0 states=1,1 authority=5,6
```

## Focused and formal validation

Focused validation passed:

- all 49 component-generator tests;
- the admission loader's UAPI and offline mutation gate;
- the admission shell gate;
- exact touched kernel object and full host builds; and
- `git diff --check`.

`make formal-check` passed all four complete state spaces unchanged:
`EpochReplace` explored 4,219/2,620 states at depth 20,
`StreamingCatchup` 3,453/2,025 at depth 22, `RecoveryAdmission`
50,628/26,052 at depth 27, and `ProviderSplit` 66,531/30,500 at depth 20.
This slice instantiates ProviderSplit's fresh-target precondition; the model
still needs an explicit schema-conversion and rollback transition before a
digest-changing publication can be claimed.

## Failed evidence retained

All precursor evidence remains under `results/` and is excluded from the
completion claim:

- `split-v2-target-preflight-20260821a` failed because the verifier rejected
  the previously unknown 2080-by-16,386 map tuple;
- `split-v2-target-preflight-20260821b` failed because two concurrent 32 MiB
  target maps exhausted the 512 MiB guest and also exposed a stale expected
  verifier-log string;
- `split-v2-target-preflight-20260821c` was the first diagnostic completion at
  768 MiB; and
- the clean committed `split-v2-target-final-20260821a` run reached the new
  target marker, E3, and `EBPFOS_TEST_PASS`, but the runner correctly failed it
  because a kernel diagnostic split the required real streaming marker.

Parent commit `d1b835a1d4ad36095a58fe19007dcc56d72a48ff` makes the real
streaming oracle one atomic `/dev/kmsg` record.  The canonical memory default
is now 768 MiB because the experiment deliberately keeps source and target
maps resident together before cutover.

## Canonical KVM evidence

With both worktrees clean and equal to their remote-tracking revisions, the
passing command was:

```sh
EBPFOS_ADMISSION_PROFILE=fault-test \
  RUN_ID=split-v2-target-final-20260821b \
  make KERNEL_OUT=.build/kernel-x86_64-fault-split-v2-target-final-20260821a \
  kvm-test
```

Raw evidence is preserved under
`results/split-v2-target-final-20260821b/`.  `status.json` records `completed`
with exit code zero.  `source.json` records clean parent revision
`d1b835a1d4ad36095a58fe19007dcc56d72a48ff`; `kernel.json` records clean
kernel revision `0ee3a646d2b4aa13153637f05dfffe5477ace451` and Linux release
`7.1.8-g0ee3a646d2b4`.  The kernel image SHA-256 is
`fa1f2a9d024f451a98d285eb2a2e2be4aab8089115d288794731c891fac4c592`,
the initramfs SHA-256 is
`7c997f9015d5dd33fca7a452245f29935588952c384e28c252c8044435fa2b2a`,
and raw stdout SHA-256 is
`4f34cfe0d89d03889bf10bd83a27085921205fc3ab304409746a995f87213b6b`;
stderr is empty.

The guest detected real KVM.  The atomic real streaming marker and new target
marker were intact.  The historical E3 gate reported
`marker=334e55524f534642`, `marker_observed=1`, and
`fault_attempt_commits=0`; E4 and retirement reported no native-body delta;
and the run ended with `EBPFOS_TEST_PASS`.  The independent TSC/watchdog
instability warning recurred, but no required oracle was absent and no guest
failure marker appeared.

## Boundary and next step

Fresh target grants are still dormant.  There is no adapter interpreter in the
checkpoint path, no 1 KiB-to-2 KiB conversion, no validation of converted
target maps, no post-conversion rollback cut, and no epoch-5 publication.

The next narrow obligation is to extend the private checkpoint-restore ABI to
accept the sealed adapter FD plus both target admissions.  Restore must validate
and atomically claim all three objects, execute a verifier-friendly bounded
1 KiB-extent to 2 KiB-extent import into the private targets, prove exact
visible bytes, frontier, and sequence under `AlphaV2`, and destroy every
candidate after deterministic failures immediately after conversion and after
reply copyout.  Only the final reversible graph publication may consume the
grants and linearize every in-flight operation wholly before or after epoch 5.
