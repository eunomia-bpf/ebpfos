# Step 0003 plan review

## Disposition

APPROVE for implementation.  Three serial internal security/formal reviews,
an independent runtime review, a compiler executability review, and read-only
Kimi/Grok CLI attacks were completed.  The plan was revised after every
load-bearing counterexample.  This verdict approves the experiment design, not
the unimplemented mechanism or its claims.

## Review history

### Internal formal/security round 1

BLOCK:

- frozen map did not by itself imply exclusive state ownership;
- policy activation could race a legacy transaction commit;
- rotation/recovery bridge semantics were undefined;
- deterministic predecessor identity was mixed with one-shot grant identity;
- recovery pair failure and copyout states were underspecified.

Resolution:

- SEAL reuses and rechecks the existing provider-owner/program-user/external-
  writer mechanism and adds direct-execution/second-writer mutants;
- one publish gate linearizes activation, legacy/admitted commits, claims, and
  acquisition;
- deterministic content digest and kernel grant ID are separate;
- recovery pair state and copyout rollback are explicit;
- current-policy descriptors carry exact predecessor policy/content bridges.

### Internal formal/security rounds 2 and 3

BLOCK:

- production-root to test-root rotation had no signer/realm rule;
- concurrent SEAL could copy out two apparent successes;
- native enrollment either lost the same live inode/OFD or allowed an
  identityless managed route after activation.

Resolution:

- each boot has one signer/root/realm; production and fault-test use separate
  kernels, and policy rotation is same-root/same-realm only;
- UNLABELED -> SEALING reserves identity before copyout, with rollback on
  EFAULT and only infallible steps afterward;
- complete mediation is scoped to the managed-object set.  The app first holds
  an ordinary unmanaged Linux inode/OFD; policy-time FILE_ENROLL is the atomic
  transition to NATIVE_OPEN on that same object, with an exact signed and
  recomputed native-bootstrap identity.

The managed-set resolution is an explicit scope boundary rather than the
alternative NATIVE_FENCED design.  The runtime reviewer independently
confirmed this boundary closed the native contradiction.

### Runtime review

BLOCK:

- active BPF calls and recovery retire could still pass through identityless
  LEGACY state;
- the old recovery ARM publishes and then copies to userspace;
- policy must be rechecked at internal E4 publication.

Resolution:

- NATIVE_OPEN and BPF_OPEN are distinct; every provider invocation captures a
  referenced binding, and retire returns E4 to BPF_OPEN;
- new input-only RECOVERY_ARM_V2 performs no post-publication copyout; old ARM
  is rejected under enforcement;
- all ordinary/recovery publications and internal E4 replacement share the
  policy/publish gate.

### Component compiler review

Initial verdict BLOCK, final verdict APPROVE after:

- freezing exact 256-byte policy and 1024-byte component wire records;
- separating host policy, policy-record, executable, ELF, and map identities;
- defining the exact kernel load-digest transform;
- fixing create -> initialize -> freeze -> load -> seal order;
- making map initialization a generated input;
- requiring a private canonical package DAG and separate production/test
  roots, realms, directories, and initramfs paths.

### Kimi CLI review

BLOCK on the pre-revision plan because old file replacement/recovery and
straddling commits remained open, struct-ops did not name its gate, cross-
generation predecessor behavior was ambiguous, the generic system keyring was
too broad, and digest/map layouts lacked precision.

Resolution: all old paths and execution are gated; struct-ops `reg/update` are
named; bridges carry both policy and content identity; a one-certificate
dedicated keyring is used; both BPF instruction normalization and ARRAY state
serialization are exact.

### Grok CLI review

BLOCK on the pre-revision plan because check-then-claim, DRAINING acquisition,
SEALING map recheck, and the recovery KVM oracle were not linearizable or
directly observable.

Resolution: validate+claim is one gate critical section; DRAINING acquisition
drops the gate before waiting and retries; predecessor inspection remains
available only to administrative migration; map ownership is reproved at
SEAL/publish; KVM status exposes waiters and per-generation execution; the
second boot also uses component-gen E2/E3/E4 rather than direct Stage-B ELF.

## Remaining explicit boundaries

- PKCS#7, SHA-256, the BPF verifier, and kernel C correspondence are trusted,
  not proved by the bounded model.
- Root rotation and cross-reboot policy rollback require a later persistent
  trust/monotonicity mechanism.
- Objects outside FILE_ENROLL remain ordinary donor Linux objects.
- Passing Step 0003 establishes admission for the managed file-provider slice,
  not zero native C or complete OS migration.
