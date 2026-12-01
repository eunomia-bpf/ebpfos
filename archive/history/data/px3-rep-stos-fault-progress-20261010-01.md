# px3-rep-stos-fault-progress-20261010-01

Raw: `results/px3-rep-stos-fault-progress-20261010-01`. Date 2026-10-10; workstream PX3. Storage, age and availability are in the [inventory](INDEX.md).

A native module build and real four-vCPU KVM launch are recorded for REP STOS progress, using frozen `b809cfaaf37b` headers and the existing native test image. The saved console reports guest exit zero, but lacks `LOGS_END`; no decoded guest-log archive or complete per-case export exists in this attempt. The [diagnostic CSV](px3-rep-stos-fault-progress-20261010-01.diagnostics.csv) states that boundary, alongside commands/build diagnostics in the original extract. Guest exit alone cannot establish the workload result or a successful export. No missing cases are reconstructed. Raw remains held for the incomplete export; the [separate later run](px3-rep-stos-fault-progress-20261010-02.md) supplies its own complete observations.

CSV extracts: [px3-rep-stos-fault-progress-20261010-01.001.csv](px3-rep-stos-fault-progress-20261010-01.001.csv), [px3-rep-stos-fault-progress-20261010-01.diagnostics.csv](px3-rep-stos-fault-progress-20261010-01.diagnostics.csv). They retain key data and failed attempts within their saved scope. This review ran no compiler or guest and copied no images, IR or BTF.

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.
