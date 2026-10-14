# Trusted source callers: original body and remaining origins

U's largest published open-boundary BusyBox group is **29 reference/trust
failures**. The first rejected operands come from **23 caller arguments,
four field/CPU-storage origins and two callback-container conversions**.
[The complete group extract and new checks](data.csv) separate those causes.
The unchanged WK cohort gains **0** admissions. A supplemental typed test
caller gains **one original body and one complete load**,
`ptrace_may_access`; it is not a BusyBox closure or an actual procfs caller.
WK's next containing measurement remains pending.

The previously committed generic forwarding rule is unchanged. Its required
`arg:trusted` contract is now exercised on this original Linux body, rather
than only on the address-only representative. The test entry obtains the
current task from stock helper 158 and calls the original with
`PTRACE_MODE_READ_FSCREDS`. The verifier checks the caller, then independently
checks the original global for every matching argument. The before compiler
accepts that caller but gives the independently checked body an untrusted
formal; its original spin-lock call rejects. The after compiler retains the
trusted task contract and admits both globals, at 22 processed instructions.
NULL and scalar 7 callers reject before the original body in the after arm.
No pointer is manufactured from an address or byte buffer.

All executable operands in the extracted original body, the before product
and the after product agree. Only descriptions and attached metadata change.
Its embedded lock address remains the original task offset; the stock native
prototype checks that member. Original `_raw_spin_lock`,
`__ptrace_may_access` and `_raw_spin_unlock` are existing declared native
dependencies. No new native entry, KOperation, kernel rule, budget or product
compiler change is made in this step. The paired authority files agree in
all three controls.

## Evidence and limits

Raw evidence is retained compressed in
`results/u-trusted-source-callers-20261014/`: `scope-*` contains six terminal
KVM load receipts, `execution-native-*` and `execution-bpf-*` contain the
separate execution outputs, and `identity.json.gz`, `source-origins.json.gz`
and `readback.json.gz` record the inputs and extract. [report.py](report.py)
checks the verdicts, unchanged original operands, authority equality and
all differential records. [source_origins.cpp](source_origins.cpp) reads only
the 29 selected derived units and reports each rejected call operand's SSA
origin. It changes no IR. The original 58 complete group receipts remain in
`results/u-native-trust-contracts-20261014/`; they are cited, not re-executed
or counted as new checks.

**2,048/2,048** same-task permission results match a separate native Linux
guest. Native `readlink("/proc/self/fd/2")` follows the original
`call_proc_get_link` path, which calls
`ptrace_may_access(task, PTRACE_MODE_READ_FSCREDS)` before resolving the link.
Successful native reads and the compiled original return allowed=1. This
is a bounded current-task comparison in fresh root guests. It does not test
foreign tasks, credential changes, denial cases, real procfs reference
transfer, or complete BusyBox execution. The compiled wrapper calls the
existing original native inner permission function; that boundary is part
of the approved stage. Rejected controls are never executed.

Compiler base is `bd50987d7b379309b147975c57983934649b2d8e`, with the frozen
forwarding change from `ca6cc33e9`; its existing before/after plugins are
reused. LLVM is 18.1.3. Actual L1 image is
`2922b6f3174a5d65008254680fb89734b263aea6ae45e0da4f019677cf5c357a`,
BTF-bearing vmlinux
`1e8a7570b1a3bf076219af2a83fd1b9064bc1851d6f5dda3b20380b81ebd2279`.
Separate native Linux image is
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Guests use four CPUs and 1024 MiB; scoped loads use WK's actual loader and
unchanged limits. Canonical IR, BTF and images are reused in place.
`initial-harness/` retains the first execution attempt: the dynamic native
binary lacked its loader and the BPF runner searched for a debug name rather
than the ELF program name. Those attempts established no execution. The
corrected static executables and `task_scope` lookup complete both runs.

## What remains

Eleven of the 23 argument-origin roots already receive checked trusted
contracts; their original WK test callers still pass byte buffers. The
other twelve include conditional consumption, enclosing-member addresses,
and required source layouts. Strengthening a precondition alone supplies no
valid caller. Actual caller producers must satisfy the contract, including
the existing prohibition on erasing modeled reference/RCU/ownership lifetime.

`flush_thread`, `unshare_fd` and `irq_exit_rcu` reload pointers from task or
CPU fields. Their source NULL checks do not establish lifetime. The fourth
storage case, `mlock_drain_local`, takes a typed CPU-area member address but
does not get a trusted native argument from that helper. The two callbacks,
`____fput` and `delayed_put_pid`, need their enclosing-object contracts and
live callback context. This screen grants no field, phase or lifetime fact.

Both allocator closures remain blocked: `pcpu_next_md_free_region` rejects
nullable metadata arithmetic (last matching standalone receipt 63/60
processed); its real call in `pcpu_chunk_refresh_hint` rejects nullable
metadata arithmetic at 877432 processed. This step does not rerun or repair
them. **Safety annotations added 0; production total 1.**
