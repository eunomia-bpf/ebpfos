# p-service-dwarf-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-service-dwarf-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/effect-classification/service-btf.md](../../../docs/history/retired-experiments/p-planner/effect-classification/service-btf.md):

> ```sh
> python3 tools/componentizer/plan/service_btf_compare.py \
>   --services results/p-service-dwarf-20261002/service-dwarf.tsv \
>   --image results/p-planner-20261001/build/vmlinux \
>   --probe results/p-import-btf-20261002/btf-function-probe \
>   --out results/p-service-btf-20261002/service-btf.tsv
> ```

From [docs/history/retired-experiments/p-planner/effect-classification/service-dwarf.md](../../../docs/history/retired-experiments/p-planner/effect-classification/service-dwarf.md):

> This is a native-call type check for proposed service boundaries. It does
> not establish a registered L1 service, kfunc callable admission, pointer
> provenance or lifetime, or the semantic effects of the call. No guest run
> was made. Raw per-pair and per-cut site counts are under
> `results/p-service-dwarf-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-service-dwarf-20261002/service-dwarf.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-service-dwarf-20261002.tar.gz.key-001.csv](p-service-dwarf-20261002.tar.gz.key-001.csv).
