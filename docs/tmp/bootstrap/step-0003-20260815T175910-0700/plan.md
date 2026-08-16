# Step 0003: kernel-enforced component admission

## Outcome

Close the gap between the host component compiler and the running kernel.  A
provider that was merely accepted by the BPF verifier must not be publishable
as an eBPFOS component.  Publication must require a kernel-measured, signed,
one-shot capability that binds the exact program, state map, contract,
authority, policy generation, and predecessor transition.

Complete mediation in this step is explicitly over the managed-object set,
whose membership begins at FILE_ENROLL.  Ordinary Linux objects outside that
set remain donor objects; policy activation alone does not falsely relabel all
Linux execution as admitted components.  The terminal project goal remains to
grow the managed set until no reachable native donor code remains.

This step is a prerequisite for progressive Linux extinction.  It does not
claim that the current file component is the whole OS, that C semantics have
been proved, or that policy rollback is durable across reboot.

## Current falsifier

The host compiler emits deterministic, audited V1/V2 BPF objects, but reports
`runtime_enrollment_complete:false`.  The file replacement path currently
accepts independent `prog_fd` and `map_fd` values and checks only the BPF
provider profile, one frozen ARRAY map, and the V1/V2 tuple.  Therefore a
privileged loader can hand-write another verifier-safe program, call
`BPF_PROG_LOAD`, and publish it without the compiler policy, contract, schema,
authority, or artifact identity.

The old graph, object, and struct-ops mutation paths are independent bypasses.
Until they are converted, enabling secure component mode must make those
legacy mutation APIs fail closed.

The previous Stage-B KVM run also used directly compiled V1/V2 objects rather
than the hermetic component-compiler objects.  It remains valid evidence for
the live replacement and recovery mechanism, but not for a compiler-to-kernel
admission chain.

## Hypothesis

Given a kernel-pinned trust root and an active policy generation, no userspace
principal--even one able to load BPF and administer eBPFOS--can publish a
provider unless all of the following refer to the same immutable objects:

1. a root-signed canonical component descriptor;
2. the kernel's full normalized BPF load-image digest;
3. the exact exclusive, frozen state map and its initial digest;
4. the contract, ABI, schemas, authority ceiling, and resource budgets;
5. an authorized predecessor transition; and
6. a fresh one-shot admission capability.

A successful publication is linearizable with policy rotation and consumes
the capability exactly once.  A rejected or interrupted attempt leaves the
route, state, epoch, and capability ownership in one well-defined state.

## Threat model

The attacker may control the loader, all userspace buffers and files, file
descriptor numbers, scheduling, crashes, and old signed packages.  It may hold
`CAP_BPF` and `CAP_SYS_ADMIN`.  It may race admission, rotation, replacement,
and close/reuse operations.

The attacker may not modify a locked-down kernel, replace the kernel-pinned
root key, break the BPF verifier or cryptography, or write arbitrary kernel
memory.  Cross-reboot rollback resistance is out of scope until a TPM NV,
authenticated EFI variable, or remote monotonic witness is integrated.  This
step proves only within-boot policy monotonicity.

## Trust and identity model

The kernel parses neither JSON nor ELF.  The compiler/package pipeline emits a
fixed-size, explicitly little-endian, reserved-zero descriptor.  A detached
PKCS#7 signature covers:

```text
"eBPFOS-admission-v1\0" || descriptor_bytes
```

Policy activation uses an independent fixed-size record signed over
`"eBPFOS-policy-v1\0" || policy_record`.  Its
`policy_record_digest` is SHA-256 over those same domain-separated bytes and is
not stored inside the record.  Besides realm, generation, previous record
digest, and canonical host-policy hash, the record carries the allowed
domain/profile masks, capability/effect ceilings, static and verifier
instruction limits, stack/context/map/call budgets, and an explicit test-only
bit.  The kernel can therefore enforce numeric/bitset subsets without parsing
the host policy.  The signing authority must issue exactly one zero-predecessor
genesis per realm; the test realm is distinct from the production realm.

