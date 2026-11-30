# Native held retirement, third boot (RQ2/RQ4/RQ5)

Native1339/trial1795524402962976246 returns2. The frozen c642 Native image,
retained2470 package,2GiB/4vCPU and original11x30s/10-update workload remain
unchanged. The last libbpf build fails: build-metrics-21 records make2;
build.log records gcc's killed cc1; kernel.log records an OOM kill of
cc1 PID20219. This is an actual guest workload failure, not a verifier
refusal or successful full application regression. Image CC/LD/AR0/0/0;
these libbpf compilations are the existing application workload.

| Observation | Result |
|---|---:|
|Overall return / application checker|2 /failed|
|Completed successful libbpf builds / failed builds|21 /1|
|Loaded trusted / verified programs|842 /0|
|Entry publication / restoration|800 /800; errors0/0|
|Operation-table publication / restoration|36 /36; errors0/0|
|Complete segments / updates|11 /10|
|Held programs / matching fresh rollback FDs|842 /842|
|Reviewed stored-address held-reference subclauses|284 discharged,0 open|
|Post-loader queue/start/end triples|142|
|Triples correlated by kept-file writer PID and interval|1|
|Completed witness writes / kept inodes|100 /10|
|Trace overrun / commit overrun / dropped events|0 /0 /0|
|Redis keys / mismatches|8000 /0|
|pgbench / pg_amcheck return|0 /0|

The independent reader1351 reads these actual records without promoting
the overall result to passed. Holder8292 still owns all842 program IDs;
all842 fresh fdinfo records match, with no fdinfo errors. The private rsv
callback owner remains held across the observed142 complete post-loader
triples. There are no unmatched/unparsed/unfinished workqueue records or
observed invalid-opcode/kernel-panic event in this capture. Only one triple
matches witness9100's write interval. Constructor/work/release kprobes
still failEINVAL; direct inode/work-pointer and last-free joins remain
absent. Witness writes do not establish the same number of qualified
callbacks, and these observations do not prove complete physical drain.

Retained fields are separate: JIT24,425,202B, program memlock14,872,576B,
1,241 resident referenced maps with memlock6,415,880B and holder startup
RSS15,122,432B. They are not an exact summed physical increment. Complete
692-IR escape coverage remains missing. The284-site result is the supported
held-reference subclause, not a complete retirement/composition proof.

This is the third Native boot with callback evidence, of which two pass
the whole application workload and this one does not. It is retained in
the ten-boot experiment without dropping the OOM outcome. All raw archive,
serial, kernel and failed-build logs accompany the compact report. Existing
success-only queue dependencies propagated its return2 to the next jobs;
those dependency-failed jobs never booted and are recorded separately.

Configuration provenance: `configuration.json.gz` preserves 1 original submitted command and resource snapshots from this directory. Each entry identifies its original request and retained raw-store location. These are request configurations; the receipts and analysis above provide execution outcomes. No command was rerun to package these snapshots.
