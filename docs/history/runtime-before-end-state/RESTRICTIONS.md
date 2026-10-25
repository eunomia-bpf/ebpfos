# L1 restriction audit

The stock BPF verifier checks programs and root controls admission and
publication. L1 adds only the rules needed to maintain a typed call frame, an
exclusive state lease and an atomic per-handle epoch. A row marked Removed is
no longer an admission or verifier restriction.

| Restriction | Where | Property or result |
| --- | --- | --- |
| Root-only admission, gate control and publish | `ebpfos/admission.c`, `core.c`, `executor_root.c` | **Keep — privilege and epoch atomicity.** An unprivileged holder of a control FD cannot change a migration gate or publish a bundle. |
| Root-only read of admission information | Former `ebpfos/admission.c` checks | **Removed — none.** Possession of the admission FD permits read-only status and counters; sealing and publication still require root. |
| Component call ABI and actual program type | `ebpfos/admission.c` | **Keep — typed dispatch.** The root admits either a sleepable syscall provider with a 304-byte frame or a non-sleepable raw-tracepoint provider with a read-only 96-byte frame. |
| Typed component frame bounds and input/output permissions | `bpf/syscall.c`, `bpf/verifier.c` | **Keep — memory safety.** The verifier limits component context reads and writes to the 304-byte frame. |
| Exclusive lease of every state map referenced by a provider | `bpf/syscall.c`, `ebpfos/admission.c` | **Keep — state exclusivity.** Foreign programs, userspace writers/mappings and indirect map aliases cannot mutate leased state. A seal can name every map FD used by the provider. |
| Zero request flags and inactive map FD fields at seal | Former `ebpfos/admission.c` check | **Removed — none.** Only the active map FD form is read; the actual program map set is still leased. |
| Precheck for a null counted-map pointer | Former `ebpfos/admission.c` check | **Removed — none.** The bounded `memdup_user` copy already rejects an invalid pointer before any map lookup. |
| Synthetic grant IDs and duplicate program-ID checks in a package | Former `ebpfos/admission.c` staging path | **Removed — none.** The admission FD identifies the one-shot grant; duplicate grant pointers are rejected before staging. The old ID output slot is zero. |
| Zero expected-epoch field on an unflagged root call | Former `ebpfos/executor_root.c` check | **Removed — none.** The epoch is compared only when the call requests that comparison. |
| Zero unknown root-call flag bits | Former `ebpfos/executor_root.c` check | **Removed — none.** Only the `EXPECT_EPOCH` bit has behavior; other bits do not change dispatch. |
| Per-handle quiesce, drain, compare-and-publish, retirement and abort | `ebpfos/component_graph.c`, `executor_root.c` | **Keep — epoch atomicity.** Calls pin one bundle; migration waits for old calls; abort reopens the old epoch. |
| Strictly increasing published epoch | `ebpfos/executor_root.c` | **Keep — epoch identity.** A later publication cannot reuse an epoch that a caller or publisher already observed. |
| Exactly one epoch increment per publication | Former `ebpfos/executor_root.c` check | **Removed — none.** The expected epoch comparison and a strictly greater target preserve publication order even across gaps. The runtime API and CLI expose an explicit target epoch. |
| Bounded publish request and distinct role IDs | `ebpfos/executor_root.c` | **Keep — memory safety and unambiguous dispatch.** The ioctl copies at most 64 roles and routes each role once. |
| Revalidating a computed variable-length publish size | Former `ebpfos/executor_root.c` helper | **Removed — none.** The ioctl copies the fixed 64-slot struct, then validates `role_count` before reading any role. |
| Zeroed reserved publish fields and unused role slots | Former `ebpfos/executor_root.c` checks | **Removed — none.** The bounded ioctl reads only `role_count` entries; other bytes have no dispatch meaning. |
| Matching input version on root publication | Former `ebpfos/executor_root.c` check | **Removed — none.** The fixed-size ioctl reads the bounded role bundle and its active fields; the version slot does not select a layout. |
| Test-only publish failure flag and orphaned KUnit suite | Former `ebpfos/executor_root.c` code | **Removed — none.** The suite had no Kconfig option; fault injection belongs in user-run admission/migration tests. Publish flags are ignored. |
| Nonzero role and method keys | Former root call and native route checks | **Removed — none.** Zero is an ordinary role or method key; the handle, role bundle and typed frame still determine dispatch. |
| Nonzero userspace contract ID | Former `runtime/link/ebpfos_runtime.c` registration check | **Removed — none.** The registry treats contract IDs as opaque keys; zero has no sentinel role. |
| Component `BPF_PROG_TEST_RUN` refusal | Former `bpf/syscall.c` branch | **Removed — none.** Privileged diagnostic runs use the stock path. |
| Component `BPF_PSEUDO_BTF_ID` and used-BTF refusal | Former `bpf/verifier.c` branches | **Removed — none.** Stock BTF/verifier checks apply. |
| Policy capability/effect ceilings, authority monotonicity and KOperation semantic identity | Former admission, root and verifier checks | **Removed — none.** Root chooses providers; registered L1 kfuncs bound their effect surface. |
| Meta publisher type, frozen manifest maps, publisher/import digests, admission identity snapshot and special helper/subprogram bans | Former load/admission/verifier/root path | **Removed — none.** Root publishes a bounded role bundle directly by ioctl. |
| Policy activation, record generation and digest freshness as admission prerequisites | Former admission seal/stage checks and policy ioctls | **Removed — none.** Root seals and publishes directly; the unused policy ioctl handlers and UAPI were deleted. |
| Descriptor hashing, named identity/resource/budget metadata, and per-role authority/schema/digest snapshots | `include/uapi/linux/ebpfos.h`; former admission/root code | **Removed — none.** Metadata bytes are reserved in the unchanged 1024-byte wire layout; they no longer affect routing or publication. |
| Descriptor magic, format version and declared sizes | Former `ebpfos/admission.c` checks | **Removed — none.** The ioctl fixes the 1024-byte layout; the active ABI, program type and frame size still select typed dispatch. |
| Legacy descriptor domain/use and duplicate route-use checks | Former `ebpfos/admission.c`, `fops_route_dispatch.c`, `irq_route_dispatch.c` checks | **Removed — none.** Admission and both routes already check the actual typed provider program. |
| Binding-kind tag and duplicate component check at publication | Former `ebpfos/admission.c`, `executor_root.c` | **Removed — none.** Every admission grant already owns a BPF provider checked at seal; there is no other binding constructor. |
| Digest and never-incremented map-rehash output fields | `include/uapi/linux/ebpfos.h`, `ebpfos/admission.c` | **Removed — none.** Their ioctl slots remain reserved and zeroed; program/map IDs and invocation counters remain live. |
| Userspace load-image SHA-256 measurement | Former `cmd/ebpfos-elf.c`, `cmd/ebpfos-sha256.c` | **Removed — none.** No admission or publication path consumes the digest; instruction counts and verifier diagnostics remain available. |
| Zero-filled output fields and matching input version on read-only admission info requests | Former `ebpfos/admission.c` checks | **Removed — none.** The fixed-size ioctl reads only the admission FD and overwrites every output field, including the layout version. |
| Self-declared component, predecessor, contract, schema and authority digest requirements | Former descriptor validation | **Removed — none.** These fields are not kernel authentication. Migration may still check its own schema. |
| Exact component flags, attachment fields, descriptor instruction/stack/profile limits | Former load/admission rules | **Removed — none.** The stock verifier handles load options and resources; the component bit still selects the typed ABI. Former descriptor flags, code format and verifier profile are reserved wire bytes. |
| Exact ARRAY/frozen map shape and map measurements | Former admission rules | **Removed — none.** The lease follows the actual map object rather than its declared hash or shape. |
| Separate attach/bind-map bans | Former BPF hooks | **Removed as separate rules.** Reachability of a leased state map is checked by the lease. |
| One global active slot and same role set on replacement | Former root path | **Removed — none.** Each stable handle owns an independent bundle; a replacement may change roles. |
| Legacy graph transaction's digest, authority and exact-identity checks | Former `ebpfos/component_graph.c` and admission transaction APIs | **Removed — none.** No callers remained after per-handle root publication; only its generic gate and active root stage/consume/burn path are retained. |

The process call entry uses a verified sleepable syscall program; the IRQ ABI
uses a verified non-sleepable raw-tracepoint program. These are call-context
requirements, not a second verifier policy. The current service kfunc set is
sleepable and registered only for syscall providers; ordinary safe helpers
remain available to either program type.
