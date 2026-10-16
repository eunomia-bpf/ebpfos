# Validated filesystem-lifecycle costs, with large variation retained

Two ordinary native/compiled guest pairs reverse guest order. Each native guest
runs two fixed rounds; each compiled guest runs one per independently loaded
copy of the same unchanged four filesystem bodies. A case timer includes mount,
directory/process creation, all file operations, inode-uniqueness validation,
cleanup and unmount. Worker creation-loop timers include data/metadata checks
and syscall costs, excluding the later all-worker uniqueness rendezvous and
cleanup. These are validated workload costs, not bare syscalls or kernel-call
latencies. [All lifetimes](../safety/inode-lifetimes.csv),
[worker timers](../safety/inode-workers.csv).

| Complete filesystem case | Compiled/native across both copies and pairs |
|---|---:|
| ramfs, one worker | 0.892–1.343x |
| ramfs, four workers | 1.038–1.655x |
| tmpfs, one worker | 0.665–1.480x |
| tmpfs, four workers | 0.973–5.037x |

[Every ratio](inode-case-ratios.csv). Each case/copy has one compiled sample
against the median of two native samples in its guest pair. The slow second
compiled guest and both copies stay in the extract. The large cross-run/copy
spread cannot establish a stable compiler price, scheduling cause or policy
benefit. These source bodies contain no policy change.

Whole-command ratios are BusyBox 0.836–0.969x, CPU accounting 0.535–0.976x,
round-robin workers 0.892–1.074x, pipe/syscalls 0.761–0.990x and the complete
four-case filesystem command 1.016–2.235x. Favorable unrelated ratios do not
show an optimization. Separate counted guests establish actual CPU/entry use;
their timings are not ordinary-cost estimates and no observer subtraction is
made. No new per-call nanoseconds are measured; earlier
[statx](statx-analysis.md) and [inode/default-proc spans](current-cohort-analysis.md)
retain their own scopes. [All jobs](inode-workloads.csv),
[command ratios](inode-job-ratios.csv).

Raw: `results/ev-eval-20261016-28/`. Six serial real KVM guests, four vCPUs/2 GiB,
use the retained Linux 7.1.8 #6 image
`results/rt-rebind-20261016-01/execution-image/bzImage`, SHA256
`6d83e7d9698d74e344faa149337e50960726bc8917da48ee1bb6177110ce7481`.
Actual before/after clocksource readbacks are TSC; they do not prove cross-CPU
synchronization. Source objects are the frozen RT281 handoff's LLVM 18.1.3
BPFv4 emissions. Root JIT bytes/processed instructions are count_mounts 408/226,
deactivate_super 160/59, statx 222/74 and get_next_ino 254/83.
[Fresh admissions](../safety/inode-admissions.csv).

The static C client uses GCC 13.3.0 with no warnings. The evaluation C++
controller uses Clang 18.1.3, frozen handoff RT implementation/headers, static
libbpf and retained field-authority objects. Manager and removable counters use
BPFv3. The retained scheduler-load utility is extracted from EV26's archived
inputs; no product compiler or runtime is rebuilt against current concurrent
edits. Exact build argv, warnings and compiler-discovered source/header closure
are retained in `built-source.tar.gz` and `counter-source.tar.gz`.

The inherited 2,048-subprogram cap (upstream 256) and million-instruction limit
are unchanged. No kernel, product-runtime, native registration, verifier/JIT,
authority or budget change, no new source policy and no whole-image batch.
This is partial native Linux. [Runner](../inode_run.py), [reader](../inode_report.py).