The kernel verifies it only against a dedicated, read-only eBPFOS keyring; the
caller cannot select a user or generic system keyring.  `EBPFOS_TRUSTED_KEYS`
names the certificate list compiled into that keyring.  For KVM, the build
creates isolated ephemeral production-simulation and fault-test roots under
ignored `.build/admission/`, builds a separate kernel for each root/realm, and
records each fingerprint.  Each v1 kernel keyring contains exactly one
certificate; root rotation is deliberately unsupported in this format.
Private key material never enters the guest or git.  Production uses one
operator-supplied certificate and offline signer, and a production kernel does
not contain the fault-test root.

The descriptor contains, at minimum:

```text
magic, format_version, header_size, total_size, flags, reserved
realm_id, policy_generation, policy_record_digest, host_policy_sha256
component_id, component_version, provider_type_id, transition_id
domain, use, code_format, verifier_profile
contract_sha256, interface_sha256, authority_sha256
capability_mask, effect_mask
abstract_schema_sha256, concrete_schema_sha256, runtime_schema_u64
abi_id, abi_version, context_size
prog_type, semantic_prog_flags, exact_insn_count
max_verified_insns, max_stack_depth, max_ctx_offset, max_tail_calls
max_map_bytes, max_call_bytes
attested_elf_sha256
load_image_sha256
initial_map_sha256
predecessor_policy_generation, predecessor_policy_record_digest
predecessor_content_sha256
resource_count and bounded exact resource descriptors
```

Freeze the v1 wire ABI before implementation.  Every multi-byte field below is
little-endian, every reserved byte must be zero, and the kernel requires exact
sizes.  `provider_type_id` is a signed contract type; the kernel separately
mints runtime provider/grant instance IDs.

