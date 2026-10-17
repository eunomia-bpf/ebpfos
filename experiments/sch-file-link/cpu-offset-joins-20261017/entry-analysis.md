# Scheduler entry after preserving CPU choices

**Scheduler linked in place:240/827 (+1).** Core93/331, fair27/87,
rt5/42, deadline17/76; [every file](files.csv). The generic C++
[CPU-offset PHI/select rule](analysis.md), commit `a410488c8`, newly admits
`update_rq_clock` and `cpu_util` as complete programs. The existing entry
pipeline now links `update_rq_clock` at its original native entry, with its
actual compiled `sched_clock_cpu` callee retained. `cpu_util` still refuses
entry preparation: `packet_descriptor`, then `needs_register_abi_lowering`
(native four arguments, compiled three with a scalar tail). It is not linked.
`update_group_capacity` retains its earlier nonwritable typed destination.
[Preparation verdicts](entry-preparation.csv), [actual entry candidates](entry-data/candidates.csv).

Three fresh4-CPU/2GiB KVM boots run separate native, normal-switch and
forced-failure arms using the existing RT controller, manager and scheduler
workload. Both compiled arms admit and link all343 functions together:
240 scheduler and103 others, with waves281+61+1. All342 earlier function
records and object/authority paths remain identical. The new entry is offered
at the next switch; all343 offers are processed in each compiled arm.
Both arms restore all343 native entries, with zero loader, cold-link,
controller or duplicate-observation failures. All7168 retained entry-byte
observations match; direct jump targets are independently decoded against
compiled exports, and restoration matches the original native bytes.
[Arms](entry-data/arms.csv), [waves](entry-data/progress.csv),
[offers](entry-data/offer-receipts.csv), [split byte checks](entry-data/entry-byte-parts.csv),
[journal](entry-data/journals.csv). Four actual new-function loads admit with
614 processed verifier instructions each, without retries; [load receipts](entry-loads.csv).

Native produces two complete BusyBox output blocks. Normal switching
produces59, including two after all343 functions are active. Forced failure
produces54 complete blocks and a25-byte partial tail before the intended
failure. Every complete block equals native output; the partial tail is not
counted as a complete comparison. [Workload counts](entry-data/workload.csv).
The343 linked functions include134 members of the canonical1012-function
BusyBox input (`paths-01.csv`). Initial unpublished extraction mistakenly
used the8897-row closure worklist (`functions-01.csv`); raw initial tables and
the source correction are retained, then extraction was repeated from the
same guest evidence. No compiler or KVM run was repeated for that correction.
There are no new timing samples, individual execution-hit counts or
per-function state differentials; entry publication and matching complete
workload output do not prove every linked function was called.

This uses ordinary existing C++ image/field relocation, storage, argument,
register-entry, export-ABI and compiled-import passes, with no new runtime or
kernel change. Runtime image Linux7.1.8,8459 bindings: vmlinux SHA256
`3e8f9bd6039b42ed6ab74fd262930c0e6559782c1f153a1ed4dba92c3b842f7c`,
boot SHA256 `9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d`.
LLVM18.1.3/BPFv4 and the approved typed-store/global-argument checks remain;
all instruction/state budgets and the image's historical2048-subprogram
ceiling remain unchanged. The earlier paired admission uses the separately
identified SC image in [the rule analysis](analysis.md); these are fresh
RT-image loads rather than borrowed admission receipts. This scoped entry
arrival uses the established342-function runtime set, not a whole-image batch.
[Exact runtime image identities](runtime-images.csv), [unchanged runtime tools](runtime-tools.csv).

Raw commands, entry preparation, image/tool inputs, native/normal/failure
serial output, verifier/JIT exports, source and journals remain under
`results/sch-cpu-offset-joins-20261017-14/`, especially `runtime-kvm/`.
Stable new source/object/authority artifacts are in `artifacts/update_rq_clock/`;
[artifact extract](entry-handoff.csv). `current-functions.json.gz` retains all343
entries for RT's next switch without depending on the owned build directory.
[Input archives](archives.csv) preserve exact compiler and execution inputs.
After execution analysis commit `6a8214c00` was pushed, both archives passed
full CRC/hash readback and all5030 owned files matched archived contents byte
for byte. The one owned build directory is removed; all343 stable runtime
source/object/authority triples remain outside it. [Retirement counters](retirement.csv)
use lstat for allocated file blocks, including symlinks without counting their
target blocks twice. These counters are not net filesystem reclamation.
Previous providers, raw KVM evidence and borrowed image/build trees remain.
Remaining SCH build roots:0.
