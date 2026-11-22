# Matched option-use replay on frozen isolation

Question: which named verifier assumptions are visited for the uniform census1802 sample?

The sorted(object,function,program) every-tenth sample contains2,098 of20,980 verified entries. All2,098 selected keys match the retained census exactly. Job1971/trial1795350717103280470 ran on the restored c6426300d8 image; the unchanged exporter prepares the original BPF_PROG_LOAD buffers. The userspace syscall loader copies the program type, expected attach type, instruction stream, attach target and other arguments, imports the same BTF/map objects with pidfd_getfd and changes only logging fields. Every capture is unambiguous. The original exporter control verifies2,098/2,098, reproducing the census verdicts. The detailed direct requests verify2,089/2,098;9 end with ENOSPC(-28) and a full16MiB log. Those9 have a verified original control and retain unknown option sets. No memory, concurrency, verifier CPU budget or buffer size was tuned.

The1937 discrepancy was an invalid log flag: FIXED is8 in this kernel, while the original level21 included the unsupported bit16. Calibration1969 with valid13 reproduced the first verdict; LEVEL2 is also needed to keep successful history, so the complete run uses15=1|2|4|8. Both1971 and host reader1977 return0; both worker CC/LD/AR counts are0/0/0. Focused tests1970 pass2/6.80s; after recording log-emitter coverage,1974 passes1/2.70s. Nothing was rebuilt or attached.

| Option | Named use in entry itself | Named use anywhere in its loaded program |
|---|---:|---:|
|A|291|306|
|B|797|829|
|C|1,484|1,529|
|D|1,484|1,529|
|E|187|247|
|F|unrecorded|unrecorded|

Denominator for this table:2,089 accepted, untruncated verbose entry-program logs; the program column includes private subprogram copies. Combinations are in combinations.csv.1,719 programs have at least one A–E use note and370 have zero A–E notes. These are sample observations, not20,980-population counts or counterfactual proofs that disabling an option changes acceptance. The9 incomplete logs' fragments stay outside the complete counts.

The frozen verifier emits A–D notes in kernel/bpf/verifier.c and E in kernel/bpf/states.c. It has no F-use note emitter. Therefore zero recorded F notes does not establish zero F reliance, and370 programs with zero A–E notes cannot establish a zero-A–F population. The reader's --logged-options ABCDE preserves F and full zero-option counts as unknown. Initial host projection1973 assumed all six were logged; that unpublished projection is retained under raw/option-report-before-log-coverage-20261122, superseded by1977.

The generic target-functions.csv denominator25 is an existing fixed display list: only one of those functions falls in this every-tenth sample, and that one verifies. It is not25 sampled verdicts or24 disagreements. Full raw diagnostics and original controls are retained at the config's paths; no partial or truncated history becomes a complete set. Final images, kernel, Native, exporter and verifier are unchanged.
