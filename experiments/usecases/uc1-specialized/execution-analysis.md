# Original request-body execution on the installed Native base

## Question

Does a real application request execute the ordinary Linux body published by
the transaction, before any specialization or performance claim?

Job 1000 establishes one such execution: YCSB reaches the verified original
`__x64_sys_read` body while its database cgroup's rule is published. Earlier
successful publication receipts alone did not establish that execution.

## Setup

The existing q3 LevelDB/YCSB workload uses 4,096 records and reads, its existing
peer, four vCPUs and 2 GiB guest RAM. These are short debugger diagnostics,
with no change to the performance benchmark. The guest boots the installed
isolation configuration's Native image: 5,014,528 bytes, mtime_ns
1794720512607751695. Native vmlinux is 153,120,800 bytes, mtime_ns
1794720506084743752. This base was installed by the completed build/control
chain 985/986. The workspace checkout at execution is kernel 953c1bcebf;
that checkout is not the identity of the older installed image.

The configuration has PTVIEW and ENTRY_LINK enabled, AUTOBIND and PLT disabled.
The driver reuses a single current original object from `inputs/prepared`,
the shared `image-link` and shared QEMU RSP observer. `perf-case-witness`
packages that object without rebuilding Native or Source. The selected
controller records `0::/database`; the publisher stays alive until the
application finishes and the observation closes.

## Results

The [complete extract](execution-witness.csv) retains failed attribution and
no-hit windows as well as the final application hit.

| Job | Published original body | Execution tier | Observation |
|---|---|---|---|
| 990 | filemap_fault | trusted after normal rejection | Armed; no entry hit in this window |
| 992 | vfs_read | verified | Armed; no entry hit in this window |
| 993 | __x64_sys_pread64 | verified | Armed; no entry hit in this window |
| 995 / 997 | __x64_sys_read | verified | Exact entry hit; task attribution unresolved |
| 998 | __x64_sys_read | verified | Exact entry hit; caller is BusyBox |
| 1000 | __x64_sys_read | verified | Exact entry hit; caller is YCSB |

In job 1000, program 5 and target BTF ID 59024 identify the publication.
Live BTF-resolved metadata gives entry `0xffffffffa000015c`, length 31 bytes.
The stop packet is T05; RIP equals that entry, inside its JIT range, with
instruction bytes `0f1f4400000f1f00554889e5488b5760`. Current-task memory
reads identify `comm=ycsb`. Both the normal verdict and actual execution tier
are verified, with verified_error=0. The publisher links and restores one
entry, and debugger detach returns OK. Database and peer read errors are zero;
the final integrity scan checks two tables with zero failures.

Fifteen intervening BusyBox stops are retained with their registers, task
identity and step/rearm replies. They are debugger stops, not an invocation
count: multicore breakpoint and single-step handling can expose pending stops.
The observer now optionally continues past other tasks until the requested
application or the end of the window. Existing callers without an expected
task keep first-hit behavior.

Two observation defects were corrected in the shared helpers. At these kernel
stops, active `gs_base` holds the per-CPU relocation delta; `k_gs_base` is zero.
The synchronized bulk and individual register replies agree. The selected
image's `current_task` GS displacement is its ELF symbol value, not merely the
relative offset in `percpu-layout.tsv`: Native uses `0xffffffff82469020`,
whereas AOT uses `0xffffffff83589020`. Adding only relative 81952 produced E14.
The final helper reads the selected image and uses the full symbol displacement.
These are host debugger changes; no admission, kernel or call-path check was
added. QEMU documents virtual memory as the debugger default and exposes
active GS separately from the saved kernel-GS register in its
[x86 register implementation](https://github.com/qemu/qemu/blob/v8.2.2/target/i386/gdbstub.c#L155).

## Limits

This is an unchanged syscall wrapper calling its ordinary read path. It is
neither an optimized private read chain nor per-file publication, a positive
Native specialization result, or proof that every invocation is selected.
The short peer finishes before the database, so this diagnostic supplies no
concurrent peer-performance claim. All rates and latencies include debugger
pauses and stay in diagnostic output.

Source inspection explains a relevant route boundary: `task_rule_resolve`
binds a task text view only with AUTOBIND, while syscall-table selection is
unconditional. Thus compiled-in per-object hooks do not themselves activate
non-syscall function-only cgroup plans on this image. A pread no-hit window
also does not prove that the application issued a pread. Scope-valid object
table binding and an optimized body's actual engagement remain required.

The raw output for every row is under
`/workspaces/store/trees/edit-loop-native/raw/usecase-applications/<run>/`:
inputs.json, witness.json, registers.json, compressed publication receipt,
controller cgroup, application output and integrity results. Earlier observer
errors and the old diagnostic `policy_variant=readaround` label remain in raw;
those runs loaded originals, not a readaround policy. New diagnostics label
the actual original function. No historical performance number is rewritten.

## Conclusion

An application's verified original entry now has direct execution evidence.
Native-first specialization still needs a valid per-object invariant, selected
and foreign-file correctness, mid-run switching and paired Native improvement.
The last complete whole-image nginx cost remains 1.163699; its whole-path
elapsed saving threshold remains 14.067%, with no new performance gain claimed.
