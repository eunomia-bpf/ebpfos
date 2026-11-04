# Safe MSR reads preserve an explicit error status

Question added after the requested sequence: does safe MSR failure need a
status beside the scalar value, and what does recovery cost in KVM?

Setup: native test-only module runs on each of four guest CPUs. It compares
one RDMSR plus Linux `EX_TYPE_RDMSR_SAFE` recovery against the configured
kernel header's `rdmsrq_safe` helper. It reads GS_BASE and invalid index
`0xffffffff`. Four-vCPU KVM; 1,000 additional instruction calls per index and
CPU. No MSR is written. This tests the native instruction/exception substrate,
not a new verifier contract or BPF KOperation admission.

Result: **eight comparisons, zero mismatches**. GS_BASE succeeded with status
zero and matched the helper's value on every CPU. Invalid index returned value
zero and status **-5 (`-EIO`)** on every CPU. Valid reads cost 55.66–64.99 ns
per call; invalid reads including fault recovery cost 33.17–77.66 microseconds
per call. These single-batch VM timings include hypervisor and scheduling
costs and must not be extrapolated to bare-metal RDMSR.

What it teaches: a scalar value alone loses the source's safe-read result.
Value zero is not an adequate failure signal; the exact error and exception
entry type belong to the operation's contract. Invalid MSRs can be much more
expensive in a VM than valid reads. MSR recovery also differs from type-3 MOV
recovery: the safe MSR handler clears the result and supplies `-EIO`.
The initial build used the remembered name `rdmsrl_safe`; this checkout's
header exposes `rdmsrq_safe`. Use the configured header's real API.

Raw: `results/px3-msr-fault-status-20261010-02/` (`linux-console.log.gz`,
`build.log.gz`, `summary.json`); build-only missing-function error retained in
`-01/`. Image read in place:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3, build #63, 2026-10-03.
No canonical inputs or images copied.

Reproduce: `python3 archive/experiments/proto/archive/native-abi/msr-fault-status/run.py --out
results/px3-msr-fault-status-<unique-run>`; optional `--kernel` requires
matching module build files and four CPUs.
