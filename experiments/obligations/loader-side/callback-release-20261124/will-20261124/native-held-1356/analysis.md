# Fourth Native held-version boot (RQ2/RQ4/RQ5)

Job1356/trial1795527138491540404 ends15:53:31 UTC with return1. The guest
export completes with return0, but the full application regression fails:
build6 returns2 after six successful builds, and segment-build-loop.rc is2.
The retained kernel log records OOM killing cc1 PID17374; build.log records
the same compiler failure. No settings are changed and this failed boot is
not discarded. Image CC/LD/AR0/0/0; libbpf compilation is the user workload.

| Observation | Actual result |
|---|---:|
|Loaded trusted / verified|842 /0|
|Published/restored entries|800 /800; errors0/0|
|Published/restored operations tables|36 /36; errors0/0|
|Completed segments / updates|11 /10|
|Held programs / matching fresh rollback FDs|842 /842|
|Reviewed held-reference site subclauses|284 discharged;0 open|
|Complete post-loader queue/start/end triples|102|
|Triples correlated to witness writer PID and interval|13|
|Witness writes|100|
|Trace overrun / commit overrun / dropped|0 /0 /0|
|pgbench / pg_amcheck return|0 /0|
|Redis keys checked / mismatches|8000 /0|

Reader1397 returns0 on the actual retained files. Independent holder10539
still owns all842 programs, callback owner158 remains held, and every fresh
fdinfo join matches. No unmatched/unparsed/incomplete workqueue triple or
observed panic precedes upgrade completion. Constructor/work-pointer and
last-free joins remain unavailable; a write interval is not a direct inode
identity proof. Complete692-IR escape coverage and physical drain remain
open. The284 result is the held-reference subclause, not a full retirement
or ten-obligation proof.

Memory fields remain separate: JIT24,425,202B,program memlock14,872,576B,
1241 resident referenced maps with memlock6,415,880B,and holder startup
RSS15,036,416B. They are not an exact summed physical increment.

The host-client subsystem labels baseline_only:true/upgrade_executed:false
and passed:true do not describe the whole experiment. Actual kernel loader
receipts and eleven segment records establish publication and rollback;
the final application checker/queue return and failed compiler establish
the workload failure. These original client labels are retained unchanged,
not used to promote a pass or erase the real transaction.

There are now four Native boots with callback evidence and two whole-
application passes; the two OOM boots remain failures. Native callbacks
across those boots total444 complete post-loader triples and24 writer-time
correlated triples. AOT remains its separate112/1 first boot. No isolated
performance ratio is claimed beside the active census. The six dependent
retirement submissions did not run after1356's failure; retain their queue
states and replan after stock/case3/quiet priorities rather than treating
them as executed boots.
