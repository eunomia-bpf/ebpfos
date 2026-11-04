# Allocation order at a verification call boundary

**Question.** Does a caller-provided allocation order of 0–10 admit the real
`__zone_watermark_ok` loop, and does that fact survive independent global
verification?

**Setup.** Five load-only controls use one archived, lowered Linux function,
LLVM 18.1.3/BPF v3 and the canonical stock Linux 7.1.8 #10 KVM guest. Only
root linkage/debug ownership and the diagnostic caller's order operand change.
A fifth control also unrolls the proven three-visit inner loop. No entry runs.
This is a selected function experiment, with no whole-image batch.

**Result.** Global/unbounded, global/bounded and static/unbounded reject at
8,193 jumps. Static/bounded admits with 2,402 processed instructions and
54 total states; its allocation body has exactly the same 156 instruction
slots as the three rejecting controls. Inner unrolling also admits, at
170 slots, 2,015 processed instructions and 62 total states.

**What it teaches.** A caller range can make this real body tractable in
caller context, but the same range does not constrain its independently
verified global. Splitting functions needs contracts that survive the new
verification boundary. The synthetic caller range is a diagnostic assumption,
not a proof about all Linux callers or a product transformation. This does
not establish valid kernel objects, typed memory safety or execution.

**Evidence.** [Analysis](analysis.md), [admission counts](admission.csv),
[BTF linkage](btf.csv), [attempts](attempts.csv), [guest](guest.csv).
Raw: `results/proto-zone-order-call-boundary-20261011/`; successful KVM
loads are in `final-corrected/loads/`. Failed host attempts remain compressed.

Reproduce with a fresh output directory (the prior selected-module archive
and canonical image/libbpf must exist):

```sh
python3 archive/experiments/proto/archive/native-abi/zone-order-call-boundary/run.py --out results/<fresh-run>
python3 archive/experiments/proto/archive/native-abi/zone-order-call-boundary/extract.py --raw results/<fresh-run>
```

`shape.cpp` performs the LLVM changes; `load.cpp` only loads and reports;
`btf.cpp` reads emitted metadata. Python orchestrates and extracts tables.
