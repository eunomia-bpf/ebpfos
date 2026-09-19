# Pointer and lifetime obligations of the `wake_up_var` loop

Real-KVM probes that answer one question for the generic loop-invariant work:
**does the frontier loop have an unmet pointer/lifetime obligation?** — and
then check that invariant-mode containment does not license the covered unsafe
second iterations. This is a partial-correctness check, not a termination
proof.

This is a verifier-mechanism diagnostic. It is not compiler output and not
evidence of BusyBox continuity.

## Run

```sh
tests/may-goto-loop-bound/run.sh <kernel-out> <new-result-dir> \
    tests/pointer-lifetime-invariant/probe_pointer_lifetime.c
```

The runner is shared with the sibling `may-goto-loop-bound` probes (same
initramfs recipe, same assertion on `probe_exit=0`). The kernel needs
`CONFIG_BPF_SYSCALL` and `CONFIG_BPF_JIT`; `CONFIG_NET` is needed only for the
execution half. The eBPFOS KOperations are not needed, so
`.build/kernel-x86_64-arena-storage` works.

Every case declares its expected verdict and the binary exits non-zero if any
case disagrees, so this doubles as a regression test for a patched verifier:
after a loop-invariant change the invariant-mode positives must execute their
real backedges, while the negatives remain rejected for their asserted
memory-safety reasons. A rejection for the wrong reason is a test failure.

## Cases

| case | expected | what it establishes |
| --- | --- | --- |
| `WILD` | VERIFIED + executes | an arbitrary, never-mapped arena offset is dereferenced with no verifier bound; the faulting load and store are contained by the JIT's exception fixup, the load yields 0 and the program continues |
| `WALK_ORDINARY` | REJECTED | the ordinary syscall-program contract still rejects the `wake_up_var`-shaped real backedge |
| `WALK_INVARIANT` | VERIFIED + executes | `BPF_F_EBPFOS_INVARIANTS` accepts the unchanged arena walk and it reaches its natural end (6 iterations over a 5-node chain) |
| `WALK_CALL_ORD` | REJECTED | ordinary mode still rejects the frontier shape with an in-body call and conditional exit |
| `WALK_CALL_INV` | VERIFIED + executes | exact invariant mode accepts and executes that same call/exit/backedge shape for all 6 iterations |
| `STACK_GROW_INV` | REJECTED | invariant mode explores a non-arena stack pointer growing across the real backedge and rejects the later `fp-520` write |
| `MAPVAL_GROW_INV` | REJECTED | invariant mode explores map-value growth and rejects offset 64 beyond the 64-byte value |
| `MAPVAL_UNTRUST_INV` | REJECTED | invariant mode does not turn an arena-loaded scalar into a legal map-value offset |
| `PRECISION_SECOND` | REJECTED | SCC precision propagation keeps a later-used scalar exact and exposes the unsafe second-iteration `fp-520` write |
| `REF_LEAK` | REJECTED | a reference acquired inside a `may_goto`-bounded loop and not released: `Unreleased reference id=2` |
| `UAF_SECOND_ITER` | REJECTED | a pointer released at the end of iteration 1 and used at the head of iteration 2: `R6 invalid mem access 'scalar'` |

`WILD` is the one that decides the lane: `PTR_TO_ARENA` accesses get no bounds,
alignment or lifetime check from the verifier
(`kernel/kernel/bpf/verifier.c:7165`, `:5861`, `:15710`), and containment comes
from the 4 GiB + guard VA reservation (`kernel/kernel/bpf/arena.c:46`) plus the
per-access exception fixup (`arch/x86/net/bpf_jit_comp.c:2275`, `:1513`). So a
walk whose every dereference remains an arena access is memory-contained for
the accesses covered here. This probe does not prove termination, fairness,
node distinctness, or subobject lifetime.

## Invariant mode

When the kernel carries `BPF_F_EBPFOS_INVARIANTS` the probe loads the walk cases
twice — once plain sleepable, once in invariant mode — and loads every negative
in invariant mode. On a kernel without the flag it says so and runs the
negatives in ordinary mode instead, so the same binary gates both kernels.
`BPF_PROG_TEST_RUN` needs `CONFIG_NET`; where that is off, the execution half is
reported as skipped and the verification half still applies.

## What the projection removed, and whether it can come back

