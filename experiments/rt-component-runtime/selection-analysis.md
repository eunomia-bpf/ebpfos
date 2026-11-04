# First runtime component: windowed min/max

Selected from WK's completed `results/wk-20261011T235356Z/per-function.jsonl.gz`:
rows 20834–20836 all compile, independently admit, and close. Their own-body
instruction counts are 34, 86 and 34. Both public functions are exported by
`kernel/lib/win_minmax.c`. TCP input, TCP BBR and RxRPC RTT processing retain
the tracker between measurements. Only this library is configured in the
canonical NET-disabled image, so actual TCP/RxRPC callers are not executed.

The group owns update behavior for `minmax.s[0..2].{t,v}`, not exclusive
allocation ownership: callers embed the record and may use inline
`minmax_get`/`minmax_reset`. Those readers/writers and containing layouts
must join any future layout update. This grouping grants no extra write
authority. Six scalar fields, fixed storage, source-bounded updates, and
no sleeping or registrations make it independent of the current FIFO,
list/tree, allocation and lock failures. It supplies no callback/timer
ledger coverage by itself; a later registration test needs real producers.

Raw evidence is `results/rt-minmax-20261012-01/` and
`results/rt-minmax-20261012-02/`, untracked and compressed. Each has the
actual commands, selected source IR/calls, emitted object/IR, compiler pass
logs, four-vCPU KVM commands/serial, and separate native/compiled outputs.
The final raw includes `selected-wk-rows.json.gz`. [The extract](selection.csv)
contains the selected rows, attempt outcomes and differential counts.

LLVM 18.1.3 runs WK's recorded lowering sequence and retained plugin binaries.
L1 image SHA256 is
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`;
the image is reused in place for both separate guests. The native guest runs
the original selected Linux IR as native code. The compiled guest runs its
emitted BPF object through the stock syscall test interface. Neither invokes
a native kernel implementation as a component fallback. The L1 verifier
includes the approved generic checks; budgets are unchanged.

The final object admits: 235 BPF instructions, 1,055 total JIT bytes, six JIT
functions, 388 verifier-processed instructions (limit 1,000,000). Its exports
remain global, the shared private helper stays a subprogram, and the compiler's
two source-read helpers account for the remaining functions beside the entry.
This is a test entry over private long-lived storage, not a new source-global
admission or a live Linux subsystem.

Each guest executes 1,024 histories of 32 updates. Eight windows include zero,
one, quarter/half-window boundaries, and unsigned extremes. Time and values
cross 32-bit wraparound, and both monotone directions exercise reset and
window advance. State survives between individual test entries. All 32,768
return values, call counts, and complete six-field post-states match across
guests. Input/state observations are retained per call rather than reduced
to a checksum. This is finite differential evidence, not a functional proof
or a migration/switching measurement.

The first attempt also admits the identical component and completes 32,768
native updates, but the compiled controller exits 8 before any update. It
sets `repeat=1`, which `bpf_prog_test_run_syscall` explicitly refuses. That
attempt does not capture the API errno, so `-EINVAL` is a source-based
diagnosis rather than a retained numerical observation. Removing that field
fixes the controller; the second attempt completes both guests. The component
objects in the two attempts are identical. The existing
[test-run lesson](../../archive/lessons/test-run-not-execution.md) records this
recurrence.

Loading after bootstrap, call publication and zero-cost quiescence are not
established. WK rows retained beside this run show `bpf_check`,
`bpf_int_jit_compile` and `__schedule` uncompiled; `bpf_prog_load`,
`synchronize_rcu` and `bpf_arch_text_poke` have open dependencies. The current
L1 executor uses native acquisition counters and binding selection; using
it as the runtime would violate the requested compiled runtime and ordinary
direct-call path. Initial test bootstrap is a diagnostic prerequisite; it
does not close those runtime dependencies.
