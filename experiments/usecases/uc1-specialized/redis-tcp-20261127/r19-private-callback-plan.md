# R19: retain private callbacks through the real first iteration

Report2036 resolves the missing provider but ordinary analysis rejects both
I/O roots:callback function not static,recv2930/send262instructions. Explicit
support roots are exported by per-root extraction. The unchanged compiler
already retains direct private callees absent from the Native symbol set.

Execute each scan's actual first iteration as a direct noinline call,then
use bpf_loop for its remaining iterations. The same callback stopping result
controls whether more work exists. A callback returning continue establishes
n>0,so n-1 cannot underflow. For compaction,the original zero-trip comparison
returns0;otherwise copy the first real byte directly and use the same callback
for the remaining positive count. Its stack context counts copied bytes so
helper index restarting at0 does not change byte addresses or copy order.
No dummy call or unreachable retention branch is added. No source input is
truncated;the total iteration allowance and error/stop decisions are unchanged.

The real direct edges retain callback definitions within caller units,not as
separately exported support roots. Require noinline only for those edges so
the ordinary frontend cannot erase them before extraction. Use the original
three-root producer command with no --support-function. Verify the existing
host ASan/UBSan protocol cases and actual producer;inspect emitted callback
linkage,then this new source's first four-I/O ordinary/item19 report. Preserve
2036 and every refusal. Kernel/compiler/verifier/JIT/checks/contracts/grants,
6144MiB/4CPU/4workers/60CPU/log7/12GiB hostAS and workload stay unchanged.
Maps,mutex,cache policy and Native calls stay unchanged. Close's old siteopen60
remains unresolved and is not reloaded. No publication or performance claim.
