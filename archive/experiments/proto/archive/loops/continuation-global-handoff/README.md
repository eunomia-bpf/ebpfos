# Verify the handoff independently after removing an unused argument

**Question.** Can removing the handoff helper's unused context argument let it
verify as a global function while retaining bounded-loop admission and Linux
source behavior?

**Setup.** Compare the private one-pointer helper with a global zero-argument
helper at entry ceilings one/eight. The C++ LLVM pass requires the argument to
have no IR uses, clones the body with a zero-argument physical signature and
emits matching global debug/BTF metadata. It rewrites the caller. The same
80-byte records, step, copy and per-call diagnostics remain. Fresh separate
native Linux and stock-verifier/JIT KVM guests run 1,961 inputs per form.
Byte observations use the stock probe-read helper; no typed direct kernel-load
result is claimed. Only `strpbrk` is extracted; no product or kernel change.

**Result.** All four admit with unchanged limits. Both global handoffs have a
named independent verifier success, alongside step, reader and copy.

| Helper | Entry ceiling | Processed instructions | BPF slots | JIT bytes |
|---|---:|---:|---:|---:|
| Private, one unused argument | 1 | 486 | 284 | 1,439 |
| Global, zero arguments | 1 | 436 | 282 | 1,427 |
| Private, one unused argument | 8 | 3,015 | 284 | 1,440 |
| Global, zero arguments | 8 | 529 | 282 | 1,428 |

All **7,844 comparisons** preserve Linux pointer results, both arrays and
**1,854,280 ordered reads**, zero errors. Each form completes the same 458,425
handoffs, including the longest 261,631-handoff source case. Outer entries
stay 464,308/62,773 at ceilings one/eight. All per-call address and selector
checks pass. Non-entry executable text is byte-identical; caller text shrinks
192→176 bytes. Builds, guests and extraction pass on the first attempt.

**What it teaches.** A truly unused context parameter can impose an unnecessary
interface on independent verification. Removing it gives this helper a complete
zero-argument global contract. The signature and linkage both change, so the
measurement covers their joint effect. The global checker accepts the actual
body; it does not bypass it. This result uses fixed fixture maps and native
re-entry, with source-pointer lifetime and CPU/context retention still open.
No latency or cycle saving is measured.

[Analysis](analysis.md), [measurements](measurements.csv), [execution](execution.csv),
[private one](private-1-cases.csv), [private eight](private-8-cases.csv),
[global one](global-1-cases.csv), [global eight](global-8-cases.csv),
[Linux controls](native.csv), [BTF fields](btf-fields.csv),
[function interfaces](functions.csv), [code comparison](code-comparison.csv),
[allocations](allocations.csv) and [attempt](attempts.csv).
Compressed raw: `results/proto-continuation-global-handoff-20261012-01/`.

```sh
python3 experiments/proto/archive/loops/continuation-global-handoff/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/continuation-global-handoff/extract.py \
  --raw results/proto-continuation-global-handoff-20261012-01
```

Next compiler question: can the independently verified global helper retain
admission at larger entry ceilings, such as 32/128 handoffs, while preserving
long source completion and read order?