The frontier cycle's single call is the packer's projection of
`curr->func(curr, mode, wake_flags, key)`: packed instruction 64852 loads
`curr->func` into r5, 64858 is `call bpf_ktime_get_ns`, and the manifest records
it as `generated-indirect-component-call-relocation` with `target_register: 5`.
Two cases ask what the kernel says about the operations that were removed:

* `INDIRECT_CALL` — a `callx` (opcode `0x8d`) through a register loaded out of
  the arena, i.e. the canonical form of that dispatch. Rejected with
  `unknown opcode 8d` at **processed 0 insns**, in ordinary and invariant mode
  alike. So the real callback cannot be restored as verified BPF; it needs a
  native/KOperation contract with an actual consumer, or a lowering to a
  verified dispatch over admitted targets.
* `SPIN_LOCK` — `bpf_spin_lock` on an ordinary array map value. The helper is
  reachable from this program type, and it rejects with `map '' has to have BTF
  in order to use bpf_spin_lock`: the only lock upstream will take is a
  BTF-declared `struct bpf_spin_lock` field, which is not the arena-resident
  `wq_head->lock` the source takes. (A BTF-typed map with such a field would be
  accepted; that is a different lock, not this one.)

Neither is a loop-invariant question: no amount of state containment covers a
call the verifier never saw.

## Authority gates

The invariant flag is admitted only on a sleepable `BPF_PROG_TYPE_SYSCALL`
program whose `prog_flags` are exactly `BPF_F_EBPFOS_INVARIANTS |
BPF_F_SLEEPABLE` (`kernel/bpf/syscall.c:2944`), so the probe also loads the
accepted walk with the flag alone, and with one extra allowed flag
(`BPF_F_TEST_REG_INVARIANTS`). Both are rejected with EINVAL and an empty
verifier log, i.e. at the syscall gate rather than during verification, while the
identical program with exactly the two flags verifies.

The program-type half of that gate is **not** established here: the control
(the same program, same type, no flag) is rejected too, because this kernel does
not support `BPF_PROG_TYPE_TRACEPOINT`. The probe prints that the case is
inconclusive rather than counting it.

## Measured

`results/pointer-lifetime-unpatched-final-kvm-20260919` — unpatched
`kernel-x86_64-arena-storage` with every case, `POINTER_LIFETIME_PROBE_PASS`
(the invariant-mode cases report the flag as unsupported and run the negatives in
ordinary mode; `unknown opcode 8d` reproduces there too, so it is not specific to
the patched kernel). `results/pointer-lifetime-callback-kvm-20260919` — compiler
kernel with the callback/lock and authority cases.
`results/pointer-lifetime-kvm-20260919-v5` — earlier unpatched
`kernel-x86_64-arena-storage`, `POINTER_LIFETIME_PROBE_PASS`, including the
executed walks. `results/pointer-lifetime-patched-kvm-20260919-v4` — the
compiler kernel at `23aed229f`, `POINTER_LIFETIME_PROBE_PASS` with three
execution halves skipped for `CONFIG_NET`, and exact rejection-reason
assertions enabled:

```
WALK_ORDINARY / WALK_CALL_ORD   rejected, cur state == old state
WALK_INVARIANT / WALK_CALL_INV  VERIFIED  <- the frontier shape, real backedge
STACK_GROW_INV                  invalid write to stack R8 off=-520
MAPVAL_GROW_INV                 invalid access to map value, value_size=64 off=64
MAPVAL_UNTRUST_INV              math between map_value pointer and register
                                with unbounded min value
PRECISION_SECOND                invalid write to stack R2 off=-520
REF_LEAK / REF_LEAK_INV         Unreleased reference id=2
UAF_SECOND_ITER(_INV)           R6 invalid mem access 'scalar'
```

So invariant mode admits the loop and none of the negatives, and every negative
is rejected for its memory-safety reason rather than for nontermination. On the
unpatched kernel `PRECISION_SECOND` is rejected as an infinite loop instead,
which is the weaker reason — invariant mode rejects it on its merits.
`results/pointer-lifetime-kvm-20260919-v4` was the earlier ten-case run before
invariant mode existed. The earlier `-v1` and `-v2` directories are kept
because they record a real defect in the probe itself, not in the kernel: the
backedge was emitted as `c[n++] = I(..., L - (n + 1), ...)`, whose increment and
offset read are unsequenced, so the backedge landed one instruction before the
loop head. That silently moved each case's loop-carried initialisation *into*
the loop (`STACK_GROW` and `MAPVAL_GROW` then verified, correctly, because the
pointer was being reset every iteration). Fixed by computing the offset before
incrementing.
