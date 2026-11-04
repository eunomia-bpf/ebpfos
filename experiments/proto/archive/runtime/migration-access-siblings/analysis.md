# First completion released a still-pending sibling's access

The [single-continuation handoff](../migration-access-handoff/README.md) measured
one reservation transferred across parent return. The [publication window](../migration-access-ready/README.md)
measured a child releasing access before its parent finished a write. Here the
parent actually returns before either continuation begins, but its one
reservation covers two separate pending records. This tests group completion,
with no publication failure, cancellation, record reuse, count wrap or undo.

The common C body reserves access by CAS, performs the parent's counter update,
initializes both records and records remaining work as two. Each continuation
claims its active record, uses its saved offset, increments the counter and
atomically decrements remaining work. The first-release policy subtracts access
when remaining was two; the last-release policy does so when remaining was one.
Thus both release exactly once for the parent's group. A following ordinary
write takes and releases its own reservation. No policy clears another count,
underflows a count or retries a side effect.

All calls are serialized on CPU 1 inside each guest, with an actual return
between entries. This isolates the interval between sibling completions without
needing a held invocation. A fresh ARRAY map stores 40-byte shared state
(counter, marker, version, remaining and release policy), another stores two
24-byte continuations (offset, increment and active), and a third stores an
88-byte report. Native uses ordinary storage for the same C body; compiled
execution uses actual map values. Actual map information and all nineteen BTF
fields/offsets are checked. Records are explicit fixture inputs, not generated
continuations or actual Linux workqueue items.

| Policy | After first completion | Close / first copy | After second completion |
|---|---|---|---|
| Release first | Access 4→0; one pending record | 0→1 / copy succeeds, ready=2 | Saved offset updates marker; remaining→0, no second release |
| Release last | Access stays 4; one pending record | 4→5 / copy rejects 16 | Counter update releases 5→1; second copy succeeds |
| Finish before close | First releases, then second completes | 0→1 / copy succeeds | No pending record when copying begins |

Every one of sixteen trials per policy per guest follows these transitions.
In trial zero, initial counter 100, marker 1,000, parent +1, first continuation
+3 and second +5 should produce counter 109. A following +9 and read bias 14
then produce counter 118, marker 1,000 and final return 132. First-release copying
instead produces counter 113, marker 1,005 and return 127. Its second continuation
returns 1,005 rather than 109. Parent and first-continuation returns remain
correct under every policy. Final version is ready=2, remaining work is zero,
records are inactive, and both reservations/releases balance even in the
corrupted cases. A final-state count check alone misses the earlier unsafe copy.

Only attempt: `results/proto-migration-access-siblings-20261011-01/`. Clang
18.1.3 compiles native x86 and BPF `-mcpu=v3` at O2; C++ links the existing
canonical static libbpf archive in place. Separate native and compiled Linux
KVM guests execute 48 trials and 432 source entries each: 48 parents, 96
continuations, 48 closures, 96 copy attempts (48 migrations, 48 rejects), 96
reads and 48 following writes. Each guest takes and releases 96 reservations.
The independent extractor reconstructs every event, record, count and return
and compares exact native/JIT histories. TC return zero and syscall success
remain separate from the source's copy rejection return 16.

All 48 stock loads admit 239 BPF instructions / 1263 JIT bytes /
1 function. Verification processes 318 instructions,
22 total and 22 peak states at the unchanged
1,000,000 work limit. Full level-two logs are 84601 bytes each within
the inherited 16 MiB logger. Saved translated/JIT bytes and function lengths
agree with actual queried sizes. First builds, both guests and first extraction
pass. Unexpected errors and recursion misses are zero.

The runner archives and reuses [transport](../../../../../archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py), reading
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place (SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`).
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and 1,024 MiB.
The image contains project services; the fixture uses ordinary TC/map/atomic
verifier and JIT paths. TSC instability appears in native. No timing or product-kernel boot claim
is made. Executed source, IR, objects, machine bytes, identities, guest/verifier
logs and extraction output remain compressed and untracked.

One transferred reservation can protect a group only if it remains until that
group's last protected access. Last-completion release preserves this controlled
pair. Concurrent siblings, adding work during completion, partial submission,
retries, cancellation, owner death, source lock/RCU discipline, generated
continuations, whole-call quiescence and code retirement remain open. The group
count is a diagnostic, not a proposed per-call product charge. No compiler,
kernel or verifier rule changes.
