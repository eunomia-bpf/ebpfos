# Collapsing source atomic-OR retries

**Question:** Do the core `irq_work_claim` and `ring_buffer_record_off` retry
failures disappear when their source compare-exchange OR operation is
represented directly by a stock BPF atomic OR, with unchanged limits?

**Setup:** A C++ LLVM prototype recognizes the same three-block retry shape
in two saved WK-lowered bodies. It replaces two compare-exchange sites with
one volatile system-scope sequentially consistent atomic OR, retaining the
initial volatile read, entry compiler barriers and original return expression.
Eight global/static load controls run on canonical stock Linux in KVM.
The original bodies are also built for native x86; separate native/JIT calls
use identical private input bytes on the existing test-run-enabled L1 image.

**Result:** Both collapsed globals admit: `irq_work_claim` shrinks 26→8 BPF
slots and `ring_buffer_record_off` 21→4. Their original globals reach the
8,193-jump limit and infinite-loop rejection respectively. All 8,192 sequential
comparisons and 64 concurrent rounds match, including return values, final
words and neighboring bytes. Each concurrent IRQ round has one successful
claim across four pinned CPUs. Testing the post-update pending bit instead
would change 2,048 sequential returns.

**What it teaches:** Some source retries implement an atomic operation the
BPF instruction set already has. Recovering that operation can remove the
verifier loop without a work cap or re-entry record. Preserve width, ordering,
the winning old value and source effects. This selected shape is no general
CAS-loop rule or SMP-ordering proof. U owns any product adoption; no WK gain
is claimed. Global checks use WK's fixed writable memory-extent ABI, not an
arbitrary live kernel-object lifetime contract.

[Analysis](analysis.md), [admission](admission.csv), [shape](shape.csv),
[BTF](btf.csv), [sequential cases](cases.csv), [concurrent rounds](concurrency.csv),
[summary](summary.csv), [attempts](attempts.csv), [guests](guests.csv),
[saved WK rows](wk.csv).
Raw: `results/proto-atomic-or-retry-collapse-20261011/`, compressed and retained.
Canonical execution attempts fail before any BPF entry executes; only the
separate L1 run supplies execution evidence. No whole-image batch or timings.

```sh
python3 archive/experiments/proto/atomic-or-retry-collapse/run.py --out results/<fresh-run>
python3 archive/experiments/proto/atomic-or-retry-collapse/extract.py --raw results/<fresh-run>
```

The runner reads selected cached units, the saved driver, canonical BTF/image
and existing L1 execution image in place. Python orchestrates and extracts;
the transformation, native ABI wrapper and libbpf loaders are C++.
