# map_create in retained live1832 and the component-version route

Question: did the live run fail with -524 when replacing map_create, and what can be done without rebuilding the frozen image?

Setup: host reader1962/trial1795347673350733269 reads both arms' saved per-function transactions in raw/measure-20261120T201822Z/live, and records the restored input plan separately. It returns0 with worker CC/LD/AR=0/0/0. No guest or build runs in this diagnosis. [Four-row table](results.csv) and [summary](summary.json) preserve raw paths.

| Entry, in each arm | Leaf transaction | BPF load | Program ID | Target BTF ID | Publication |
|---|---:|---:|---:|---:|---|
|map_create, batch-008-c07|0|0|197|90,310|No record|
|bpf_ebpfos_x86_wbnoinvd, batch-016-c12|-524|-524|0|0|No record|

Thus -524 was not map_create's result. The failing step is BPF_PROG_LOAD for the separate wbnoinvd object, before publication. controller.stderr.gz explicitly records `BPF program load failed: -ENOTSUPP` and load diagnostic -524 for object-0_34643.o. That leaf still links/restores113 other entries, with publication_error=restoration_error=0; the full aggregate retains its load error. The saved guest flags do not list wbnoinvd, and its log says no resident native target and no entry binding. Those facts do not by themselves identify an internal verifier/JIT stack location; the precise supported conclusion is the returned load errno for that object. map_create's own leaf has133 loaded programs and127 entries linked/restored, returncode0, publication_error=restoration_error=0.

map_create loaded, but the run did not publish its text entry. Its recorded target_binding and publication are null. The restored input plan is:

```
object-0_17460.o  map_create  map_create  auto  frames-0_17460.tsv  0  table
```

The prepared entry has text_target=false. image.py serializes that request with the table marker; image_link.c skips table_only entries when collecting the global text targets. It still loads them for table delivery. This explains the successful load without a text publication; the127 linked count must not be attributed to map_create. This is also why the earlier per-definition report correctly kept map_create's live evidence unavailable rather than calling it replaced. Its ledger tier is verified from the census, while this run's execution_tier and verifier log explicitly say trusted and safety proof skipped; no new normal proof is claimed here.

The raw kallsyms records and the restored AOT ELF both contain resident map_create at ffffffff8143db90; the Native raw record has ffffffff8134e1f0. Their presence is an input for trying the existing global-entry mechanism, not proof that the new link succeeds.

The approved component version restores only `case BPF_MAP_TYPE_OPERATIONS:` beside STRUCT_OPS in map_create's capability switch. The existing proposal producer compiles that function against the restored build, with original source-use facts read from its retained load.bc. Symbolic KOperation/constant-pool binding prepares Native and AOT packages without rebuilding either image or tools. The new package asks for a text entry explicitly rather than table-only delivery. It contains the needed component version, so there is no reason to replay the unrelated whole-image wbnoinvd load. The original failure remains in the measurement and the native-exception count is unchanged; no new refusal/filter suppresses it.

Producer1963/trial1795347674151855421 completed successfully, compiling only the approved component once and binding its Native/AOT packages. The existing outer image-link holds its global entry through the same application controller and then restores it. The retained nginx/Redis/PostgreSQL applications and210,488-byte observer are reused; no tool, image, Native, kernel, application or observer rebuild occurs.

|Cohort|Runs|Global map_create link/restore|Inner operation program|Operations publication|Application completion|
|---|---:|---|---|---|---|
|2018–2021, old operations package|Native2/AOT2|1/1 each, trusted|Native -524 (`.str.35725`); AOT -1 (`unsupported map type35`)|0|0|
|2034–2037, current operations package|Native2/AOT2|1/1 each, trusted|load0, trusted1 each|0, table population -22|0|

The four current runs cover same-filesystem and mixed-filesystem peers on each image. Global map_create publication/restoration errors are0 in all eight runs; outer return134 records the child abort, not an entry-link failure. The current-package inner receipts record load0 and publication_attempted=false. stderr reports `populate operations shmem_file_operations: Invalid argument (-22)`. The later 2052 trace corrects the earlier interpretation of this cohort: the current package has no operations-map marker, so this run does not create an operations map. The EINVAL is returned by the userspace BTF slot lookup with an uninitialized table root, before an operations-map update syscall. See the follow-up below.

The old operations IR imports `.str.35725` as an external anonymous constant without its value; rebinding that stale IR cannot recreate the constant. Trying its old48-member catalog against current units (2028/2029) reports missing `get_task_struct.13548`. Current-entry preparation2031/2032 therefore reuses the actual frozen image's prepared `shmem_file_splice_read` entry, preserving its private copies and all catalog operation bindings. It resolves the table section/offset from the selected image's ELF and uses the shared KOperation/pool binder. It compiles no C and produces a same-body scope control, not a different implementation. Both preparations succeed. The subsequent EINVAL locates a further boundary at table population; the subsequent 2052 trace and package inspection identify the uninitialized userspace table, as described below.

Host-only2043 calls the actual kept image-link's slot decoder under GDB, stopping its main before command execution and calling only BTF parsing/lookup/field decoding. Native and AOT each resolve VAR103500, `splice_read` byte offset184, prototype1423, result0. [The two-row table](slot-reader-2043.csv) and [exact command/raw receipt](slot-reader-2043.json) preserve this focused observation, with CC/LD/AR0/0/0. It excludes a failure to decode that named field in the host's actual image BTF; it is not a guest syscall trace. In particular, it supplies the valid table root explicitly, whereas the failing loader had table root0; it does not reproduce that failing call. No BPF syscall, publication, tool recompilation or frozen-code edit occurs in this diagnostic.

[Old-package observations](live-2018-2021/results.csv) and [current-package observations](live-current-2034-2037/results.csv) preserve all phases and raw paths. Both cohorts' worker tables record CC/LD/AR0/0/0; all CLI previews return0. Host reader2038 consumes the old cohort. Initial current reader2041 failed only on a missing queue field in the experiment manifest; corrected metadata and reader2042 consume the same raw guest outputs, with no guest replay. Their raw trials are retained.

The historical cohorts above stop before operation publication. The follow-up in [operations-update-20261123/analysis.md](operations-update-20261123/analysis.md) records the repaired package, actual Native/AOT operation updates and completed file choices. Standalone map_create obligations2039/2040 preserve20 open evidence obligations separately from these finite executions.
