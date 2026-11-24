# AOT held-version retirement, second boot (RQ2/RQ4/RQ5)

Actual1409/trial1795545781282980686 runs18:43:15–19:33:58 UTC and returns0.
The application checker passes. Existing standalone reader1426 returns0.
Frozen c642 AOT and the original842-program upstream package run with
2GiB/4vCPU,11x30s segments/10 updates,held references and the callback
witness. Image CC/LD/AR0/0/0; no component producer runs in this guest.
Functional overlap with Native1357 and discovery1400 precludes timing claims.

|Observation|Result|
|---|---:|
|Actual program tiers|842 trusted,0 verified|
|Entries/tables published and restored|800/36,errors0/0|
|Completed segments/updates|11/10|
|Programs held/current/fresh FD matches|842/842/842|
|Reviewed stored-address reference sub-obligations|284 discharged,0 open|
|Paired post-loader callbacks|100|
|Callbacks correlated to witness write PID/time|5|
|Observed released-text dispatches among these callbacks|0|
|Trigger writes/kept inodes|100/10|
|Trace unmatched/unparsed/unfinished/lost events|0|
|Successful libbpf builds/ELF checks|8/8|
|pgbench/build loop/pg_amcheck return|0/0/0|
|Redis keys/mismatches|8000/0|
|Kernel OOM kills/panic/invalid-opcode observations|0/0/0|

Holder1676 remains the kernel-observed owner of all842 programs and every
recorded FD matches a fresh rollback fdinfo record. Callback program158
remains held. The100 numeric-address-filtered queue/start/end triples occur
after the original loader's exit barrier; none dispatches to released text.
This0 is scoped to those observed callbacks,not a complete system-wide
release/dispatch count. Diagnostic release/constructor probes still lack
complete coverage,full692-IR escape census is missing,and a write-time
correlation is not a direct inode/work pointer join. Physical reclamation
and the whole retirement obligation remain open.

Separate memory observations are JIT24,413,052B,program memlock14,872,576B,
referenced maps6,415,880B and holder startup RSS15,048,704B. Do not add these
fields into a physical retention increment. All1241 referenced maps remain
resident. Full guest archive,serial,transaction/FD/callback evidence,job
receipts and compact CSVs are retained; detailed host latency streams remain
at the original raw path as transport.json records. No raw data is deleted.

Two completed AOT retirement boots now total212 paired callbacks,6 with
write-PID/time correlation and0 observed released-text dispatches in those
observed callback populations. Both whole workloads pass. Native OOM
failures stay in their original denominator. AOT1412 starts next with the
unchanged command;1413–1416 remain independently queued as prepared.
