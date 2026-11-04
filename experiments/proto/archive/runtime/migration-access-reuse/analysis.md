# Reusing a pending continuation restored an old comparison value

[Cancellation ownership](../migration-access-cancel/README.md) claimed running
before the held field update. This prototype holds before that claim, then
cancels and reuses the record. It measures normal continuation access and
release of the new parent's reservation. The earlier
[saved undo attempt](../migration-undo-attempt/README.md) involved migration
recovery and a saved inverse value; no undo, journal or rollback is used here.
The repeated comparison-value trap belongs in the existing migration lesson.

## Small setup and controls

A 24-byte shared ARRAY value holds two scalar words and a version. Original=0,
closed=1 and ready=2 occupy its low two bits; each access reservation adds 4.
Closing preserves the count. Copying requires exactly closed=1, swaps the
counter/marker locations and publishes ready=2. BTF itself does not change.
The 32-byte continuation holds offset, increment, ownership word and completion.
A 32-byte hold record and two private 112-byte reports retain observations.
[Maps](maps.csv) and [BTF layouts](layouts.csv) cover all 48 loaded copies.

The first parent on CPU 1 reserves 0→4, updates the original counter, records
its next increment and actually returns. CPU 2 reads the pending word and
both operands, selecting offset 0, then holds before compare-and-exchange.
CPU 1 closes 4→5, cancels pending work and releases 5→1, then copies and
publishes ready=2. The second parent reserves 2→6, increments the migrated
counter, stores offset 8 and a different continuation increment, then returns.
It reuses the same continuation record. CPU 2 resumes its saved claim.

Three policies, sixteen trials each, isolate the comparison value:

| Policy | Old saved comparison | New pending word | Old entry result | New continuation |
|---|---:|---:|---|---|
| Phase-only reuse | 1 | 1 | Claims new work, writes marker, releases 6→2 | Rejects done=4 with 125 |
| Saved-attempt reuse | 9 | 17 | CAS sees 17, rejects 125, retains reservation | Updates counter, releases 6→2 |
| Return before reuse | 1 | Cancelled=3 before reuse | CAS sees 3, rejects 125; controller joins it | New pending=1 completes |

The attempt control packs attempt 1 or 2 above three phase bits:
pending=1, running=2, cancelled=3 and done=4. It compares the whole saved word,
not a current word read after the hold. Cancellation uses the current pending
word before reuse; the final continuation uses its own current inputs. All
record writes at these controlled boundaries are atomic. Offset and increment
loads are not claimed to be a general consistent multi-field snapshot.

In the negative policy, the old saved offset is 0 and increment is the first
continuation's, although the reused record now contains offset 8 and the second
continuation's increment. Its successful claim marks the new record done and
releases the new reservation. The fresh continuation rejects before writing.
Thus balanced reservation counts and zero final active access do not imply that
the right operation used those reservations.

Trial zero starts at counter 100, marker 1,000. First parent +1 returns 101;
its cancelled continuation would add 3. Second parent +5 returns 106 and its
continuation should add 7. A following fresh increment adds 9, with read bias 14.
Both controls reject the old entry with 125, return 113 from the new continuation,
and finish at counter 122, marker 1,000, read 136. Phase-only reuse instead returns
1,003 from the old entry, rejects the new entry with 125, and finishes at counter
115, marker 1,003, read 129. Both parent returns remain correct. This is a protocol
failure using in-bounds field accesses, not a compiler/native discrepancy.

## Real execution and admission

The only attempt is `results/proto-migration-access-reuse-20261011-01/`.
Ubuntu Clang 18.1.3 compiles the same C body at O2 for native x86 and BPF
`-mcpu=v3`; native Linux executes it in a separate KVM guest. C++ links the
existing canonical static libbpf archive in place. The runner reuses the
committed [transport](../../../../../archive/experiments/proto/archive/native-abi/percpu-gs-origin/run.py), archives its exact source,
and reads `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place.
Image SHA256: `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Linux reports `7.1.8-00269-gb809cfaaf37b-dirty`, #63 PREEMPT_DYNAMIC,
GCC 13.3.0 / GNU ld 2.42. QEMU 8.2.2 uses KVM, host CPU, four CPUs and
1,024 MiB RAM. The image contains project services; this fixture uses ordinary
TC/map/atomic/bpf_loop verifier/JIT paths, not a pristine-image or product-boot
claim. Both kernel logs report TSC instability from inter-CPU skew; neither
contains WARNING, BUG or Oops. No timing claim is made.

Each guest completes 48 trials / 624 snapshots / 96 actor reports / 528 source
entries, 96 parent returns, 48 cancellations and migrations, 144 reservations
and releases, and 48 held old entries. Sixteen stale claims win; thirty-two
reject. Thirty-two fresh continuations complete; sixteen reject. Diagnostic
timeouts, recursion misses and unexpected errors are zero. The finite stock
`bpf_loop` hold changes no production loop completion rule. TC return zero and
syscall success are separate from recorded source returns. `parent_done` and
`caller_done` are set after actual returns; `executed=0` marks skipped actions.

[Cases](cases.csv), [stages](stages.csv), [reports](reports.csv) and
[summary](summary.csv) match both boots. The extractor independently reconstructs
every operation, ownership word, return and snapshot; it checks all map/BTF
members and queried translated/JIT bytes and function lengths.
[Attempts](attempts.csv) records both actual boots. First builds, both guests
and first extraction pass; the executed sources and extraction log are retained.
All 48 [admissions](admission.csv) contain 371 BPF instructions / 1,870 JIT bytes /
two functions. Verification processes 2,876 instructions with 178 total and
237 peak states at the unchanged 1,000,000 work limit. Complete level-two logs
are 1,288,118 bytes each, below the inherited 16 MiB buffer. Raw source, LLVM IR,
objects, disassemblies, actual JIT bytes, verifier/guest logs and identities
remain compressed; no canonical input is copied.

The saved-attempt control catches this actual stale claim; no general identity
list or new product gate is added. Joining before reuse is the second measured
control. Only two attempts and one record are measured, with stable operands
at each sampling boundary. Attempt wrap, arbitrary concurrent operand writes,
replay, owner death, object deletion, source lock/RCU discipline, real workqueue
APIs, generated continuations, whole-call drain and code retirement remain open.
The explicit reservation is a diagnostic, not a proposed charge for the
product's quiescent-state design. No verifier or compiler rule changes.
