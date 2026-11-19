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
make test JOBS=3 PYTEST_ARGS="--guest --kernel-image=<existing-bzImage> tests/may-goto-loop-bound"
```

Run the guest command only inside a queued job with a fitting memory budget;
the example uses three workers as in docs/testing.md. It builds no image.
Both probes are discovered by pytest. The kernel needs `CONFIG_BPF_SYSCALL`,
`CONFIG_BPF_JIT` and the upstream arena support used by the second probe.
The eBPFOS KOperations are not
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

- case A (ordinary backedge) must be REJECTED with `infinite loop detected`;
- case B (forward may_goto break-out guard, then the ordinary backedge) must
  VERIFY (`upstream_jited_bytes=174` measured) and MUST execute the complete
  chain: the probe now asserts `retval == visited == NODES + 1` (6 for the
  5-node chain plus its terminating iteration).

Case B's count is a real mechanism measurement, and asserting it is what
caught a defect in this probe: the backedge offset was written
`I(..., L - (n + 1), ...)` inside the `code[n++]` push, which reads `n`
unsequenced against the increment. This toolchain increments first, so the
backedge targeted `L - 1` -- the `r7 = 0` counter initialisation -- and reset
the visit counter every iteration, reporting `visited=1` for a complete walk.
`off` is now computed from a saved index (`L - (backedge + 1)`), which targets
`L` exactly. Raw before/after: `results/maygoto-walk-baseline-20260919`
(`visited=1`) versus `results/maygoto-probe-backedge-fix-v2-kvm-20260919`
(`retval=6 visited=6`).

The may_goto convention itself was never in question: it is `idx + 1 + off` for
both the verifier and the runtime (`cfg.c:563` pushes `t + insn->off + 1`;
measured on a four-instruction loop: `off=0` -> `unreachable insn 4`, `off=1`
verifies and terminates, `off=2` rejected).

## Encoding contract

Two forms that look plausible and do not work:

* a *backward* `may_goto` used as the backedge itself — the loop still dies with
  `infinite loop detected`;
* a break target that lands in the middle of an `LDDW` — refused with
  `jump into the middle of ldimm64 insn`.

The working form is the canonical forward break-out guard from
`kernel/tools/testing/selftests/bpf/bpf_experimental.h` (`can_loop`).
