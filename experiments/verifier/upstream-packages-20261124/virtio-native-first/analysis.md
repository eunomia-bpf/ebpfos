# virtio-net Native normal verifier, first pass (RQ2/RQ5)

Job1314/trial1795519916890029800 completes its guest and orchestration with
return0. The101-program retained package yields21 verified,78 rejected and
2 load-infrastructure records; none is classified incomplete.21/101=20.79%
is the confirmed share, with two proof results still open. This is normal
verify-only admission, not component execution, publication or a safety
proof of composition. Kernel/program bytes and the recorded6,144MiB/four
vCPUs/four loads/60CPU-second/log15/16MiB settings stay fixed. Image
CC/LD/AR0/0/0, producer0.

| Ordinary refusal class | Count |
|---|---:|
|pointer_provenance|49|
|offset_bounds|7|
|memory_bounds|7|
|call_structure|7|
|other|5|
|register_initialization|3|

The two open entries are object-18.o/virtnet_destroy_page_pools and
object-73.o/virtnet_get_strings. Their exact attempt records show child_status9
(SIGKILL), no syscall result and no terminating diagnostic. They prepared
929 instructions/21 func-info records and282 instructions/one func-info
record respectively. No OOM kill, panic or soft lockup appears in this
guest's retained kernel log. The records do not distinguish a hard CPU-limit
kill from another SIGKILL source, so no particular kill cause is asserted.
These stopped attempts are separate from the78 ordinary verifier refusals.

entries.csv preserves all101 object/program/function rows and classes;
diagnostics.json.gz preserves full logs. The two attempt JSONs and the
kernel log are retained alongside them. An unknown-only replay selects
these two through the same census runner, within its existing20-entry
failure-isolation partition. No per-load resource setting changes and no
prior verdict is overwritten. Actual verified-tier replacement still needs
its own fresh kernel tier and publication/restoration receipts.
