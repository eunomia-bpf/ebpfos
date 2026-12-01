# Release worker entry journal observation

The prior Native 2528 and AOT 2530 probes observed queue-entry headers and
queue/start/end associations. They did not read the worker's actual argument
at entry or the reference arrays it owns. The owner-storage report 926abf7fea
also leaves per-request adoption and composition handoff unimplemented.
The frozen RCU grace periods do not themselves drain surviving inode owners.

Use the existing QEMU RSP hardware observer for one untimed Native observation
population. Arm the same-boot exported `retained_entry_release_work` address
when its existing LOADER_JIT_FUNCTIONS metadata arrives. It may have run before
arming; a missing hit stays missing. This observation does not delay the loader
for a new handshake, replace a callback, mutate a reference, or change a
publication outcome.

At the first hit, preserve the stopped CPU's registers, current task/comm/PID,
saved callback pointer and raw work argument. If that work's saved function
matches the armed address, use the frozen entry_set BTF layout to read its
header, count*2 program slots and code_count code-program slots. Read exactly
the declared slots in packets of at most 1024 bytes, retaining raw bytes and
partial errors. For distinct nonzero bpf_prog pointers read aux, id and refcnt
using the frozen BTF offsets. Also record this worker's mm and active_mm.
This is one worker-entry snapshot; it does not identify all owners of a
reference, establish originating request composition, or prove reclamation.

The command in plan.json reuses Native 2470 and release repair 2294, the same
map_create package, real nginx/Redis/PostgreSQL/libbpf-build applications,
2 GiB/four vCPUs, host CPUs 0–3, eleven 30-second segments and ten updates.
It adds --witness --capture-journal-body. The observer pauses make this an
untimed diagnostic, not a replacement performance estimate. All previous
cohorts, failures and OOM outcomes remain as recorded. No candidate userspace
FD holder, guest/tool/kernel/image/Native build or new admission condition is
introduced.

Three synthetic byte-reader controls pass: zero arrays, paired slots with
NULL/repeated pointers and cross-array deduplication, and a 129-slot array
whose final packet is exactly eight bytes. They check the observation reader,
not kernel execution or lifetime. Two edited Python files parse. Exact CLI
dry run returns 0 and checks the generated 13,711-byte BusyBox shell syntax;
all 1,697 package file references are present. The per-worker CC/LD/AR count
remains pending until its actual log ends. No make invocation is needed.

After the run, retain the complete witness and error files, original metadata,
trace and worker log. Join actual aux IDs to retained program inventories and
the old header/stock events where justified. Report declared/read slots,
NULL/repeated pointers, unique programs, failures, mm context and compilation
line count in a small CSV. Do not sum reference counts as memory or unique
owners. Check the actual repair program BTF against the layout before
interpreting a complete graph. This standalone observation never accepts or
refuses a load or publication.

Job 2542 completed; [primary witness and counts](primary-2542/analysis.md)
retain the actual hit, 1,228 slots/614 distinct programs, and ended worker
CC/LD/AR 0/0/0. `collect-plan.json` describes host-only collection of complete
application outputs, same-boot BTF and per-ID joins. It invokes the existing
application exporter and queue-boundary reader, then joins their evidence to
the saved debugger bytes. Its CLI dry run returns 0. Collection completed in host job 2543. [Full results](results-2542/analysis.md)
are published in 461b0a5d93; both jobs are terminal. No additional guest or
producer was run.
