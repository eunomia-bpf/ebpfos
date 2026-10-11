# Returning steps for the real Linux string comparison

**Question.** Can a generic LLVM backedge cut admit and execute `strcmp`
without limiting the number of compared bytes?

**Setup.** One real function extracted by name from WK's prepared LLVM IR.
The generic parser prototype's cut spills PHIs and cross-block values, returns
pending at the latch, and resumes at the source header. Separate native and
stock-JIT KVM guests compare 374 inputs at one and sixteen calls per entry.
No full-image batch or product change.

**Result.** Unsplit rejects for an infinite loop after 151 processed instructions.
Both cuts admit; all 748 complete results and every checked input byte match
the separate native original. Inputs reach 8,191 bytes, include long equal
prefixes and unsigned bytes 128/255. The record is 160 bytes. One/sixteen-call
entries need 142/2,010 processed instructions and 541/826 JIT bytes.
The sixteen-call group receives a named independent verifier success.

**What it teaches.** This loop needs a returning verification boundary rather
than a made-up string limit. The same generic cut handles both the parser and
string comparison. The simple spill layout is costly; no cycle result is
claimed. Diagnostic nofault reads and userspace re-entry leave the original
typed pointer, lifetime and compiled-runtime contracts open.

[Analysis](analysis.md), [measurements](measurements.csv), [cases](cases.csv),
[native oracle](native.csv). Raw:
`results/proto-strcmp-verified-steps-20261011-02/` (successful retry);
`-01/` retains the actual fixture-overlap failure. All retained output is
compressed; canonical IR and images are read in place.

```sh
python3 experiments/proto/strcmp-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/strcmp-verified-steps/extract.py --raw results/<fresh-run>
```
