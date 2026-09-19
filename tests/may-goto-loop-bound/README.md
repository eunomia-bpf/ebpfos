# may_goto loop bound (upstream verifier diagnostic)

Two real-KVM probes answering whether upstream `may_goto`
(`BPF_JMP | BPF_JCOND`, `src_reg = BPF_MAY_GOTO`) can bound a loop whose trip
count the verifier cannot prove. This is the shape of the successor image's
`wake_up_var` walk, which the pinned verifier currently rejects with
`infinite loop detected`.

This is a mechanism diagnostic, not production compiler output and not evidence
of BusyBox continuity.

## Run

```sh
tests/may-goto-loop-bound/run.sh <kernel-out> <new-result-dir>
tests/may-goto-loop-bound/run.sh <kernel-out> <new-result-dir> \
    tests/may-goto-loop-bound/probe_may_goto.c
```

The kernel needs `CONFIG_BPF_SYSCALL`, `CONFIG_BPF_JIT` and `CONFIG_NET`
(upstream requires `NET` for `BPF_PROG_TEST_RUN`). The eBPFOS KOperations are not
needed, so `kernel-x86_64-arena-storage` works.

## What each probe establishes

`probe_may_goto_loop.c` — a three-instruction loop (`r0 = 0; L: r0 += 1;
may_goto; goto L; exit`) whose only exit is the may_goto budget:

* the loop terminates (`probe_exit=0`), and
* `iterations` is far below `BPF_MAX_LOOPS` (8 MiB) and tracks wall time, which is
  the x86 *timed* variant refreshing its counter each 1/4-second slice
  (`fixups.c:1931-1973`, `core.c:3403-3416`). A measured run gave
  `iterations=141883276`, i.e. ~5.7e8 iterations/s.

`probe_may_goto.c` — an arena-resident pointer-chasing walk
(`r2 = *(u64 *)(r6 +0)`; `r6 = addr_space_cast(r2, 0, 1)`; backedge):

* case A (ordinary backedge) must be REJECTED with `infinite loop detected`;
* case B (forward may_goto break-out guard, then the ordinary backedge) must
  VERIFY and produce JIT bytes (`upstream_jited_bytes=174` measured).

Case B's walk result is printed but not asserted, and the reason is not the
`may_goto` convention. That convention is settled and is `idx + 1 + off` for both
the verifier and the runtime (`cfg.c:563` pushes `t + insn->off + 1`; measured on
a four-instruction loop: `off=0` -> `unreachable insn 4`, `off=1` verifies and
terminates, `off=2` rejected). What this probe does not isolate is its own arena
address construction: it loads the user base with a raw `LDDW` rather than the
canonical store-a-32-bit-offset recipe used by `tests/arena-pointer-storage`, so
the walk's node count is not a mechanism measurement. The asserted claim is the
verification half; loop termination is established by `probe_may_goto_loop.c`.

## Encoding contract

Two forms that look plausible and do not work:

* a *backward* `may_goto` used as the backedge itself — the loop still dies with
  `infinite loop detected`;
* a break target that lands in the middle of an `LDDW` — refused with
  `jump into the middle of ldimm64 insn`.

The working form is the canonical forward break-out guard from
`kernel/tools/testing/selftests/bpf/bpf_experimental.h` (`can_loop`).
