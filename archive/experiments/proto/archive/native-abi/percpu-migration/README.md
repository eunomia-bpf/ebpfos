# A retained per-CPU pointer across migration

Question added after the requested sequence: does a retained per-CPU pointer
still refer to “this CPU” after a scheduling boundary?

Setup: native test-only module in four-vCPU Linux KVM. It owns one per-CPU
64-bit value. The caller is pinned to CPU A, obtains a pointer while
preemption is disabled, releases that region, then changes affinity to CPU B.
It compares the retained pointer with a fresh `this_cpu_ptr`, writes through
the retained pointer and checks which CPU's storage changed. No other task
accesses this test state. Original affinity is restored. This is a native
lifetime control; it does not claim BPF admission or change the per-CPU model.

Result: **64 transitions across four CPUs, zero mismatches**, 23.329 ms total
including eight serial reports and affinity/scheduling overhead. Every
retained pointer stayed readable and continued to name the original CPU's
storage. Writing through it changed that original CPU's value; the executing
CPU's value was untouched. CPU 0→1, for example, retained 100 while the fresh
pointer read 101; the retained write stored 1000 in CPU 0's slot.

What it teaches: object lifetime and “belongs to the executing CPU” are
different properties. Memory bounds can remain valid after migration while
the source's local-CPU meaning is wrong. A this-CPU producer must either keep
the relevant region non-migratable or preserve explicit CPU identity when
using a pointer later. This is evidence for the already-required context and
per-CPU contracts, not a proposed product representation or verifier rule.

Raw: `results/px3-percpu-migration-20261010-02/` (`linux-console.log.gz`,
`build.log.gz`, `summary.json`). Image read in place:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3, build #63, 2026-10-03.
Build-only `-01/` failed GCC's misleading-indentation warning; that formatting
was corrected before the KVM run. No canonical inputs or images copied.

Reproduce: `python3 archive/experiments/proto/archive/native-abi/percpu-migration/run.py --out
results/px3-percpu-migration-<unique-run>`; optional `--kernel` requires
matching module build files and four online CPUs.
