# Pointer and lifetime obligations of the `wake_up_var` loop

Real-KVM probes that answer one question for the generic loop-invariant work:
**does the frontier loop have an unmet pointer/lifetime obligation, or is its
only missing fact termination?** — and then check that accepting such a loop
would not license anything unsafe.

This is a verifier-mechanism diagnostic. It is not compiler output and not
evidence of BusyBox continuity.

## Run

```sh
tests/may-goto-loop-bound/run.sh <kernel-out> <new-result-dir> \
    tests/pointer-lifetime-invariant/probe_pointer_lifetime.c
```

The runner is shared with the sibling `may-goto-loop-bound` probes (same
initramfs recipe, same assertion on `probe_exit=0`). The kernel needs
`CONFIG_BPF_SYSCALL`, `CONFIG_BPF_JIT` and `CONFIG_NET`; the eBPFOS KOperations
are not needed, so `.build/kernel-x86_64-arena-storage` works.

Every case declares its expected verdict and the binary exits non-zero if any
case disagrees, so this doubles as a regression test for a patched verifier:
after a loop-invariant change the negatives must still be REJECTED, and still
for a memory-safety reason rather than `infinite loop detected`.

## Cases

| case | expected | what it establishes |
| --- | --- | --- |
| `WILD` | VERIFIED + executes | an arbitrary, never-mapped arena offset is dereferenced with no verifier bound; the faulting load and store are contained by the JIT's exception fixup, the load yields 0 and the program continues |
| `WALK` | REJECTED | the `wake_up_var` shape in ~20 insns: the loop-head state converges after one iteration (`cur state` equals `old state`) and is rejected as an infinite loop |
| `WALK_MG` | VERIFIED + executes | the same walk with a forward `may_goto` guard verifies and runs the **real** walk to its natural end (6 iterations over a 5-node chain), so bounding it does not truncate it |
| `WALK_CALL` | REJECTED | the frontier's exact shape, with a helper call in the body and a conditional exit on its result; still converges to an identical state |
| `WALK_CALL_MG` | VERIFIED + executes | same, bounded; 6 iterations |
| `STACK_GROW` | REJECTED | a bounded loop whose stack pointer advances each iteration is still rejected — safe on iteration 1, `invalid write to stack R8 off=-520` later |
| `MAPVAL_GROW` | REJECTED | same for a map value: `invalid access to map value, value_size=64 off=64` |
| `MAPVAL_UNTRUSTED` | REJECTED | a word loaded out of the arena cannot be used as a non-arena address: `math between map_value pointer and register with unbounded min value` |
| `REF_LEAK` | REJECTED | a reference acquired inside a `may_goto`-bounded loop and not released: `Unreleased reference id=2` |
| `UAF_SECOND_ITER` | REJECTED | a pointer released at the end of iteration 1 and used at the head of iteration 2: `R6 invalid mem access 'scalar'` |

`WILD` is the one that decides the lane: `PTR_TO_ARENA` accesses get no bounds,
alignment or lifetime check from the verifier
(`kernel/kernel/bpf/verifier.c:7165`, `:5861`, `:15710`), and containment comes
from the 4 GiB + guard VA reservation (`kernel/kernel/bpf/arena.c:46`) plus the
per-access exception fixup (`arch/x86/net/bpf_jit_comp.c:2275`, `:1513`). So a
walk whose every dereference is an arena access has **no** per-node liveness or
distinctness obligation to discharge — only termination.

## Measured

`results/pointer-lifetime-kvm-20260919-v4` (all ten cases as expected,
`POINTER_LIFETIME_PROBE_PASS`). The earlier `-v1` and `-v2` directories are kept
because they record a real defect in the probe itself, not in the kernel: the
backedge was emitted as `c[n++] = I(..., L - (n + 1), ...)`, whose increment and
offset read are unsequenced, so the backedge landed one instruction before the
loop head. That silently moved each case's loop-carried initialisation *into*
the loop (`STACK_GROW` and `MAPVAL_GROW` then verified, correctly, because the
pointer was being reset every iteration). Fixed by computing the offset before
incrementing.
