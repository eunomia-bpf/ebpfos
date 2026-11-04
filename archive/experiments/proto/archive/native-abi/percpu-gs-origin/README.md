# GS origin and typed per-CPU selection

Question: can a single GS operation supply the object address and type needed
for per-CPU field access under U's landed store rule?

Setup: a native kernel module samples a private Linux per-CPU slot on four KVM
vCPUs, with preemption disabled during each sample. It compares GS base,
`this_cpu_off`, RDGSBASE, ordinary and GS-prefixed LEA, `this_cpu_ptr`, and a
GS-relative load. Eight small load-only BPF controls on the landed-rule image
then distinguish template pointers, selected `rcu_data` pointers, scalar
deltas, field authority and record bounds. No kernel or product change.

Result: 64 native cases pass. GS base and RDGSBASE return the relocation delta;
template plus delta selects the slot. GS-prefixed LEA returns the template
address. Two BPF controls admit, six reject: selecting the typed object permits
a read and an authorized scalar field store; neither scalar arithmetic nor a
field grant supplies missing origin or expands the record's bounds.

What it teaches: a GS prefix on LEA cannot implement per-CPU address selection.
The type contract must describe the selected object and retain its source CPU
and lifetime conditions. This prototype implements no typed-base KOperation
and establishes no new kernel-function admissions; U owns that contract.

[Analysis](analysis.md), [native cases](native.csv), [load verdicts](admission.csv),
[guest identities](guests.csv), [summary](summary.csv).
Raw: `results/proto-percpu-gs-origin-20261011/`, compressed and retained.

Reproduce using the pre-existing images, static libbpf and frozen native
header archive named in `run.py`:

```sh
python3 archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py --out results/proto-percpu-gs-origin-new
python3 archive/experiments/proto/archive/native-abi/percpu-gs-origin/extract.py --raw results/proto-percpu-gs-origin-new
```

The extractor writes this directory's CSV files. Host module building and
disassembly are diagnostics; the observations and verdicts come from KVM.
