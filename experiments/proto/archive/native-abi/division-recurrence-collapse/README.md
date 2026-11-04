# Mixed-width division recurrence and its zero-divisor path

**Question.** Can exact quotient/remainder arithmetic admit WK's rejected
`iter_div_u64_rem`, whose remainder is u64 but quotient accumulator is u32?
What contract remains necessary when the source does not terminate for zero?

**Setup.** One saved WK body, six stock KVM load controls and a separate native
KVM guest. A C++ LLVM prototype preserves the original zero-divisor path and
summarizes only positive divisors. Caller controls select positive divisors,
or construct inputs with mathematical quotient at most 64 or 4,096. Native
controls compare the actual Linux header, saved body and transformed body;
wide inputs also expose premature quotient truncation.

**Result.** The summarized static form admits at 20 processed instructions,
two states and 25 translated slots. The original, both bounded callers and
both summarized globals still hit 1,000,001 processed instructions. Two
saturated trace attempts are retained separately from their compact retries.
See [analysis](analysis.md) and [admission data](admission.csv).
Native controls cover 77,952 positive-divisor
cases and 225,576 result comparisons without mismatches or canary errors.
The source and saved loop run on 73,812 cases with quotient at most 4,096;
the other 4,140 test only the summarized body against division/remainder.
Premature truncation gives 2,120 wrong remainders. Nine zero-divisor controls
make no return or output write within a 100 ms watchdog window.

**What it teaches.** Mixed widths require computing the full quotient before
narrowing the returned accumulator; the remainder cannot use its narrowed
value. Exact arithmetic can remove proof work on positive divisors. A
source-preserving zero path still needs a nonzero contract wherever it is
verified. Mathematical bounds formed from correlated arguments need not be
visible to stock scalar analysis. Caller controls establish diagnostic
contracts, not all Linux callers or a product repair.

Raw: `results/proto-division-recurrence-collapse-20261011/`, compressed and
retained. Thirteen adjacent CSVs (34,592 bytes) retain verdicts, counts, selected inputs, negative
controls and guest identities. No BPF entry executes, whole-image batch runs,
verifier semantics or budgets change, or product path is edited.

```sh
python3 experiments/proto/archive/native-abi/division-recurrence-collapse/run.py --out results/<fresh-run>
python3 experiments/proto/archive/native-abi/division-recurrence-collapse/retry_stats.py --raw results/<fresh-run>
python3 experiments/proto/archive/native-abi/division-recurrence-collapse/extract.py --raw results/<fresh-run>
```

The runner requires the saved WK cache, frozen diagnostic driver and existing
canonical inputs named in `run.py`; it reads canonical BTF/image in place.
C++ performs the transformation and native controls. Python orchestrates and
extracts. Reused libbpf C API loader and KVM transport are captured in raw.
The existing [arithmetic-summary](../../../../../archive/lessons/guarded-subtraction-loops.md)
and [diagnostic-capacity](../../../../../archive/lessons/px2-verifier-log-capacity.md)
lessons are updated with this case.
