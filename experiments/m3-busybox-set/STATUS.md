# M3 BusyBox compiler lane (2026-10-02)

- Generic signed 64×64→128 multiplication comparison lowering is committed in `595d8769`. A host arithmetic oracle passed 100,343 input triples for each of four signed predicates; unchanged `vruntime_eligible` now emits a BPF ELF.
- Paired matching-image four-vCPU KVM census: **101→102/1,021 BPF compiled; 12→12/1,021 stock-verifier admissions**. Only `vruntime_eligible` changed outcome. Raw control/lowered coverage, compiler logs and four guest logs: `results/m3-busybox-wide-20261002.tar.gz`. Details: `wide-mul-round.md`.
- The new object fails verifier admission because the synthetic entry supplies a null `cfs_rq` and the first dereference is invalid. This is no live execution or takeover claim. Arena compat isolation is not verification.
- Next: typed entry arguments for a meaningful verifier test; direct/indirect callback ABI boundaries remain for the two call-ABI stops. The 20 inline-asm compiler stops are indirect `callx` sites requiring typed callback resolution, not textual assembly fixes.
