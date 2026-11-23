# Retained normal-load site evidence

Question: can the original filemap_get_entry and all five retained changed objects supply verbose normal-verifier evidence for the independent item19 checker?

Setup: frozen c6426300d8 Native/AOT images, existing six object/frame packages, unchanged exporter,6144MiB/4vCPU/4load workers/60CPU seconds, log level15 and16MiB buffer. No producer, C compilation, image/kernel/tool/application build, publication or function execution occurs. Each image is its own queued KVM job. [replay-usecase.json](../replay-usecase.json) keeps all attempt jobs/trials; jobs.csv records worker CC/LD/AR0/0/0. CLI previews return0 and identify all6 inputs in each arm. No budgets are changed to obtain a terminating log.

Initial2080/2081 complete the ordinary exporter controls but capture zero direct loads: the syscall observer associates object basenames while combine_load_files supplies nested paths, including five object-0.o basenames. All12 resulting direct rows are incomplete.2082/2083 normalize paths but still decode openat's int dirfd as64-bit; the zero-extended AT_FDCWD register is mistaken for a real descriptor.2084 records prepared program names/contexts and makes this unmatched state visible. These raw trees remain separate.

The generic observer repair resolves the actual opened path, including relative openat paths and signed32-bit descriptors.2085 Native and2086 AOT now capture6/6 distinct objects each, with unambiguous object/program/function matches. It changes neither the exporter's inputs/registers nor any load arguments except the requested verbose log. Existing focused measurement I/O control2087 passes1/3.03s.

|Version|Native direct log15|AOT direct log15|Ordinary exporter control in each arm|Emitted C/D/E notes per arm|
|---|---|---|---|---|
|original|verified|verified|verified|3 /3 /1|
|memerr|verified|verified|verified|2 /2 /1|
|scalar|verified|verified|verified|4 /4 /1|
|frame-overrun|ENOSPC, incomplete|ENOSPC, incomplete|rejected -13|1 /1 /0, partial|
|uninit-slot|verified|verified|verified|4 /4 /1|
|logic|verified|verified|verified|3 /3 /1|

Ten direct verdicts are verified with complete logs. Two frame-overrun attempts return-28 with log_truncated=true at the fixed16MiB bound, so their complete option sets and terminal verbose verdict remain unknown; their unchanged ordinary controls reject-13. A missing or partial verbose terminal is never promoted to a rejection or to absence of reliance. The direct loads copy the actual exporter program type/attach target/BTF/map objects and flags; original control and verbose outcomes remain separate.

The transport includes each arm's replay.json, original plan origins/files/image.tsv, the complete selected ELF objects (gzip data), frame tables, verifications.json.gz, raw attempt/control records, actual image observations, prepared-load observations, and notes.json.gz. Objects retain all instructions, relocations, .BTF/.BTF.ext, native-sequence and source-origin sections. inputs/plan-000/transported-files.json maps logical guest names to the repository data files; the original files.json retains the source paths. This is data delivery, not regeneration or a second compiler implementation. Raw guests remain under TREE/raw/site-provenance-dirfd-20261123.

notes.json.gz associates emitted notes with the most recently printed instruction/source comment. These are attribution candidates. A notes are deduplicated by subprogram in the frozen emitter, so a missing repeated A note cannot establish absence of another use; startup notes may lack a PC. This sample emits C/D/E records, while complete use-site reconstruction and the independent checker verdicts belong to VERIFY. F has no frozen runtime consumer and uses the already assigned standalone write-set comparison. No checker is connected to the pipeline, and this replay supplies no new safety or behavioral-equivalence claim.
