# Machine instruction results need different verifier contracts

The instruction prototype executed IRQ save/restore, RDMSR and a GS self-pointer
load in ring-0 KVM. A separate stock-verifier KVM control admitted matched IRQ
save/restore, rejected missing/forged tokens, and rejected dereferencing MSR and
Linux `this_cpu_off` scalars. Existing scalar-pointer facts in `docs/lessons.md`
apply; the new cost experiment does not bypass them.

Measured emitted-call medians were 18.72, 127.63 and 5.38 virtual TSC ticks;
these include ABI glue, and host scheduling causes large outliers. They are
not core cycles or costs of the product JIT. A real section base still needs
pointer bounds and a CPU lifetime contract. IRQ save/restore needs the stock
stack token. Source macros can contain several machine instructions.

A minimal Linux image can halt on `poweroff -f` without exiting QEMU. The
runner now stops at the completed serial artifact marker; a halted VM must
not be misreported as an experiment timeout.

Evidence: `experiments/proto/koperation-instructions/README.md`, compressed
raw output at `results/px3-koperations-20261010-01/`. Architecture and context
rules remain in `docs/design.md`; no product rule or verifier change was made.
