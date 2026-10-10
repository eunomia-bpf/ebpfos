# Native save control stops at a host build warning

Recorded from `results/px3-xsavec-initial-bytes-20261010-01/`. [Build notices](px3-xsavec-initial-bytes-20261010-01.measurements.csv) preserve actual `-Werror=misleading-indentation` failures from adjacent unbraced cleanup statements in the native probe. [Commands](px3-xsavec-initial-bytes-20261010-01.commands.csv) retain the module-build invocation against the existing configured guest-kernel headers. The archive retains executed source and build context, but no completed module load or guest output for this attempt.

Current assessment: this is host preparation failure, separate from architectural save behavior or stock BPF rejection. Formatting cleanup statements separately allows the later attempt to build; the [completed control](px3-xsavec-initial-bytes-20261010-02.md) retains its own guest measurements. No compiler rule, KVM execution, save behavior, performance or WK gain is inferred from this failed build.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
