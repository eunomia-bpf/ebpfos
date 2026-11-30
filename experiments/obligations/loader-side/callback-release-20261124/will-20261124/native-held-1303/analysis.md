# Native held-version retirement, first boot (RQ2/RQ4/RQ5)

Native1303/trial1795516587020528408 completes with returncode0 and the
existing application checker reports passed. This is the first full held
version boot on will, not the completed repeated-boot retirement experiment.
It uses frozen c642 Native, the actual Native2470 ext4 package,2GiB/four
vCPUs and the original11x30s/10-update workload. The regenerated approved
map_create prerequisite uses the previously recorded single component C
frontend. This run builds no image: CC/LD/AR0/0/0. Guest libbpf workload
builds are application activity and remain in the original workload logs.

| Observation | Result |
|---|---:|
|Actual loaded execution tiers|842 trusted,0 verified|
|Publication/restoration receipt|800 entries,36 operation tables; errors0/0|
|Policy controller graph|614 function members,36 operation maps|
|Segments / policy updates|11 complete /10 successful|
|Held programs at startup / current holder at rollback|842 /842|
|Reviewed stored-address sites with held graph coverage|284 discharged,0 open|
|Post-loader queue/start/end triples|100|
|Triples correlated to a kept-file write by its task and time|8|
|Kept inodes / completed trigger writes|10 /100|
|Trace overrun / commit overrun / dropped events|0 /0 /0|
|Redis keys checked / mismatches|8000 /0|
|Loader, build loop, pgbench, pg_amcheck status|0 /0 /0 /0|

The original image-link and its controller exit before the recorded
CS2_CALLBACK_POST_LOADER barrier. Callback witness4417 keeps its original
FDs to inodes19–28 and writes only after that barrier. The reader uses the
upper end of the barrier's10ms /proc/uptime bin and matches queue, start
and end by the same boot's opaque work-structure value. All100 resulting
triples name the tracepoint-filtered private callback address
0xffffffffa016a000. BPF program158/BTF134 exports that address as
ext4_end_io_rsv_work, and remains owned by independent holder3596 at
rollback. The printed trace symbol aliases this address to another BPF
symbol; the enabled numeric function filter and actual JIT/BTF export
establish ownership, rather than the alias spelling. No unmatched triples,
unfinished executions or panic appears in the inspected capture.

The8 write-correlated triples have queue PID4417 and timestamps inside
one recorded pwrite/fdatasync interval. Other completed callbacks come
from nginx, PostgreSQL, compilation and I/O tasks. The100 trigger writes
are not100 observed callbacks on those ten specific inodes. The constructor
return probe and both diagnostic work kprobes failEINVAL; the three stock
workqueue tracepoint filters succeed. Ten release probes also failEINVAL.
Consequently there is no direct constructor/inode/work pointer join or
last-free event, and no complete unobserved-release claim. The observed
callbacks execute code whose owner remains held; this is evidence for
the retained-reference mitigation, with the missing joins kept explicit.

The holder's startup fdinfo checks cover all842 distinct program IDs.
The fresh rollback bpftool inventory independently names holder3596 for
all842. This typed current ownership is a program-reference witness even
though the old capture missed this global holder's per-FD files: cgroupfs
was absent, and that reader only enumerated scope members and image-link.
The standalone checker now accepts either an observed program FD or the
current kernel program/PID ownership for each containing graph, with
version and acquisition-before-retirement still required. A different or
absent current owner remains open. The global capture has separately been
corrected to enumerate program-owner PIDs and their status/fdinfo; future
boots observe those FD numbers directly. This change affects observation
only and does not change any image, loader or retirement mechanism.

The284-site result is a sub-obligation result. Complete692-IR escape
coverage remains missing, and no physical release is attempted while
long-lived slots may be reached. It does not close the whole retirement
obligation or replace the ten-row historical package reports. Repeated
boots and complete state/drain premises remain open.

Retained memory is reported in separate fields: program JIT24,425,202B,
program memlock14,872,576B,1,241 unique referenced maps with reported
memlock6,415,880B, and holder startup RSS15,126,528B. All referenced maps
are resident at rollback. Shared map/BTF/runtime pages and allocator
overhead prevent treating these fields as an exact physical increment;
the startup RSS is not a fresh rollback RSS measurement.

Host controls1307 pass144 rows, including current-owner and wrong-owner
cases.1309 selected a nonexistent unittest class and ran no assertions;
1310 uses the actual existing application-image contract and passes.
1308 reads the actual completed KVM records;1311 adds retained map charges
and trace loss counters from those same records. All host jobs also have
image CC/LD/AR0/0/0 and run no guest. Raw guest archive/serial and compact
CSV/JSON evidence are retained here and at the original tree run path.
AOT1306 is running with the same held-version diagnostics and settings;
its result is not included in this Native boot.

Configuration provenance: `configuration.json.gz` preserves 1 original submitted command and resource snapshots from this directory. Each entry identifies its original request and retained raw-store location. These are request configurations; the receipts and analysis above provide execution outcomes. No command was rerun to package these snapshots.
