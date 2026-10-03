# BusyBox narrow wide-multiply lowering (2026-10-03)

Five BusyBox-executed closures in the matching-image set first stopped at
LLVM BPF's unsupported `__multi3` libcall from `native_sched_clock`. Its IR
multiplies a zero-extended 32-bit integer by a zero-extended 64-bit integer,
shifts the 128-bit product, and truncates to 64 bits. The P pass now lowers
that general shape to two exact 32×32 products, a carry, and 64-bit shifts.
It handles both operand orders and every defined shift from 0 to 127; a shift
of 128 or more is poison in the original IR and may be given any result.
The verifier sees ordinary BPF arithmetic. No kernel or verifier code changed.

The lowered fixture emitted BPF with LLVM 18.1.3. Its host build matched
the unsigned 128-bit reference in 50,000 edge and random cases, including
shift boundaries and wide operands. Raw fixture and check output:
`results/p-narrowmul-20261003/fixture/`.

The full paired run held the same source units, P table, other passes, linked
IR, KOperation BTF IDs, trace and four-vCPU KVM image fixed. Only the P plugin
changed. The 999-function trace and image match; the Linux 7.1.8 image
SHA-256 is `65dcb7cd92d23fc92fd259ba1cb888f390c5dded187fde2adc1e973afc388d80`.
All six guest batches ended with `F_GUEST_END` and QEMU exit 0. Raw coverage,
logs, objects, selection and table: `results/p-narrowmul-20261003/full/`.

| Full paired arm | BPF compiled | Stock verifier admitted |
| --- | ---: | ---: |
| Existing P pass | 246/999 | 80/999 |
| Narrow multiply | 247/999 | 80/999 |
| Change | +1 | +0 |

All five affected closures clear `__multi3`. `update_rq_clock` newly emits
BPF but the verifier rejects its pointer type. The other four reach separate
LLVM, indirect-call, or backend stops. No paired compile or admission loss
occurred. The prior independent same-image run had 248 compiled and 80
admitted; the paired control here compiled 246. The paired comparison is the
causal result, while 247/80 is this run's complete candidate count.

The pipe-write slice remains 4/16 compiled and 3/16 admitted. These are
standalone synthetic-entry load probes; no composed replacement was executed
in BPF. Arena compat isolation is not verification.
