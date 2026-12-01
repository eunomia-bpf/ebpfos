# p-assembly-inputs-20261010

Recorded from `results/p-assembly-inputs-20261010`. Storage, date and raw status are in the [index](INDEX.md).

This host assembly-input comparison uses canonical `20261006-2d3e88d9f` linked IR/BTF and the image streamed from the earlier P assembly archive. It restores source objects from the string-ports run, prepares a catalog, then runs baseline and candidate assembly lifting with matching KOperation bindings. The scoped driver freezes WK `110731` stages and substitutes the candidate assembly/bindings passes for newly defined functions.

The generic extracts retain catalog coverage and source definitions. The [scoped verdicts](p-assembly-inputs-20261010.tar.gz.stock.csv) distinguish code-generation stack failures, libbpf extern-BTF failures and attempted stock rejection. No selected function is admitted: crypto pointers lose the required non-null proof; memory aliases retain unresolved original externs or unsupported entry types. Host catalog lifting improves, while original admission remains unchanged. The completed host control log passes.

This arrival has no differential execution of those Linux bodies and no whole-image gain. The precise later guest input details remain with the owning workstream; raw is held until that scope is documented.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-assembly-inputs-20261010.001.csv](p-assembly-inputs-20261010.001.csv).

The producer subsequently archived this directory. The [final archive analysis](p-assembly-inputs-20261010.tar.gz.md) adds the completed retained-source differential fixture; this earlier snapshot remains intact. Raw removal was observed outside DA, with no space freed credited here.
