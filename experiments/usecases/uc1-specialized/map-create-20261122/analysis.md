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

Producer1963/trial1795347674151855421 is independently queued at priority15, behind the whole-component preparations. No component or publication result is claimed until it runs. The outer existing image-link will hold the global map_create link while the same case4 application controller and inner operations-map publication run, then withdraw it after the child completes. Both link receipts remain observable. Four Native/AOT same-filesystem/mixed-filesystem application commands are prepared in config.json, all CLI previews0; they are not queued before the package exists. Their existing nginx/Redis/PostgreSQL commands, file probe and210,488-byte retained observer are reused without compiling an observer or applications. The operations package has5 staged members, all present. No file-only micro run is substituted.

Conclusion: there is no map_create -524 to bypass. The live evidence calls for an explicit global text publication of the approved one-line version. Actual load, publication, operations-map creation, application integrity and rollback still require the queued component preparation and subsequent real KVM case4 runs.
