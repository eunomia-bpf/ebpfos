# Barrier scratch contention — retained report

Commands retain their original repository working-directory context.

## Original README

# Contention from barrier scratch placement

Question: what does a value-preserving locked operation cost when its scratch
word is shared, adjacent to other workers' words, or isolated per worker?

Setup: separate native and stock-JIT Linux KVM guests, four vCPUs each.
Threads pinned to CPUs 0–3 invoke 100,000 operations per active worker, with
one/four workers and seven rounds rotating placement order. Native executes
`lock orq $0`; compiled atomic add-zero becomes OR-zero. One 384-byte fixture
contains a common word, adjacent words and words spaced 64 bytes apart.
Actual native/data-map bases were 64-byte aligned; the host reports 64-byte
coherency lines (recorded after measurement). The native carrier supplies
start synchronization, RCU and preemption protection outside the timed loop.

Result: 21 million operations, zero return errors or changes to nine
initialized values, CPUs preserved, all four-worker intervals overlapping.
Stock admission: 19 instructions/98 JIT bytes; native and exported stock JIT
disassembly retain locked OR.

| Placement | Native, one worker | Native, four | Compiled, one | Compiled, four |
|---|---:|---:|---:|---:|
| One shared word | 5.634 | 50.612 | 13.596 | 53.441 |
| Adjacent words | 5.801 | 49.414 | 13.588 | 60.647 |
| 64-byte spacing | 5.910 | 6.170 | 13.601 | 13.863 |

Numbers are median ns per worker operation: batch span from earliest start
to latest finish divided by 100,000. Shared/isolated four-worker ratios were
8.20 native and 3.85 compiled. Times include invocation, address selection,
result accounting, interrupts and VM scheduling; host placement was
uncontrolled and carrier costs differ. All ranges are retained in the raw
summary; these costs do not isolate instruction latency.

What it teaches: value-preserving atomics still contend, including distinct
words in one cache line. Slot placement changes SMP cost while value tests
stay identical. These indexed, pinned-worker slots do not establish Linux
per-CPU storage or ordering fidelity. Migration, nested entries and authority
to add scratch writes remain separate obligations.

Raw: `results/px3-barrier-scratch-20261010-02/`: compressed build/disassembly,
JIT bytes, consoles, verifier/kernel archives, all samples and summary. `-01/`
stopped after admission, before timing: a guessed internal map name failed.
Lookup by ELF section `.data` repaired setup; failed evidence remains.

Image read in place: `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`,
Linux `7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3/GNU ld 2.42, build #63,
2026-10-03. Module uses its existing configuration and current headers.
Component/controller: Clang 18.1.3, BPF target `-mcpu=v3`, existing libbpf
archive. Raw output compressed; no canonical IR, BTF or image copied.

Reproduce: `python3 experiments/proto/archive/performance/barrier-scratch-contention/run.py --out
results/px3-barrier-scratch-<unique-run>`; optional `--kernel` requires matching
module build headers, BPF/network support and four CPUs.
