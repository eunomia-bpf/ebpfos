# U, V, P and RT

Recommend **four source visits per callback for this loop**. It saves259–266 ns
on 99–100-bucket scans against cleanup, positive in all three resident copies.
Separate KVM body medians at 100: native 133 ns, previous step-inlined939 ns,
four-step 696 ns. Empty scans remain 25 ns versus5.63 native. Eight's extra gain
over four and ordinary cleanup's gain over step reverse between copies, so
neither has a reliable additional long-case win. [Paired measurements](paired-summary.csv).

Four keeps the same eight-byte spill and 72-byte root state. Its callback grows
665→1860 JIT bytes versus cleanup. Within that callback,53 static IR loads
replace4×14, stores remain 4×12, checked-read calls4×2 and direct calls4×3;
inlined protected-range guard sites shrink from 4×5 to14. These are static
instruction sites, not the number executed on each path.
This does not isolate each check's time. Loop/state/setup work is the largest
measured fixed-object gap; [ranking and its missing coverage](contributors.csv)
keep spills, native calls and historical wide-arithmetic results separate.

Use [shape.cpp](shape.cpp) after the preceding generic source-step inlining.
The normal helper181 callback number must be unused, count N valid/constant
and exactly divisible by G, flags zero and helper result unused. Refuse a
callback with other uses or another helper driver. Compose G copies with
short-circuit returns, inline them with their real debug scopes, run ordinary
cleanup and set the driver's count to N/G. Preserve all function metadata
and linkage around LLVM18 body deletion; otherwise libbpf loses BTF function
information before verification. No source-name test selects this loop.

For CPUpri, the changed driver is `cpupri_find.bounded.group1`; the two outer
counts remain. The original source cut remains the bucket back edge after
index increment. Word5 still holds the source index; word0 phase1 resumes it.
The 72-byte record and its typed task/output/saved-argument pointers remain.
The CPU-priority object's address is still scalar in that record. No volatile
reader is inlined here: the previous direct-load attempt refused because this
scalar address did not carry a pointer proof. A cast or a non-NULL marker is
not that proof. Preserve the real typed `cpupri *`, lifetime and array bounds
through the source interface before trying that separate optimization.

The grouped entry-context objects are compressed as `entry-pair.o.gz`,
`entry-quad.o.gz`, `entry-oct.o.gz` under
`results/proto-sched-priority-callback-groups-20261015-01/`. Use the unchanged
matching authority table and P's `b9ba9ecd...` image. All 135 source originals
normally verify; live writer declarations remain 841. There is no new L1 load
interface limit or checker request. U/V should retain proof-work and code-size
costs when choosing a group size, rather than applying maximum grouping to
every effectful source loop.

RT still owns preparation, one linked publication journal and rollback.
These objects change a CPUpri body whose original entry ABI is still refused;
the prototype adds zero active entries. Do not credit its body speedup to
BusyBox until the source ABI is repaired and that entry is actually observed.
The separate live group is110, with all-task stack drain/physical retirement
still open. [Analysis and paired data](analysis.md).