```c
#define EBPFOS_POLICY_RECORD_V1_SIZE       256U
#define EBPFOS_COMPONENT_DESC_V1_SIZE     1024U
#define EBPFOS_ADMISSION_MAX_RESOURCES       1U
#define EBPFOS_ADMISSION_MAX_SIGNATURE   16384U

struct ebpfos_policy_record_v1 {                 /* offset, size */
        __u8   magic[8];                         /*   0,   8 */
        __le16 format_version;                   /*   8,   2 */
        __le16 header_size;                      /*  10,   2 */
        __le32 total_size;                       /*  12,   4 */
        __le32 flags;                            /*  16,   4 */
        __le32 domain_mask;                      /*  20,   4 */
        __u8   realm_id[16];                     /*  24,  16 */
        __le64 generation;                       /*  40,   8 */
        __u8   previous_record_digest[32];       /*  48,  32 */
        __u8   host_policy_sha256[32];           /*  80,  32 */
        __le64 verifier_profile_mask;            /* 112,   8 */
        __le64 capability_ceiling;               /* 120,   8 */
        __le64 effect_ceiling;                   /* 128,   8 */
        __le32 max_static_insns;                 /* 136,   4 */
        __le32 max_verified_insns;               /* 140,   4 */
        __le32 max_stack_depth;                  /* 144,   4 */
        __le32 max_context_size;                 /* 148,   4 */
        __le32 max_resources;                    /* 152,   4 */
        __le32 reserved0;                        /* 156,   4 */
        __le64 max_map_bytes;                    /* 160,   8 */
        __le64 max_call_bytes;                   /* 168,   8 */
        __u8   kernel_abi_sha256[32];            /* 176,  32 */
        __u8   native_bootstrap_sha256[32];      /* 208,  32 */
        __u8   reserved[16];                     /* 240,  16 */
};

struct ebpfos_resource_desc_v1 {                 /* offset, size */
        __le32 kind;                             /*   0,   4 */
        __le32 flags;                            /*   4,   4 */
        __le32 map_type;                         /*   8,   4 */
        __le32 key_size;                         /*  12,   4 */
        __le32 value_size;                       /*  16,   4 */
        __le32 max_entries;                      /*  20,   4 */
        __le32 map_flags;                        /*  24,   4 */
        __le32 reserved0;                        /*  28,   4 */
        __le64 map_extra;                        /*  32,   8 */
        __le64 logical_bytes;                    /*  40,   8 */
        __le64 canonical_bytes;                  /*  48,   8 */
        __u8   reserved[40];                     /*  56,  40 */
};

struct ebpfos_component_desc_v1 {                /* offset, size */
        __u8   magic[8];                         /*   0,   8 */
        __le16 format_version;                   /*   8,   2 */
        __le16 header_size;                      /*  10,   2 */
        __le32 total_size;                       /*  12,   4 */
        __le32 flags;                            /*  16,   4 */
        __le32 domain;                           /*  20,   4 */
        __le32 use;                              /*  24,   4 */
        __le32 code_format;                      /*  28,   4 */
        __le32 verifier_profile;                 /*  32,   4 */
        __le32 reserved0;                        /*  36,   4 */
        __u8   realm_id[16];                     /*  40,  16 */
        __le64 policy_generation;                /*  56,   8 */
        __u8   policy_record_digest[32];         /*  64,  32 */
        __u8   host_policy_sha256[32];           /*  96,  32 */
        __u8   component_id[16];                 /* 128,  16 */
        __le64 component_version;                /* 144,   8 */
        __le64 provider_type_id;                 /* 152,   8 */
        __le64 transition_id;                    /* 160,   8 */
        __le64 predecessor_policy_generation;    /* 168,   8 */
        __u8   predecessor_policy_digest[32];    /* 176,  32 */
        __u8   predecessor_content_digest[32];   /* 208,  32 */
        __u8   contract_sha256[32];              /* 240,  32 */
        __u8   interface_sha256[32];             /* 272,  32 */
        __u8   authority_sha256[32];             /* 304,  32 */
        __u8   abstract_schema_sha256[32];       /* 336,  32 */
        __u8   concrete_schema_sha256[32];       /* 368,  32 */
        __u8   attested_elf_sha256[32];          /* 400,  32 */
        __u8   load_image_sha256[32];            /* 432,  32 */
        __u8   initial_map_sha256[32];            /* 464,  32 */
        __le64 abi_id;                           /* 496,   8 */
        __le32 abi_version;                      /* 504,   4 */
        __le32 context_size;                     /* 508,   4 */
        __le64 runtime_schema_u64;               /* 512,   8 */
        __le64 capability_mask;                  /* 520,   8 */
        __le64 effect_mask;                      /* 528,   8 */
        __le32 prog_type;                        /* 536,   4 */
        __le32 semantic_prog_flags;              /* 540,   4 */
        __le32 exact_insn_count;                 /* 544,   4 */
        __le32 max_verified_insns;               /* 548,   4 */
        __le32 max_stack_depth;                  /* 552,   4 */
        __le32 max_ctx_offset;                   /* 556,   4 */
        __le32 max_tail_calls;                   /* 560,   4 */
        __le32 resource_count;                   /* 564,   4 */
        __le64 max_call_bytes;                   /* 568,   8 */
        struct ebpfos_resource_desc_v1 resource; /* 576,  96 */
        __u8   reserved[352];                    /* 672, 352 */
};
```

`static_assert` checks every size and security-relevant offset in kernel,
component generator, and a userspace C parity test.  V1 requires exactly one
resource; unused extensibility is zero rather than silently ignored.

The policy's native-bootstrap digest is independently recomputed as
`SHA256("eBPFOS-native-file-v1\0" || realm_id || host_policy_sha256 ||
kernel_abi_sha256 || native_contract || native_interface || native_schema ||
native_authority)`.  It deliberately excludes the policy record digest to
avoid a hash cycle.  The signed policy must set `ALLOW_NATIVE_BOOTSTRAP`; the
kernel refuses enrollment if its compiled contract/ABI constants do not
reproduce the field.

The whole-ELF hash is a signed provenance assertion; the kernel cannot
recompute it and must not call it measured identity.  Executable identity is
the full 32-byte `prog->digest`.  Linux computes it before map resolution and
verifier rewrites: at each canonical map `ldimm64`, it preserves
`BPF_PSEUDO_MAP_FD` and zeroes both 32-bit immediates, then hashes every BPF
instruction byte.  The compiler must perform exactly that transform at the
single audited `R_BPF_64_64` relocation and record the resulting SHA-256.  It
is a canonical pre-resolution load-image identity, not a digest of JIT native
bytes or the verifier-rewritten program.

