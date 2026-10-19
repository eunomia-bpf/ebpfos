# RQ2: newly available file, pipe and memory bodies

**The two-order comparison adds 19 common-class functions, taking the published
union to 185/266.** Eight KVM boots pass all 192 checked workload windows; all
23 bindings activate and restore. Twenty functions produce compiled samples,
19 have common classes, and 54,347 retained samples have zero observer recursion
losses. pcpu_block_update remains sampled without common inputs; three syscall
wrappers have no completed call to their retained named entries on this image.
[Every function](scale-functions.csv), [counts](scale-summary.csv),
[repeat results](scale-function-repeats.csv). The coverage union is 205 active,
191 sampled and 185 with common classes across separate image/protocol runs;
these are not simultaneous counts. The remaining 81 are 61 inactive, 14 active
without completed samples and six without common inputs.

The same eight jobs run three times in each boot. Order reverses in the second
repeat, ordinary boots have no call probes, and both forms disable ASLR in the
workload children. Native and compiled checked output hashes agree for every
window. Actual TSC clocksource checks pass before and after each boot; user
CLOCK_MONOTONIC and the probes' bpf_ktime_get_ns use that same clock.
[All windows](scale-workloads.csv), [whole-command ratios](scale-workload-ratios.csv).
The ordinary compiled/native median ratios across the two repeats are:

| Workload | Ratio |
|---|---:|
| BusyBox, CPU hotplug and scheduler workers | 1.004–1.053 |
| Files | 1.038–1.392 |
| Pipes | 1.102–1.243 |
| Fork/BusyBox exec/wait | 1.138–1.237 |
| Memory protection changes | 1.382–3.205 |
| Syscall mixture | 1.594–1.945 |
| Devices | 0.986–1.053 |
| Software performance counters | 0.544–1.206 |

These runs replace these 23 functions, rather than the earlier profile's 162.
They do not measure the completed eBPF kernel. The large repeat spread and
different ordinary/observed results remain visible; no faster repeat is chosen
as a compiler price and no probe cost is subtracted.

Actual native/JIT inspection covers the 12 largest positive span differences,
96 root bodies across the four compiled boots. [Code counts](scale-code-counts.csv),
[decoded call edges](scale-code-edges.csv). proc_tgid_stat has the largest class
median gap, 4,925→6,020.5 ns: its root grows 4→22 instructions/20→61 bytes with
four NULL guards, and both versions call do_task_stat. vmstat_cpu_down_prep is
1,980→2,975.5 ns, with 9→16 instructions and an extra original-layout per-CPU
address helper before the same __cancel_work_sync. These much larger callee spans
cannot be assigned wholesale to the few added instructions. generic_update_time
is 880→1,010 ns, with one checked read, four NULL guards and 21→61 instructions;
inode_update_time is 110→160 ns with five NULL guards and 100→191 instructions.
All 12 inspected roots have zero generated loop-context bytes and zero JIT
loop-check edges; this cut supplies no new loop-state cost. The earlier scale
study retains the measured loop-bearing examples. These structural observations
identify checks, boundary calls and code growth without claiming an unmeasured
nanosecond cost for each cause. Rounded equal medians are not zero-overhead
proofs. Kernel pointee state and ordinary binding cost remain unisolated.

Report replay reproduces all 14 CSV extracts exactly, and code replay reproduces
both code tables exactly. Archive CRC and 14 report controls pass.
[Readback](readback.csv). Raw comparison output is `primary/` under the raw root
below. Across the main comparison/diagnostic studies this adds eight boots/192
windows, for 40 boots/852 passing workload windows; this pilot and failed task
attempts remain separate.

The three syscall wrappers also prepare on the existing task-context image,
but each refuses load: its real native callee is not registered for that program
context. [Exact refusals](task-refusals.csv). The first attempt stops on dup3;
two separate compiled-only boots test mseal and munmap independently. A preceding
native boot passes five workload windows, including 25 explicit syscall fixtures
with exact argument words/results and fixed page bytes. The three new fixtures
use EBADF for dup3, invalid mseal flags and an unaligned munmap address, preserving
the mapping. No compiled workload runs after any refusal, and no task-context
price is added. These four boots are outside the comparison counts. Raw output
is `task-pilot/` and `task-refusal-__x64_sys_{mseal,munmap}/`; the exact three
prepared objects/IR/tables are in `task-derived-inputs.zip` (CRC checked).
The runner now reports the controller's actual early-exit code and raw path when
it stops before writing a summary, instead of hiding the refusal behind a missing
file exception. The native registrations remain unchanged.

The focused pilot loads and activates 23 original functions together on the
existing WK image. Four separate native/compiled KVM boots pass all 32 workload
windows and restore every active entry. Twenty functions have completed compiled
call samples; 19 have common sampled argument classes. This is a pilot, with one
window per job and no reversed run order, rather than the final scale comparison.
[Counts](pilot-summary.csv), [functions](pilot-functions.csv),
[workload windows and checked output hashes](pilot-workloads.csv).

Recovery starts from the 100 names without a published matched price, excludes
the 179 lowered bodies already consumed by the first scale preparation, and
finds 29 newly retained WK bodies among the remaining 48 names. Nineteen still
lack a retained body. The selected bodies and each original function's recorded
field permissions pass through the existing cold entry compiler; no source
rewrite, new native registration, verifier rule or budget change is made.
Source annotations added: **0**. [All preparation outcomes and source locations](preparations.csv).
The six preparation refusals are retained, including two source/native argument
layout disagreements, two argument requirements, one missing trace site and one
unestablished indirect target set. They receive no compiled price.

Raw evidence is `results/u-overhead-arrivals-20261019/`: `entry/` contains
preparation diagnostics, `pilot/` contains four KVM boots and their compressed
serial/output archives, and `derived-inputs.zip` retains the 29 selected lowered
bodies, original field tables, 23 prepared objects/IR/tables and manifests.
The archive passes full decompression/CRC readback. Canonical IR, BTF and images
are referenced in place. The image, native-boundary compiler and runtime tools
are the existing WK/runtime358 and u-entry-spans inputs used by the first scale
study; the NULL-use pass is the repaired task study version from ef5fc4d4d.
The actual commands and input hashes are retained with each preparation/boot.

The observer samples every entry and retains at most 128 completed calls per
CPU and window. It uses the same monotonic clock in both forms, matching the
first five scalar words and pointer NULL states with job, CPU, window and
context-switch class. Mutable pointee contents are not equated. These are
observed body/callee spans, including probe cost; ordinary workloads are separate
boots. Pilot observer recursion losses are zero. All 14 existing report controls
pass (`report-controls.log.gz`). Its results remain separate from the completed
two-order, three-window comparison above.
