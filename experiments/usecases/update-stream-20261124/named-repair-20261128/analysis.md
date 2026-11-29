# Named-fault update stream

The question is whether producer/linker repairs make the twelve distinct upstream records apply while the original applications keep running. Job2354/trial1795900753666485109 runs once, from2026-11-28 23:45:48 to2026-11-29 00:18:11UTC; reader2355 uses that same run. The frozen c642 Native guest,2GiB/four vCPUs,existing PostgreSQL disk,fourteen30-second windows,ordered cumulative selection and one final rollback are retained. No kernel,image,backend,JIT or verifier is rebuilt. The longer startup budget covers cold staging only.

|Observation|2317|Named-fault2354|
|---|---:|---:|
|Distinct records with at least one live text entry|11/12|2/12|
|Distinct records with every produced text entry live|4/12|0/12|
|Final cumulative text targets|4|25|
|Policy selection syscall min/median/max,ms|0.062191/0.169314/3.647284|0.145902/0.251564/5.603364|
|PostgreSQL transaction rows|200179|578429|

This is a regression in record applicability. Stages01 through16 have no selected text entries;stages17 and18 each select25 of28 entries. Per-object loading does succeed for many siblings:the first stage has90 unique load records and14 failures,the fourth92/36,and the final two28/3 each. Those successes do not establish publication. The first ten staging attempts do not supply a selectable version;the controller still performs all twelve successful policy selections. All twelve loader receipts retain returncode1. `rerun/stream-loads.csv` reports unique object/program outcomes independently of controller selection;`stream-steps.csv` retains named causes,producer failures and per-step client gap distributions. The exact cause of the staging loss remains under investigation.

The actual load logs still contain missing literal symbols and unsupported variadic calls,including `__ext4_error_inode`,despite fixed-arity imports in a host-inspected object. Native symbol existence and a produced BTF signature therefore did not prove that the runtime relocation selected that signature. The existing producer/linker path needs further repair. Source8–16 also retain the missing `init_once.20843` extractor root;Source17–18 retain the new buffer API/frontend gap. Produced-text completeness is not complete patch or Source-prefix application. The new range-cache cell's retained NULL initializer is not evidence of cache-constructor execution.

Application outcomes pass the existing harness:PostgreSQL worker and final check return0,8000 checked keys have no mismatch,client error arrays and HTTP continuity failures are empty,and PostgreSQL log parsing reports no error. The support component loads trusted and publishes/restores1/1. Final rollback,detach and controller return0. `rerun/stream-windows.csv` retains all70 application/window rows,throughput,p99 and host contention;these observations make no performance KEEP claim. Client gap quantiles and serial brackets are not repeated publication measurements or exact guest pauses. Ordinary/site outcomes stay beside applicability and never decide publication.

Raw outputs remain under `/workspaces/store/trees/edit-loop-native/raw/driver-upgrade/20261128-update-stream-named-repair`. Reader archives and the full source snapshot stay in its sibling `-report-raw` directory. The five gzip archives cover175 files and148884528 compressed bytes;`rerun/raw-manifest.json` records their locations. Only summaries and small CSVs are committed. The failed named-fault result is retained before further mechanism changes;the completed retained-fix stream2324 is not repeated.