The initial map digest is recomputed in-kernel only after confirming the exact
map pointer, owner, frozen state, BTF absence, and tuple.  For the current ARRAY
profile its canonical serialization is the raw `elem_size * max_entries`
payload in ascending key order, including slot padding, exactly matching
`array_map_get_hash()`.  The V1/V2 value sizes are already 8-byte aligned.  The
provider-owner lock must simultaneously prove that the candidate is the sole
program consumer and that there are no map-in-map, iterator, or other external
writers.  Existing provider restrictions must continue to reject test-run,
generic attach, struct-ops/tail-call use, and any later second program.

The current file profile permits exactly one map.  The wire format is bounded
so later profiles can admit multiple typed resources without changing the
trust model.  A new resource type must define its own canonical serialization
before it can be admitted.

## State machines

Policy state includes the one compiled signer fingerprint:

```text
INACTIVE(root_fp)
  -- ACTIVATE(root-signed realm=r, epoch=1, prev=0)
      --> ACTIVE(r, root_fp, 1, hash)
ACTIVE(r, root_fp, e, h)
  -- ROTATE(same root, same realm, epoch>e, prev=h)
      --> ACTIVE(r, root_fp, e', h')
```

Policy activate/rotate, every legacy publication, every call acquisition,
every admission claim, and every admitted publication share one kernel
publish gate.  Activation first requires zero live unadmitted BPF bindings.
Rotation is rejected with `EBUSY` while any ordinary or recovery transaction
owns a staged grant.  Thus commit-first publishes a complete old-generation
binding; rotate-first makes unclaimed grants stale.  At rotation, an active
old-generation binding enters DRAINING: calls acquired before the rotation
linearization point may finish, while later application acquisitions block and
cannot execute it.  Administrative export/migration may build the explicitly
signed bridge successor.  Publishing that current-generation successor opens
acquisition and wakes waiters.  A descriptor is valid only when its signer
class, realm, and current policy match the active tuple; its bridge names the
old policy generation/hash and content digest exactly.

The gate protocols are exact:

- SEAL requires ACTIVE and snapshots `(root_fp, realm, generation,
  record_digest)` under the gate; every descriptor field must equal that
  snapshot before the grant is installed.
- Ordinary BEGIN, like recovery BEGIN, holds the gate continuously while it
  validates policy/predecessor/route identity and changes FRESH to STAGED.
  There is no check-then-claim window in which rotation can win.
- Call acquisition captures a referenced binding under the gate.  On
  DRAINING or policy mismatch it drops the gate, waits on the route generation
  queue, and retries; it never sleeps while holding the publish gate and never
  executes the rejected snapshot.
- DRAINING remains the unique current predecessor for administrative
  migration checks, but is not executable by a newly acquired application,
  shadow, import/export, or replay call.  The only legal publication from it
  is the exact current-policy bridge named above.
- STAGED_RECOVERY contributes to the same staged count used by ROTATE.

Program identity is set once after verifier acceptance:

```text
UNLABELED -- reserve after verification/measurement --> SEALING
SEALING -- successful copyout + infallible fd_install --> SEALED
SEALING -- copyout fault --> UNLABELED
SEALED cannot be relabeled; program destruction releases its sealed metadata.
```

Publication authority is a separate anon-inode capability:

```text
FRESH -- claim for a transaction --> STAGED
STAGED -- successful atomic publish --> CONSUMED
STAGED -- any abort/failure --> BURNED
```

`STALE` is the effective query state `FRESH && grant.policy != active_policy`;
it is never claimable and need not be eagerly written into every grant at
rotation.

An admission FD owns immutable references to the exact program and map plus a
copy of the measured descriptor.  Closing or reusing the original program/map
FDs cannot change the binding.  Any transaction that reaches the claim point
burns the grant on failure; validation before that point leaves it fresh.
Retry after a claimed migration requires a newly loaded program and newly
issued grant.  This makes failure and replay behavior unambiguous.

