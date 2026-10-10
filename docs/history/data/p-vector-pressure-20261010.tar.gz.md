# Withheld SIMD storage trials increased stack pressure

Recorded from `results/p-vector-pressure-20261010.tar.gz`. Frozen LLVM 18.1.3 WK `110731` stages check actual `sha256_transform_rorx`; the separate all-120 MC catalog checks use retained assembled inputs. Canonical October 6 `2d3e88d9f` inputs and earlier compiler/overlay archives are referenced in place. Candidate headers and compiler binaries remain raw diagnostics; neither trial becomes a product rule.

The [pressure extract](p-vector-pressure-20261010.tar.gz.pressure.csv) retains baseline, packed logical-operation and paired-memory spill observations. Both representation trials increase spill pressure and leave SHA RORX beyond the stock stack limit. The [catalog extract](p-vector-pressure-20261010.tar.gz.catalog.csv) keeps unchanged definitions/aliases/unavailable bodies with no lost definitions. CALL-owner source inspections retain unavailable register-ABI user-copy dependencies; they do not establish an executable replacement.

Current assessment: withheld host compiler experiments, with no newly compiled intended original or newly admitted body. The producer [report and CSV](../../../experiments/p-asm-files/vector-pressure-20261010.csv) retain backend failures and setup attempts; no stock load, KVM execution, instruction semantics change or separate image compile/load batch occurs. More compact logical representation does not by itself guarantee fewer stack spills.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
