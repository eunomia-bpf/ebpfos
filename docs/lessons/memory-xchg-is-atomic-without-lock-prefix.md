# Memory XCHG is atomic without an explicit LOCK prefix

The [four-worker exchange prototype](../../experiments/proto/xchg-memory-implicit-lock/README.md)
runs 768 native trials / 3,072 operations in a real four-vCPU KVM Linux
AMD guest. Unprefixed XCHG and LOCK XCHG each fit a complete serial exchange
order in all 256 trials. A split MOV/MFENCE/read-rendezvous/MFENCE/MOV control
fits none of its 256 trials: every worker returns the initial zero, although
memory ends with a valid worker token. Independent analysis enumerates all
24 possible serial orders, instead of relying on the native chain verdict.

The deliberate rendezvous finishes all four split loads before allowing
writes. It measures a constructed conflicting schedule, not spontaneous
race frequency. Its ordering, including explicit fences and an atomic
rendezvous, does not make those operand reads and writes indivisible.
Checking only final memory would miss every invalid split history.

A compiler must retain a memory XCHG's atomic exchange semantics even when
its source has no LOCK prefix. The
[primary instruction reference](https://cdrdv2-public.intel.com/789589/334569-sdm-vol-2d.pdf#page=30)
documents implicit locking for the memory form. Register exchange has a
different effect. These finite observations cover aligned ordinary RAM at
32/64 bits only; they are not a general concurrency proof or BPF admission,
and do not establish fault, MMIO or interrupt behavior.

The README analyzes `results/px3-xchg-memory-implicit-lock-20261010-01/`
(the initial host compilation failure) and
`results/px3-xchg-memory-implicit-lock-20261010-02/` (the successful KVM run).
Its [777-row CSV](../../experiments/proto/xchg-memory-implicit-lock/measurements.csv)
retains both attempts. All expected outcomes, full returns, narrow memory
upper bits, guards and contexts pass in the final run. Original diagnostics
and all compressed raw remain retained; timing outlier causes are untraced.