The program's sealed identity prevents one program from being relabeled.  The
one-shot FD prevents one authorization from being published twice.  Keep two
identities separate:

- `content_digest = SHA256("eBPFOS-content-v1\0" || descriptor_bytes)` is
  deterministic and excludes the PKCS#7 encoding, FD numbers, object pointers,
  and kernel nonce.  Signed predecessor fields refer to this digest.
- `grant_id` is a fresh kernel-minted instance ID with the FRESH/STAGED/
  CONSUMED/BURNED state.  It is never used as an offline predecessor.

The route/transaction stores content digest, grant ID, policy identity, and
the exact kernel object references.

Recovery pair claim first validates both grants without mutation, then locks
them in ascending `grant_id` order and atomically changes both FRESH to STAGED.
Before E3 publication, any later failure burns both.  E3 publication makes E3
CONSUMED and E4 STAGED_RECOVERY.  Successful recovery consumes E4.  Failure
after E3 publication leaves E3 consumed, burns E4, and leaves the route
explicitly FENCED/FAILED.  Duplicated admission FDs share one state object; the
transaction owns independent kernel references after claim.

`ADMISSION_SEAL` follows the normal fd-return pattern: reserve an fd and fully
verify/allocate, then under the program seal lock and map owner lock atomically
reserve `UNLABELED -> SEALING(grant)` before copyout.  The map spinlock is
released but the sleepable seal mutex remains held across copyout.  A copyout
fault reacquires the owner lock, rolls back to UNLABELED, and tears everything
down.  Success performs only the infallible `SEALING -> SEALED` and
`fd_install`, after rechecking under `map->owner_lock` that the exact provider
remains sole owner and every external-writer counter is zero.  The existing
provider-owner claim already rejects a second program/map-in-map/iterator while
SEALING; the recheck makes that dependency explicit.  The same owner fact is
reproved at publication.  Concurrent SEAL sees SEALING/SEALED and fails before
copying a success result; there is no inaccessible orphan or second grant.

## UAPI v9

Keep every existing ioctl number and struct unchanged.  Add fixed-size,
pointer-free wire records where possible and use bounded pointer/length pairs
only for PKCS#7 bytes.

1. `POLICY_ACTIVATE`: copy once; verify signed policy record against the fixed
   root; require zero predecessor for the first policy and strictly greater
   generation plus exact previous hash thereafter.
2. `POLICY_STATUS`: return realm, generation, full policy hash, root
   fingerprint, and enforcing state.
3. Existing `FILE_ENROLL` gains an enforcing-mode rule rather than a new ioctl:
   it is the linearization point at which an already-live, unmanaged tmpfs
   inode enters the managed set.  It requires `ALLOW_NATIVE_BOOTSTRAP`, an
   exact never-retired/unmanaged inode, and mints the policy's verified native
   content identity plus a kernel route-instance ID on the same inode/OFD.
4. `ADMISSION_SEAL`: accept the exact `prog_fd`, `map_fd`, descriptor, and
   signature; verify and measure; install the program's immutable identity;
   return `admission_fd`, admission ID, and full admission digest.
5. `ADMISSION_INFO`: query the immutable identity and capability state.
6. `FILE_REPLACE_BEGIN_V2`: accept `admission_fd`, expected route epoch, and
   expected current admission digest.  It must not accept independent program
   or map FDs.
7. `FILE_RECOVERY_BEGIN_V2`: validate then atomically claim distinct E3 and E4
   admission FDs and verify the complete E2 -> E3 -> E4 chain before changing
   route state.
8. `FILE_RECOVERY_ARM_V2` is input-only.  It copies all expectations before
   publication, revalidates policy/predecessor and both grants under the gate,
   and atomically publishes E3 while changing E3 STAGED -> CONSUMED and E4 ->
   STAGED_RECOVERY.  It performs no copyout; results are queried afterward.
   The old copyout-after-publish ARM ioctl is always rejected in enforcing
   mode, including for a V2 transaction.
9. Add a new file admission-status ioctl rather than changing the size of an
   existing `_IOWR` command.  Report active/candidate admission digest,
   measured program/map digests, policy generation/hash, and full contract,
   schema, and authority hashes.

