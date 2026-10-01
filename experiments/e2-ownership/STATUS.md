# E2 status

- Works: phase 1 libclang graph; phase 2 new-PM LLVM pass loads through Clang in normal Kbuild of seven objects from exact pinned gitlink archive with real `CONFIG_TMPFS=y`.
- Raw: `results/e2-ir-20261001/pinned-ir/`, `pinned-kbuild.log`; Clang/LLVM 18.1.3; IR fixture and seven-object build pass.
- IR result: 322 distinct exact memory operations across boundaries, including eight shmem-to-pipe operations counted in both boundary views; seven proposed transaction families in `contract.yaml`.
- Limit: 2,655 AA may-alias candidates are uncertain; address escape and helper effects are incomplete; lock scopes are candidate scopes; seven object slice only.
- Next: build pinned traced image and run 4-vCPU KVM workloads with per-operation crossing counters. No dynamic count or KVM success claimed yet.
