# px3-rep-movs-fault-side-20261010-01

Raw: `results/px3-rep-movs-fault-side-20261010-01`. Storage, date and availability: [inventory](INDEX.md).

This real KVM diagnostic runs a native module built from frozen kernel headers at `b809cfaaf37b`. The saved guest is Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, GCC 13.3.0 and GNU ld 2.42. Literal REP MOVSQ copies between mapped pages with unmapped neighbors, forward and backward, in a CPU-1 worker and pinned hard-timer context. Inputs cover complete copies, partial source/destination/both faults, zero count with invalid pointers and immediate single-word faults.

The [case CSV](px3-rep-movs-fault-side-20261010-01.cases.csv) shows saved RSI/RDI/RCX progress, exception-frame pointers/count, selected fault side, destination words, context and elapsed time. The exported guest log is readable to completion and its workload result reports no failures. Partial copies advance both pointers only for completed words and retain remaining work in RCX; the fault frame agrees with that continuation. Source faults carry a read error and destination faults a write error. When both addresses are invalid, these observations select the source; this is an observed priority for these inputs, not a universal architectural ordering proof. Zero-count cases touch neither invalid address. The workload reports restored ambient direction flag, unchanged source words and no context or timeout errors.

The original extracts retain commands, compiler/image identity, aggregate verdicts and timings. These are native Linux observations for instruction semantics, with no compiler rewrite, BPF admission, WK improvement or eBPF-kernel boot claim. Elapsed times include guest and observer costs; current lowering correctness or other interleavings require separate evidence.

CSV extracts: [px3-rep-movs-fault-side-20261010-01.001.csv](px3-rep-movs-fault-side-20261010-01.001.csv), [px3-rep-movs-fault-side-20261010-01.002.csv](px3-rep-movs-fault-side-20261010-01.002.csv), [px3-rep-movs-fault-side-20261010-01.003.csv](px3-rep-movs-fault-side-20261010-01.003.csv), [px3-rep-movs-fault-side-20261010-01.004.csv](px3-rep-movs-fault-side-20261010-01.004.csv), [px3-rep-movs-fault-side-20261010-01.cases.csv](px3-rep-movs-fault-side-20261010-01.cases.csv).

Reader inspection version: 9.
Table format revision: 2.
