# Some compiler result tables have no header row

Assuming that a historical CSV/TSV begins with named columns can turn its first data record into a schema. That loses a row from counts and can overwrite cells when the inferred names repeat, making the committed extract less complete than its raw evidence.

The oldest retained [restricted-callback archive](../history/data/m3-restricted-next-20261001.tar.gz.md)
also contains headerless block-completion `route.tsv` inputs. The
[historical writer](https://github.com/eunomia-bpf/ebpfos/blob/69661f1d0/tools/componentizer/context/build_route.py)
emits timer callback (or `none`), request size, timer offset and status offset.
The [historical consumer](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/tools/componentizer/context/route_pass.cpp)
confirms the byte units through its byte-pointer arithmetic. The corrected
reader names those matching cells and preserves their source values; its
linked CSV records the format instead of guessing a verdict from offsets.
These are inputs to a retired native/eBPF route, not current component
authority or proof of whole-kernel admission. Resolving their interpretation
removes that archive's extraction hold; retirement still follows publication
of its corrected analysis and extract.

## What happened

On 2026-10-10 [49a899ed](https://github.com/eunomia-bpf/ebpfos/commit/49a899ed) recorded the first-row mistake and reader correction below. [11b72e0a](https://github.com/eunomia-bpf/ebpfos/commit/11b72e0a) records the 198-table/59-run audit snapshot. The [retained data index](../history/data/INDEX.md) links each run's analysis, extract and applicable header-audit CSV; this lane repeated no archive extraction or guest run.

During the October 10 data review, the extract from
`results/p-atomic8-20261002.tar.gz` represented the first row of
`whole-forms.tsv` as column names: `module_asm`, a base64 assembly field,
empty fields, `<module>`, `1` and `module`. The archive remains retained.
That is a data record, not a header. A `csv.DictReader` default lost one
record from the count; duplicate inferred names could also overwrite cells.

## Root cause

The data reader now counts the first record unless the initial row has
unambiguous, distinct named columns. Unnamed tables keep positional cells
and an explicit unresolved-schema note. Counts include all data records;
no verdict meaning is inferred from unnamed columns. Malformed row widths
are counted and retain the raw archive for review.

Earlier extracts were produced before this correction. Their first-record
fields and row counts must be audited; an already removed raw archive cannot
be described as available for a new read. Small tables with distinct inferred
keys can be reconstructed from those keys and saved rows. Duplicate keys
can lose information, so recovery limits must remain explicit. The data
index records those limits rather than turning incomplete evidence into a
complete result.

## Options and trade-offs

Declared table schemas are convenient for aggregation, but inferring them
from a filename or merely assuming a header is unsafe for historical output.
Positional retention is less convenient and preserves the actual cells. Reconstructing distinct first-row keys from saved small tables can recover records, but repeated keys cannot reconstruct cells already overwritten. Holding retained raw during the audit costs shared storage and permits full repair; already deleted archives cannot be promised for a new read. This changes reporting effort and completeness, rather than Linux semantics, stock acceptance or runtime performance, and fits [Design Measurement](../design.md).

## Decision and rule location
The report reader is [results-records.py](../../scripts/results-records.py).
The publication-before-deletion rule remains in
[AGENTS.md](../../AGENTS.md); LS owns the lesson index.

The initial audit corrected 198 confirmed headerless tables in 59 runs. In
38 of those runs, raw had already been removed after the earlier records were
pushed. Each affected analysis now links its header-audit CSV, distinguishes
restored first records from later inferred-key coordinates, and identifies
possible duplicate-key loss. Cleanup was held during this audit. These counts
refer to that audit snapshot, not a claim that every later table was reviewed.

## Notice it early

Inspect the first record before choosing named or positional parsing. Assembly encodings, module names, empty repeated cells and numeric values in the supposed header warrant schema review. Compare raw row counts and first-row values with the extract, and retain explicit malformed-width and recovery limits rather than guessing verdict meanings from positional columns.

## Related lessons

[Streaming archive adapters](streaming-tar-text-wrapper.md), [bounded log extracts](bounded-log-previews.md), [CSV publication format](csv-writer-git-whitespace.md), [evidence count versus validation](recursive-evidence-count-versus-direct-validation.md).

On 2026-10-10 [9c7b9673](https://github.com/eunomia-bpf/ebpfos/commit/9c7b9673), the retained `i-array-unified-20261005` inventory supplied another source-defined headerless format. Its 33,371-row `native-identities.tsv` writes symbol then hexadecimal address, as the [historical output loop](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/tools/componentizer/indirect/native_identity.cpp) shows. The reader records that declared format as a retired native-route input inventory, not admission or a mechanism to restore. The separate [outcome-column lesson](result-outcome-column-selection.md) records the same commit's missing function/outcome-pair correction. These are retained-data reader repairs, not new guest execution.

A retained October 7 removal audit supplied the converse header case: `retired-producer-references.tsv` has ordinary tab bytes and an explicit `consumer` / `removed_producer` header, but the reader's header vocabulary did not recognize it. On 2026-10-10 [3a338c64](https://github.com/eunomia-bpf/ebpfos/commit/3a338c64), a raw reread recovers all 13 pairs with source line numbers in [the published analysis](https://github.com/eunomia-bpf/ebpfos/blob/3a338c64/docs/history/data/u-native-replay-removal-20261007.tar.gz.md) and [extract](https://github.com/eunomia-bpf/ebpfos/blob/3a338c64/docs/history/data/u-native-replay-removal-20261007.tar.gz.key.csv). Unknown header names do not establish that a table is headerless; inspect its actual first record and byte delimiters before assigning positional meanings. The archive was retained at that reading; the later [absent-raw refresh](refresh-overwrote-published-observations.md) replaced the live extract. These immutable records are retired-route references, not execution or admission results. The same commit's [missed host summary](host-test-summary-extraction.md) is a separate selection defect; neither record proves a generic parser repair.

On 2026-10-10 [76e85540](https://github.com/eunomia-bpf/ebpfos/commit/76e85540), a further raw-header review of that same retained run identified `recipe_id` as the first heading in `btf-bindings.tsv` and `opcode-manifest.tsv`. The header reader now recognizes it. The two-column `koperation-ids.tsv` is headerless operation/decimal BTF ID, as emitted by the [historical output loop](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/tools/componentizer/plan/koperation_image_ids.sh); `native-addresses.tsv` is symbol/hexadecimal address, as consumed by the [historical C++ reader](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/tools/componentizer/indirect/native_identity.cpp). These are archived input formats, not current runtime policy. The distinct [nested-compressed-table lesson](nested-compressed-table-extraction.md) records their complete-parser routing correction. Larger JSON reports have a separate 128 MB reading bound; unsupported or malformed data remains explicit and retained.

The retained October 8 fixed-array-output control includes its own `changed-contracts.cpp` writer: function name, `Argument::getArgNo()` and `writableByteExtent` are emitted in that order, without a header. Reading that writer resolves all ten `changed-contracts.tsv` rows in [the corrected analysis](../history/data/v-fixed-array-outputs-20261008.tar.gz.md) and adjacent CSV, with the schema-writer line and original table coordinates. This is declared source-contract extent data; original `get_avenrun` admission and execution remain unmeasured. Recovery from an archived writer supplies column meaning without guessing it from values.

That reread is dated 2026-10-10, [5afbeec9](https://github.com/eunomia-bpf/ebpfos/commit/5afbeec9). The same day's [bc6f23ed](https://github.com/eunomia-bpf/ebpfos/commit/bc6f23ed) adds `service` to recognized archived header names, preserving explicit service/BTF-ID headings rather than treating them as first data rows. These recover source-format meaning at small orchestration effort without new Linux behavior, runtime cost or stock admission. Unknown headings still require actual source/row review; the vocabulary is not authority to infer a verdict or restore an abandoned native service route.

Two further October 8 archives retained their declared writers: [forward-records](../history/data/v-forward-records-20261008.tar.gz.md) writes function and argument index only when the current writable-record predicate holds and the saved baseline predicate does not; [scalar-member-calls](../history/data/v-scalar-member-calls-20261008.tar.gz.md) writes function, argument index and the old/new predicates. Rereading resolves twenty and seven rows respectively, preserving named cells plus writer coordinates in the adjacent CSVs. Predicate changes describe recognized source contracts, not new stock admissions; earlier positional cells and the raw archives remain retained.

The [source-null-slots record](../history/data/v-source-null-slots-20261008.tar.gz.md) supplies the same archived analyzer format for two cohorts: 14 initial rows and 24 compatible rows. Recovering function, argument index and old/new predicates resolves both unnamed tables. Their 0-to-1 predicate changes remain separate cohorts, with possible overlap; summing them into newly admitted functions would invent an admission result. The adjacent CSV retains all 152 named cells and the writer coordinates without replacing earlier positional evidence.

The specific reread is 2026-10-10 [fce892c2](https://github.com/eunomia-bpf/ebpfos/commit/fce892c2). Its archived writer establishes zero-based argument indices and the previous/current writable-source-record predicates, rather than a schema guessed from column values. This correction changes retained reporting only: neither the 38 rows nor 152 cells is a stock-admission or executed-function count. [The corrected analysis](../history/data/v-source-null-slots-20261008.tar.gz.md) and retained raw identify the two cohorts and preserve their earlier positional evidence.

A further oldest-first raw review on 2026-10-10 found explicit `struct`, `llvm_type`, `unit`, `global`, `section` and other headings that the limited header vocabulary had treated as data. The [ownership writer](../../tools/ownership/run.py) confirms its `struct` heading; the [historical import trial](https://github.com/eunomia-bpf/ebpfos/blob/df6925612/tools/componentizer/imports/trial.py) confirms `global` / `root` and headerless expansion-depth / source-file recursion records. The [planner inventory writer](../../tools/componentizer/plan/inventory_pass.cpp) emits mixed-width `PPLAN` records: the first four cells are marker, record kind, module and subject, with kind-dependent trailing cells. These are not malformed fixed-width tables. The [CPU-feature capture](../../tools/componentizer/sections/capture-features.sh) and [consumer](../../tools/componentizer/sections/pass.cpp) establish comment-prefaced feature-bit / present / source-name records. Preserve the comments separately and exclude them from data-row counts. The [preflight reader](../../tools/componentizer/whole_kernel/preflight.py) also confirms indexed eight-cell ready-form inventories. Source-defined count tables remain metric / count records; compiler input inventories are summarized rather than copied into key-data CSVs. The corrected reader marks table-format revision 2, so retained limited extracts can be reread without reinterpreting already deleted raw data. These changes repair reporting and establish no new admission or execution result.

The same review identified thousands of three-number rows in per-program `field-*` and `load-before` / `load-after` tables from October 5. The [historical `emit_fields` writer](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/tools/componentizer/imports/cut_authority.cpp) emits BTF type ID, byte offset and byte size into `<program-id>.tsv`, without headings. The reader assigns that schema only to matching three-number records in those recorded field-output directories. These are retired source-field declaration inputs; they establish neither ownership authority nor successful admission. Retained rereads preserve the declared byte units instead of inferring a result from numeric cells.

A further retained-data review found explicit `containing_function` / `inlined_source` / `instructions` headers in the [first](../history/data/m2-tree-first-inline-canonical-20261007.tar.gz.md) and [next](../history/data/m2-tree-next-inline-canonical-20261007.tar.gz.md) tree-inline tables. Their named cells replace the unknown-schema hold. The same explicit inline header is also present in the retained [kset](../history/data/v-kset-init-2d3e88d-20261007.tar.gz.md), [RCU callback](../history/data/v-rcu-callback-lists-scalar-20261007.tar.gz.md) and tree-library/expanded-context records; named cells retain each original fixture scope. The [bitfield selection](../history/data/v-bitfield-candidates-20261007.tar.gz.md) is a function-name list consumed by the saved C++ reader. In contrast, the [writer-span table](../history/data/v-type-writer-spans-20261008.tar.gz.md) retains positional cells and raw because its saved build command names a producer source absent from the archive. These are reporting repairs, with no new execution or admission.

Later archived `recursion.tsv` rows have a third cell: comma-separated added function names. The [a65311551 historical writer](https://github.com/eunomia-bpf/ebpfos/blob/a65311551/tools/componentizer/imports/trial.py) emits expansion depth, source file and that list. Both two- and three-cell versions are source-defined; neither uses a heading. Source interpretation of an already streamed preview can correct its column labels without changing original cells or counts. This records transitive compiler input expansion in a retired import route, not successful closure compilation or admission.

Two more retained October 7 tables have source-defined meanings: the [partition edge record](../history/data/m2-pointer-layout-census-20261007.tar.gz.md) uses its archived trace parser/output writer for caller, callee and trace-call count; the [assembly attribution record](../history/data/p-asm-attribution-20261007.tar.gz.md) uses the historical C++ consumer for object path followed by source path. Their adjacent CSVs preserve the headerless tables, including the first data record. Resolving schema does not remove a real input dependency: the attribution archive remains the default input to `prepare-batch.py`. These are retained-report repairs, not new censuses or execution.

The retained `u-field-handoff-20261005` stores the same three-column field declarations under `canonical-field-load`; the historical writer accepts a caller-chosen output directory. The reader recognizes that observed suffix as well as the original `field-*` and `load-before` / `load-after` spellings; byte units and the historical `emit_fields` writer remain the schema authority. A streamed correction preserves the original numeric cells and counts. Directory prefixes do not change the data format or confer current admission/ownership authority.

The same handoff archive includes eight `field-declaration.tsv` / `wrong-declaration.tsv` fixtures. The [historical load-only reader](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/experiments/u-imports/raw_field_load.c) reads exactly three unsigned numbers into `btf_id`, `offset` and `size`; the [runner](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/experiments/u-imports/run-raw-field-kvm.sh) copies the caller-supplied declaration into the guest. These are inputs to a retired native-field declaration API. A successful load marker describes that archived image and load-only probe, not component execution or current stock admission. The corrected extract preserves byte offsets and sizes, including deliberately wrong-offset controls.

The [virtio-net configuration archive](../history/data/m3-virtnet-config-20261001.tar.gz.md) retains headerless device-route and owner-binding inputs. The [historical writer](https://github.com/eunomia-bpf/ebpfos/blob/b13f89eea/tools/componentizer/context/build_vq_work.py) and [C++ device-route reader](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/tools/componentizer/context/device_work_route_pass.cpp) establish callback, driver table, probe, removal, optional feature byte offset, device-private byte offset, owner-work byte offset and workqueue. This direct-device format differs from the virtqueue route: the removal cell names a function rather than a numeric offset. The [owner-binding reader](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/tools/componentizer/context/vq_owner_bind_pass.cpp) interprets `direct` as the callback argument itself; a numeric value instead locates the device within the queue. Its final cell locates device-private data in bytes. The corrected CSV preserves these compiler inputs with their source-defined meanings. They describe a retired native workqueue route and supply no current component authority or admission result.

The retained [first](../history/data/m2-tree-first-inline-replay-20261007.tar.gz.md) and [next](../history/data/m2-tree-next-inline-replay-20261007.tar.gz.md) tree replay archives supplied the same explicit inline heading plus `section` / `classification` / `identical` / `bytes`. Their archived `inlined_bodies.cpp` and `compare_load_sections.cpp` writers resolve both schemas. The corrected adjacent table extracts exclude headings from data counts; earlier positional cells and interpretations remain labelled `prior_reader_*`. The section writer compares selected ELF header fields and data, and both records preserve required `.BTF`/`.BTF.ext` mismatches. Equal executable sections cannot turn that failed complete section comparison into an identical rebuilt object or a new admission/execution result. This was a retained-data read on 2026-10-10, with no compiler or guest replay.

The retained [embedding-layout record](../history/data/m2-embedding-layout-census-20261007.tar.gz.md) and [address-layout record](../history/data/m2-address-layout-census-20261007.tar.gz.md) contain the same source-defined headerless edge format. Its archived `partition-check.py` parses callee/caller trace fields, increments `(caller, callee)` counts, then writes those names and the count. The corrected extract preserves every named cell with the archived writer coordinates and keeps earlier positional interpretations labelled. Their sum agrees with the saved trace-event total; this describes recorded ftrace-visible calls, not all kernel calls, component ownership, closure admission or a new workload run.

The oldest retained virtio-net [RX](../history/data/m3-vnet-rx-provider-20261001.tar.gz.md) and [TX](../history/data/m3-vnet-tx-provider-20261001.tar.gz.md) provider archives use another headerless route format. The [historical writer](https://github.com/eunomia-bpf/ebpfos/blob/12f7f42c9/tools/componentizer/context/build_vq_napi.py) and [C++ reader](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/tools/componentizer/context/vq_napi_route_pass.cpp) establish callback, registration, removal functions and element type, followed by byte offsets, element byte size, queue-index divisor and bias, and effect flags. The calls-field sentinel `4294967295` means no counter address, not a huge valid offset; the divisor, bias and flags are not byte offsets. Their adjacent CSVs preserve the original cells with these meanings and the separately declared owner-binding schema. They describe compiler inputs to the retired native NAPI route, not current admission, ownership authority or a new execution.

The oldest retained [KOperation round archive](../history/data/p-kop-20261001.tar.gz.md) contains explicit `observed_group` and `first_missing_extern` headings that the reader vocabulary had missed. The [frontier writer](../../tools/componentizer/plan/closure_frontier.py) and [historical extern-summary writer](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/tools/componentizer/plan/x86_report_round.py) confirm those headings; they must be excluded from data records. Its `image-btf-ids.tsv` and `image-btf-ids-helper.tsv` are headerless operation/decimal BTF-ID pairs emitted by the [October 1 image-ID writer](https://github.com/eunomia-bpf/ebpfos/blob/12f7f42c9/tools/componentizer/plan/koperation_image_ids.sh). The corrected CSVs retain the separately named compiler failure groups, unresolved extern summaries, residual assembly forms and image-specific descriptor IDs. These are diagnostic classifications and inputs, not new admissions; the archive also retains historical changed-verifier experiments whose mechanisms remain retired. The source-format correction reruns no compiler or guest.
