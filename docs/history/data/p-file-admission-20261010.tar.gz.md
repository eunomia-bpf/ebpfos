# Configured assembly bodies reach stock admission and ABI barriers

Recorded from `results/p-file-admission-20261010.tar.gz`, the producer's compressed run. The [function outcomes](p-file-admission-20261010.tar.gz.functions.csv) retain only the extra definitions from configured all-120 assembly discovery: caller-qualified machine-copy variants, non-temporal copy, checksum copy, safe MSR register arrays and REP alternatives. Canonical inputs were referenced in place. LLVM 18.1.3 uses [frozen WK backend stages](p-file-admission-20261010.tar.gz.stages.csv) from `162136` and coherent MC plugins; stock KVM uses retained canonical-config L1 `070ca0e24` image/BTF/library, with unchanged limits.

`rdmsr_safe_regs` and `wrmsr_safe_regs` independently admit. Successful rc zero remains separate from residual errno 22. Copy/checksum bodies compile but stop at unsized reference prototypes before body verification; their `not_checked` verdict is not own-body rejection. REP alternatives stop at aggregate-return code generation, without stock load. The [summary](p-file-admission-20261010.tar.gz.summary.csv) explicitly records no original IR-body run, new differential execution or whole-image run.

Current assessment: the [producer's assembly batch](../../../experiments/p-asm-files/BATCH.md) retains these scoped admissions and physical ABI barriers. Existing RDMSR/WRMSR family execution is earlier representative evidence, not execution of the register-array functions here. No full-run gain or arbitrary machine-state safety follows.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
