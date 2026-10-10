# Hard interrupts can arrive during softirq processing

A real KVM hard hrtimer ran the compiled arithmetic component 1,024 times
without mismatches. Every call had hardirq state, IRQs disabled and preemption
disabled; four also had the softirq state bit. The initial report rejected
these four callbacks by assuming mutually exclusive contexts. That assumption
was wrong: hardirq nests over interrupted softirq execution. The corrected
prototype checks its actual hardirq and IRQ-state requirements.

A non-sleepable socket-filter entry is accepted, and a sleepable flag for that
type is rejected, but neither establishes a verifier token for inherited IRQ
disable state. End-state context typing remains in `docs/design.md` P7/P8.
Evidence: `experiments/proto/interrupt-component/README.md`, compressed raw
output and corrected report in `results/px3-interrupt-20261010-02/`.