Existing input-only catchup/commit/abort/retire commands may operate on a V2
transaction only after the dispatcher proves its immutable admitted marker;
the same commands reject every pre-policy/unadmitted transaction after
activation.  No legacy command is allowed to infer trust from FD shape.

The predecessor policy and content fields authorize a transition, not just a
reusable provider binary.  Native -> V1 must name the current policy record and
its exact signed/recomputed native-bootstrap content digest, and is permitted
only while the managed route is `NATIVE_OPEN` and never retired.  V1 -> V2 must
name the current V1 content and policy identity.  E3 names E2 and E4 names E3.
A valid program presented for another transition is rejected.

## Kernel invariants

1. Complete mediation: in enforcing mode, every eBPFOS execution/publication
   path consumes an appropriate admission, or fails closed.  Activation and
   every legacy commit share the publish gate.  Activation fails if a legacy
   graph, object BPF provider, file BPF route, or typed struct-ops binding is
   live; a pre-activation transaction cannot commit afterward.  Legacy graph,
   object replacement, old file replacement/recovery, and struct-ops
   registration remain available only before policy activation.
2. Identity: the descriptor load-image digest equals the full kernel digest;
   `used_maps[0]` is the exact admitted map; all tuple and lifecycle fields and
   the initial state digest match.  Under `map->owner_lock`, the provider is the
   sole program owner and all external-writer counters are zero.  Those
   invariants remain true until program destruction.
3. Authority: runtime verifier effects are a subset of the signed descriptor,
   which is a subset of the active policy ceiling.  The file profile's helper,
   context, map, and BTF restrictions remain mechanically enforced.
4. Transition: candidate predecessor equals the currently active admission at
   BEGIN and again at the publication linearization point.
5. Policy: seal and publish observe the same current realm, generation, and
   policy hash.  Rotation makes unused old grants stale, returns `EBUSY` while
   a grant is staged, and is serialized with all publications.  An already
   active component may drain but cannot authorize a new transition without an
   explicit signed bridge naming its old policy and content digest.
6. One shot: at most one transaction can claim a grant, and every claimed
   grant ends consumed or burned.
7. Atomicity: readers see either the complete old binding or complete new
   binding.  No copyout occurs after publication.
8. Lifetime: route and transaction references do not depend on user FD
   lifetime or number reuse.
9. Invocation mediation: an unmanaged Linux object is outside the explicitly
   claimed managed set.  FILE_ENROLL under policy atomically attaches the
   recomputed native-bootstrap content and enters `NATIVE_OPEN` on the same
   live inode/OFD.  `LEGACY` is allowed only before enforcement and activation
   requires no legacy managed route.  Ordinary admitted BPF routes use
   `BPF_OPEN`; recovery uses E3/E4 states.  Every application, shadow,
   import/export, replay, E3, and E4 invocation on a managed route captures a
   referenced immutable binding under the admission gate before execution.
   Recovery retire returns E4 to `BPF_OPEN`, never to identityless `LEGACY`.

## Compiler and package bridge

Extend the hermetic component compiler to derive the kernel-compatible
load-image digest from the final ELF.  At the sole relocation, change the
register byte from ordinary `r1` to `dst=r1, src=BPF_PSEUDO_MAP_FD`, preserve
the opcode/offset, and zero both `ldimm64` immediates before hashing.  Generate
deterministic descriptor bytes and a load-check record that distinguishes
signer assertions from kernel-measured fields.  Golden parity tests compare
the host digest with the running kernel's full digest for both V1 and V2.

The loader must read the ELF into one private immutable buffer and use that
same snapshot for ELF validation, whole-ELF hashing, relocation, and load.  The
only valid state order is `create map -> initialize every declared byte ->
freeze map -> load provider -> seal admission`; the verifier already requires
freeze before provider load.  It then passes only the returned grant to
replacement.

Initialization is a generated artifact, not an unsigned convention.  The
production package declares the all-zero V1/V2 images; the test package
declares all-zero E4 plus E3's exact forensic config slot and zero remainder.
Component-gen and the loader consume the same canonical init specification,
derive the raw ARRAY image/hash independently, and the kernel recomputes it
before SEAL.  A package never supplies only an unexplained digest.

