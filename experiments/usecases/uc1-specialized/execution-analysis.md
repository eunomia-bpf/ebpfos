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

## Original VFS body engagement and target rebinding, November 15

With AUTOBIND enabled in the current isolation Native base, job 1015 tries
the original vfs_read observation using the unchanged 4096-record/read,
two-second application diagnostic. The kernel faults before the application
window, in ebpfos_kop_atomic32_instantiate+0x34 during program load. The
original witness had packaged a 05:17 prepared object against a Native base
relinked at 06:22. The fault payload is 0x11603, while the current atomic32
ID is 0x11603 and its payload ID field is declared at shift 8. The old
prepared bindings name atomic32 ID 71148; the current target ID is 71171.
This failed run and its complete kernel trace remain in raw.

Commit 76f9ed53e1 extends the existing target-binding module to extract
retained IR's operation names with census-unit --bindings, resolve those
names with koperation-ids against the actual target ELF, and use the
existing relocate backend. The original witness now re-emits the unchanged
IR with source invariants and its original constant-pool namespace. No
verifier/runtime/compiler admission check or policy specialization is added.
This handles the target-ID difference generically rather than patching the
faulting opcode or adding a kernel null guard.

Job 1017 succeeds with the rebound original. Normal load and execution are
verified; the publication receipt has one entry linked and one restored,
with both errors zero. Hardware observation stops exactly at the armed
vfs_read JIT entry in task ycsb. Fifteen other BusyBox stops remain in the
trace; they are stops, not invocation counts. The observer's 4096-byte
interval is an address-observation range, not a measured function length.
Database and peer read-error counts are zero and integrity checks pass.
The short database/peer overlap and diagnostic breakpoints support no timing
claim. Current task-view engagement also supplies no per-file scope or
already-open-file switch evidence.

Raw directories are TREE/raw/usecase-applications/
20261115-autobind-read-original-body and
20261115-autobind-rebound-original-body. They retain the failed input
context, corrected operation binding table, publication, registers,
application output and witness. The queue workers name kernel checkout
0c04c3de0d; the boot-image identities are separately retained in inputs.json.
Fixed source-controls job 1016 is queued behind the existing shared Source
writer 1012 before this workstream pushes the tools/aot change. The whole-image
nginx cost reference and the 14.067% saving threshold remain unchanged.
