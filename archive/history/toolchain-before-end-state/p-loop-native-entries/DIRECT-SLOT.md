# Direct L1 loop re-entry (2026-10-05)

Kernel `e31e4a38a` separates the scalar checkpoint service from the diagnostic
function route. `step_scope.c` is built with L1 independently of
`CONFIG_FUNCTION_TRACER`; the existing kfunc names and compiler ABI remain
unchanged. A per-CPU scope owns at most 64 bytes, binds reads/saves to the
calling program's verifier-supplied `bpf_prog_aux`, and restores the previous
scope after nested calls.

The public direct-slot call now creates this scope and re-enters the same
bound program while its continuation is pending. Preemption is disabled for
the logical call. Its original context, binding invocation, stock run context
and epoch lease remain in place across every step. Only the final program
return reaches the caller. Stock enter/exit callbacks run once, including
statistics accounting. The diagnostic function route uses the same service.
No verifier rules or limits changed.

The compiler remains the C++ `p-loop-steps` pass; Python only runs builds and
the test guest. LLVM emits the fixture objects directly, with no assembly or
ELF rewriting. The fixed C test entry deliberately invokes a nested child on
each entry, before reading the parent's checkpoint, to test scope restoration;
it is not a generated BusyBox entry or native call-site replacement.

## Real four-vCPU KVM result

| Program | Stock verifier result | Logical calls | JIT entries |
| --- | --- | ---: | ---: |
| Original, inlined loop control | Rejected: processed 1,000,001 instructions | 0 | 0 |
| Lifted parent | Admitted: processed 744 instructions | 280 | 600 |
| Lifted child | Admitted: processed 723 instructions | 600 | 1,200 |

Each CPU runs 70 parent calls, covering iteration counts 1, 63, 64, 65, 128,
129 and 257 with varying 64-bit seeds. Both programs use private per-CPU map
state and 16-byte checkpoints. Exact final returns and memory match the
iteration-sum oracle; root preludes and completion postludes run once per
logical call. Nested checkpoints stay separate, completed calls release their
leases, and the parent's stock run count is 280 rather than 600.

The diagnostic function-route regression also remains admitted and executes
132 entries / 44 logical calls, final counter 128. These are finite execution
checks, not a proof of termination for arbitrary source loops.

The first service extraction failed admission: omitting `linux/filter.h`
left two distinct recursive `bpf_prog_aux` type graphs in image BTF, so the
stock implicit-aux argument was treated as a NULL trusted pointer. Including
the complete `bpf_prog` graph fixes this; the failure is retained in
`initial-aux-reject.log`. The initial out-of-line control failed earlier on
nullable memory; the final control is inlined like the stepped root. A verbose
control run was interrupted while printing repeated verifier states; the
final harness prints the unmodified rejection and final 8 KiB of its trace.

Raw: `results/p-loop-direct-slot-20261005/{paired/,legacy-regression/}`,
with build logs and retained initial failures in the parent directory.
Linux **7.1.8**, Clang/LLVM **18.1.3**, stock verifier budget **1,000,000**.
The reused image is `.build/p-loop-kernel/arch/x86/boot/bzImage`, SHA-256
`20bbd77d6db9d085d9060944b074376f7f731d5d05cb52be7ba647db2d3336cc`.
It contains kernel `23612aaa5` plus this step's code; raw source diff and
image/compiler identities accompany the run. No image or large IR copy is
stored in `results/`.

```sh
python3 archive/experiments/p-planner/loop-steps/run-direct-slot.py \
  .build/p-loop-kernel results/p-loop-direct-slot-20261005
```

## Main metric and remaining work

The current public L1 API still enters a stock JIT through its
`u32(context, insns)` ABI. This check establishes checkpoint/re-entry behavior
through that API; it does not demonstrate arbitrary native C argument/return
ABIs or production BusyBox substitutions. The separate C++ typed-entry native
differential remains documented in [TYPED.md](TYPED.md).

Latest full compiler table: `results/r-unified-native-abi-20261005/summary.json`
has **1 built / 1,031**, with 524 link, 464 codegen and 42 entry failures.
Accepted, loaded and running are null; there is no completed unified cohort
KVM round. **Compiled/admitted/composed movement is unmeasured; zero new
production substitutions are claimed.** This kernel step supplies the missing
scope for the existing C++ loop lowering rather than changing that compiler
checkpoint. Nested loops, pointer checkpoints, pre-loop snapshots, iterator
lowering for derived bounds and yields with open resource scopes remain
unsupported. Next: integrate the C++ loop pass with the actual native-ABI L1
entry path and rank work from the unified round's first failure clusters.
