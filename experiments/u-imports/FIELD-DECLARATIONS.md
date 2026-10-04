# M3 field declaration inputs (2026-10-04)

`field_declaration.py` joins the generated M3 manifest with the matching
image's raw BTF. It emits 2,490 syscall-program scalar field candidates
with the component, exact BTF type ID and layout version, field name, byte
offset, byte size and writer source. It omits shared/unresolved components,
pointer or aggregate fields, bitfields, duplicate names, mismatched offsets,
and fields without one writer source. The exact-image table and generation
output are in `results/u-owned-fields-20261004/`. Its exclusion test passed.

The selected 1,031-function cut still has **891 compiled / 224 admitted**
synthetic entries on the matching image. Its latest first-failure table has
26 read-only cases: 16 say `only read is supported` at a BTF pointer and ten
stop at another read-only memory form. Of the 16 BTF writes, only
`hrtimer_reprogram` clearly matches a scalar field of an M3 single-source
candidate: `hrtimer_cpu_base.expires_next`, BTF ID 36527, offset 24, size 8.
Several other first writes target `task_struct`, which M3 marks
shared/unresolved. Therefore no admission change is claimed from the
declaration input alone.

The stock `btf_struct_access` callback receives a verifier log, BTF pointer
state, offset and size; it does not receive a program or component. The
current component descriptor is sealed **after** BPF program load, too late
for verification. A union of all candidate fields would grant every syscall
component the other components' fields. The generated rows are therefore
not installed as write authority. Exact per-component binding at load time
must be resolved before enabling this declaration; M3's ownership is itself
candidate evidence, not a proof of exclusivity or lifetime. The standard
verifier's type, offset and size checks remain unchanged.

The full before-run KVM evidence is
`results/u-global-data-probe-20261004/full891/`; this step generated
metadata and ran its exclusion test, with **+0 compiled / +0 admitted** and
no composed rerun. The latest independent composed result is 26 functions.
