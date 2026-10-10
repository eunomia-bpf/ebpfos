# Core writer-domain check

| Candidate | Functions newly admitted | Differential test |
| --- | --- | --- |
| Retain a verified pointer-merge record type while checking write fields | Withheld: 0 changed stores out of 81 in three core functions | Read-only C++ source-effect check; KVM not run |

The data-span walk already retains this type across pointer-load backedges;
the write-field walk does not. Supplying it temporarily changed neither
the write domains nor their callback fields in `__dequeue_entity`,
`reclaim_list_global` and `__free_one_page`. Fourteen stores had such a type.
No product change; APIC and clock remain open. [CSV](merge-write-domains-20261010.csv).

Raw: `results/sc-merge-write-domains-20261010.tar.gz` (`probe.cpp`, 39 frozen
source dependencies, build log/command, canonical input references in
`command.json`, 81 source rows in `stores.jsonl`, `checks.json`). The probe
indexed source IR/BTF and checked these three functions; it compiled no image
function and ran no stock load. Acceptance remains with WK's next full run.
