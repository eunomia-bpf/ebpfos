# Evaluation

## Open research questions

| RQ | Required evidence | Status |
|---|---|---|
| RQ1: compositional replacement conditions | Machine-checked local theorem, explicit assumptions, concurrency counterexamples, and correspondence with runtime traces | Open |
| RQ2: common cross-subsystem mechanism | Stateful replacements on real filesystem, network, memory, scheduling, syscall, security, storage, and driver operations | Open |
| RQ3: Linux implementation extinction | Continuous unmodified workloads with post-cutover retired-provider count equal to zero on covered paths | Open |
| RQ4: practicality | Production workloads, strong prior systems/baselines, latency/throughput/disruption/recovery/engineering-effort results | Open |

## Bootstrap KVM preflight

The canonical entrypoint is `make kvm-test`. It must use `/dev/kvm`, the pinned
kernel submodule, real loaded BPF programs, and guest operations. Raw stdout,
stderr, command, status, kernel configuration, and commit identities belong
under `results/<run-id>/`.

Current evidence:

- The patched Linux fork built `bzImage` and `vmlinux` locally on 2026-08-15.
- The inherited source-branch Actions runs failed before guest boot because
  native BPF compilation could not find generated `bpf_helper_defs.h`.
- After correcting the generated-libbpf include path and a boundary-sensitive
  VFS test, run `bootstrap-kvm-20260815T020800Z` completed with exit code zero.
  Its raw log identifies KVM and contains `EBPFOS_SYSCALL_REPLACE_PASS`,
  `EBPFOS_SYSCALL_ROLLFORWARD_PASS`, `EBPFOS_VFS_REPLACE_PASS`,
  `EBPFOS_VFS_ROLLFORWARD_PASS`, `EBPFOS_NATIVE_BPF_GRAPH_PASS`, and the final
  `EBPFOS_TEST_PASS` oracle.
- The command, kernel identity, configuration, status, stdout, and stderr are
  preserved under `results/bootstrap-kvm-20260815T020800Z/`. The kernel identity
  is `4e9093d9b718f527f34a7cb7c0dedf9a48f18169`; the run command uses
  `-enable-kvm -cpu host`.

The bootstrap preflight is closed. This is engagement evidence, not an answer
to an RQ: its present oracles exercise decision hooks and graph loading, not
stateful implementation replacement or Linux-provider extinction.

## CELL dependency preflight

The repository now also contains a bounded CELL object runtime used to test
the nucleus protocol in isolation. A KVM preflight exercised one stable
anon-inode capability across a native callback, eBPF V1, a heterogeneous eBPF
V2 representation, and a provider fault followed by a fresh rollback epoch.
It checked the application PID, FD, inode, object ID, rights, operation
sequence, digest, and retired-provider counters.

This run is deliberately **not** an RQ3 result. A fresh experiment review
rejected that interpretation because the object and workload are project
specific, the nucleus still computes the CELL transition and schema
conversion, and the fault occurs before authoritative state mutation. The
runtime is therefore a dependency test for capability, epoch, audit, and
failure-control machinery. The hardened dirty-tree preflight passed on two KVM
vCPUs; a post-commit clean-tree rerun remains the reproducibility handoff.

## First decisive experiment: an already-open Linux file

Keep a stock, statically linked BusyBox parent appending through its already
open tmpfs FD while three workers use stable independent open-file descriptions
for the same inode. Route at the tmpfs `read_iter`/`write_iter` boundary, not
only `vfs_read()`/`vfs_write()`, so AIO and io_uring cannot bypass mediation.
Move authoritative bytes and scalar semantics to a map-backed eBPF V1 provider,
then to a physically different V2 layout, and finally through a
fault-after-private-mutation forward rollback. The guest must have multiple
vCPUs and operations must complete during state copy. A nucleus-independent
ptrace history and host checker reconstruct final bytes and reject any lost or
duplicated syscall, epoch ambiguity, authority growth, identity change,
uncovered tmpfs escape, or post-cutover entry into the retired tmpfs bodies.

### Signed authority on the live recovery path

The 2026-08-17 supporting cell replaced the claim-bearing raw-prog/map-FD
control path with a signed Native -> E2 -> faulting E3 -> fresh E4 chain. On
Will, one preflight and three canonical KVM boots passed, followed by a clean
fault-profile boot and a clean matched production control at parent commit
`9337b5fa4906a54699ce79835422e7e6db097201` and kernel commit
`96ac9a5280c4469fe9102e2622fd809239208ad1`.

The signed run consumed all three admission grants, rejected a request whose
only invalid field was the active-content digest with `EXDEV`, preserved the
same application and open FDs, matched the independent syscall/byte oracle,
retired the old provider, and embedded no private path or private-key marker in
the initramfs package. The production control retained the existing signed
package loader, V1-to-V2 schema evolution, recovery, refinement, and aggregate
pass gates. Detailed run IDs, hashes, failure analysis, and interpretation are
recorded in
`docs/tmp/signed-file-recovery-20260817/result-review.md`.

This is positive authority-correspondence evidence for RQ1 and clears the
read/write-provider split dependency. RQ1 remains open because the local
theorem and split/merge composition evidence are not yet complete; the signed
path also begins at V2 and does not itself establish signed V1 evolution.
