# Tracing import and field authority

Typed-export components use non-sleepable `TRACING/FENTRY` programs. The C++
cut authority tool now accepts that program type, labels BTF-eligible imports
`program_type_not_registered`, and sends source-backed calls to the split
fallback table. It does not register them as `KF_SLEEPABLE` tracing kfuncs.
On the recorded 1,507-import inventory, **80** names are in this category;
the generated tracing include has **zero** kfunc entries. Its status for all
1,507 names matches the recorded raw-tracepoint authority report. A focused
`get_random_u64` fixture checks that the denied native call becomes one
source fallback.

Kernel `0eb425071` accepts per-program scalar field declarations for
component `TRACING/FENTRY` loads and invokes the existing BTF field access
callback. The callback still requires an exact declared type ID, offset and
size, and calls the upstream BTF walker for member bounds and scalar type.
The regular non-component write path remains rejected. C++ emits tracing
field declarations only for explicit `owned` M3 rows. The current M3 table
produced **48 review candidates and zero loadable grants** on the recorded
cut function table.

A four-vCPU KVM guest loaded a test-only tracing program that reads and writes
`task_struct.flags`. The C++ generator emitted the one-row numeric field
declaration against the guest image's own BTF. Without the declaration the
stock verifier rejected the write (`fd=-13`); with it the program loaded
(`fd=3`). The RAW_TRACEPOINT control and grant pair also remained rejected
and admitted respectively. Neither program was attached or executed. The
test row was deliberately marked `owned` to exercise the handoff; it is not
evidence that M3 has established ownership of `task_struct.flags`.

Raw evidence: `results/u-tracing-authority-20261005/` (C++ reports, generated
declaration, kernel build, both guest logs and image hash). The guest image
was built from the shared kernel checkout while other workstreams had uncommitted
changes; the targeted kernel files were compiled and committed separately.
The latest typed-export cohort has **784/1,031 host-opened compiler objects**
and no stock guest admission measurement yet. The older raw-slot checkpoint
is **13 compiled / 6 stock admitted**. This step establishes a generic field
handoff; it does not claim a cohort admission or composed-execution gain.
