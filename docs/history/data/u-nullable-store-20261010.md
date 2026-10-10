# Nullable-store preparation fails its kernel build

Recorded from `results/u-nullable-store-20261010/`. Host build logs retain kernel preparation, libbpf, compiler controls and a kernel build for `.build/u-nullable-store-kernel`. [Build failures](u-nullable-store-20261010.build-failures.csv) preserve the actual error at `verifier.c`: `bpf_reg_state` has no member `off`, followed by make failures. The [register-layout lesson](../../lessons/verifier-register-layout-is-version-specific.md) records this source/API mismatch without inventing a correction.

Current assessment: the observed snapshot is active producer preparation with no terminal guest command, stock admission or pointer-store execution record. Empty build logs do not establish completed tools or tests. The register-state error explains this failed host stage; it does not evaluate the approved typed-pointer-store rule. Raw remains held while the producer finishes its build and guest assessment. No canonical inputs were copied and DA ran no compiler or guest.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.


The producer later completed the stricter control and archived this directory. The [final archive analysis](u-nullable-store-20261010.tar.gz.md) preserves actual guest verdicts and host field facts separately; the preparation failure above remains historical evidence, not the final experiment outcome.