The deterministic KVM build order is: generate isolated keys/certificates;
generate and audit canonical BPF objects; derive policy/descriptor DAG and
initial-map/load-image digests; sign the fixed binary records; build the kernel
with the public certificate list; then package those exact objects, records,
signatures, and checksums into the initramfs.  Every stage is written to a
private temporary directory and atomically published only after all hashes and
signatures pass.

The initramfs build consumes a generated package DAG--policy record/signature,
descriptors/signatures, load checks, and the exact audited objects--and fails
if direct V1/V2 objects are present at their runtime paths.  E3 fault and
intentionally lossy providers belong to a separate test realm, trust root,
policy, signing path, and package directory.  The production policy inventory
and production kernel trust bundle must reject them.

## Implementation boundary

- `kernel/ebpfos/admission.c` owns the dedicated keyring, policy/publish gate,
  policy state, program seal, grant anon-inode, staged count, legacy-binding
  count, and fixed-record validation.  Signature and descriptor buffers are
  bounded and copied once.
- `include/linux/bpf.h` holds only the set-once program identity pointer; the
  existing provider owner/program-user/external-writer mechanism remains the
  authoritative map exclusivity mechanism and is rechecked by SEAL.
- `core.c` dispatches the new ioctls and gates legacy graph BEGIN/SET/COMMIT/
  RUN, object mutation, old file replace/recovery, and all publication paths.
  Every legacy COMMIT rechecks under the same publish gate, so a transaction
  cannot straddle activation.
- `ops.c` checks the gate inside the eBPFOS struct-ops `reg` and `update`
  callbacks, not merely at `/dev/ebpfos`.  Activation sees the registry's live
  binding count and fails with `EBUSY` until it is empty.
- `file.c` consumes binding objects rather than resolving independent user
  program/map FDs.  BEGIN and COMMIT check the current policy and exact
  predecessor under the publish gate; recovery claims its pair in fixed grant
  order.  It adds `BPF_OPEN`, snapshots the binding for every provider call,
  and never routes a BPF provider through LEGACY.  It adds `NATIVE_OPEN` and
  makes active-policy FILE_ENROLL mint the explicitly named bootstrap identity
  on an unmanaged but already-open inode; any pre-policy managed route counts
  as legacy and must be gone before activation.
- The object and graph paths do not gain partial admission support in this
  step: after activation their old BPF mutation and execution paths fail
  closed.  Admission-aware v2 interfaces are subsequent subsystem work.

## Formal model

Add a bounded admission model composed at the existing migration `Ready ->
Publish` and call `Acquire` boundaries.  Check:

- trusted-root provenance and active policy equality;
- executable/map/contract/authority identity;
- complete mediation under enforcing mode;
- one-shot claim and no double publication;
- exact predecessor and non-amplifying authority;
- policy rotation versus seal/stage/publish linearization;
- FD close/reuse irrelevance;
- abort/crash leaves old route or complete new route;
- recovery E3/E4 pair is all-or-nothing.

Mutants must independently remove every premise.  The model does not prove
PKCS#7, SHA-256, the verifier, C correspondence, liveness, or cross-reboot
monotonicity.

## Real KVM experiment

Run on `/dev/kvm` with at least four vCPUs.  Record kernel, initramfs,
component-gen object, descriptor, signature, policy, root certificate, and
result hashes.

Positive path:

1. Finish legacy bootstrap tests and remove every legacy managed binding.
   Create the tmpfs file, open the four independent OFDs, start the unmodified
   BusyBox processes, and hold them at an application barrier while the object
   is still ordinary unmanaged Linux.
2. Activate the signed production policy, call FILE_ENROLL on that same live
   inode/OFD, verify the exact NATIVE_OPEN content identity, and release the
   barrier.  No inode, PID, or OFD is recreated.
3. Load and seal the canonical component-gen V1 and V2 artifacts, then preserve
   the same live inode and four BusyBox processes/OFDs across NATIVE_OPEN -> V1
   -> V2.
4. Close original prog/map/descriptor FDs after seal and prove replacement
   still succeeds through the admission capability.
5. Run recovery in a second fresh KVM boot whose kernel contains only the
   fault-test root.  Install test-realm generation 1 and reach E2, then rotate
   under the same realm/root to generation 2.  Post-rotation application calls
   must wait while an administrative E3 descriptor explicitly bridges from
   the generation-1 E2 content; E4 names E3.  Repeat the existing E2 -> E3 ->
   fresh E4 fault/recovery oracle.  Rotation while the recovery pair is staged
   must return `EBUSY`.
6. Match every full digest and policy generation in kernel status to the
   package and preserve all Stage-B exactly-once, state, identity, retirement,
   and no-fatal-log checks.

The recovery boot uses component-gen canonical E2, E3, and E4 objects and
signed test descriptors from its private package DAG.  Its initramfs build
rejects Stage-B direct objects at runtime paths just as the production boot
rejects direct V1/V2.  Kernel status digests must match the packaged bytes.

Drain is checked as state, not elapsed time: status must show DRAINING and at
least one post-rotation waiter; its execution counter remains zero until the
bridge publication.  The pre-rotation call completes under the old content/
generation.  Publication installs the sole new binding, wakes the waiter, and
increments exactly one new-generation execution counter.  Any early execution
fails the run.

Negative path: each failure must preserve route epoch, admission digest,
content, and transaction state.

- verifier-valid hand-written provider without admission;
- unsigned, bit-flipped, truncated, or attacker-key-signed descriptor;
- one verifier-valid instruction mutation with stale executable digest;
- wrong map pointer, tuple, initial content, or initial digest;
- a generic writer loaded before the provider, a second program loaded after
  the provider, and any direct execution attempt on the sealed provider;
- wrong policy, contract, schema, authority, use, or predecessor;
- wrong native-bootstrap digest, fake/non-tmpfs bootstrap source, duplicate
  enrollment, and any enrollment of a retired/managed route;
- a second genesis for the active realm, a wrong previous policy hash, a
  non-increasing generation, and an unauthorized test realm/root;
- descriptor buffer mutation during ioctl;
- original FD close and numeric FD reuse;
- relabel the same program; duplicate/close/reuse the grant FD; double-use or
  compete on one grant; and query every exact terminal state;
- rotate policy after seal but before claim (old grant becomes stale), and
  race rotate with a staged ordinary/recovery transaction (`EBUSY` or a
  serialized commit-first outcome only);
- acquire one call before rotation and one after: the first may drain on the
  old binding, the second must not execute until the signed bridge successor
  publishes;
- valid E3 with invalid/unadmitted E4;
- old copyout-after-publish RECOVERY_ARM on a V2 transaction;
- legacy BEGIN before activation followed by COMMIT after activation, plus
  unadmitted graph execution/mutation, object mutation, old file replace/
  recovery, and struct-ops registration/update after activation;
- an unmapped/read-only result buffer for deterministic SEAL copyout `EFAULT`,
  invalid pre-claim input, a real post-claim migration/refinement failure, and
  `SIGKILL`/control-FD close before publication.  These cover the defined
  FRESH, STAGED, CONSUMED, and BURNED boundaries without claiming exhaustive
  allocation-failure injection.

## Acceptance gate

This step passes only if all of the following are true:

- static kernel/component/compiler checks and all existing formal suites pass;
- the new admission model and premise-removal mutants pass;
- an independent security review finds no publication bypass in enforcing
  mode;
- the positive run uses the actual component-gen V1/V2 bytes;
- every negative mutant is exercised in the same real KVM kernel and fails
  closed without route/state change;
- raw logs contain explicit KVM, policy, admission, canonical-artifact,
  predecessor, one-shot, and bypass-rejection markers and no BUG/Oops/WARNING/
  panic;
- kernel and superproject trees are clean, exact hashes are recorded, and the
  kernel commit is pushed before the superproject gitlink commit.

Passing this gate establishes a kernel-enforced component identity and
publication boundary for the current file-provider vertical slice.  It is not
yet evidence that all Linux subsystems have been migrated or that the native C
nucleus has reached zero.
