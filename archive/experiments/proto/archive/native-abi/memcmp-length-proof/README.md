# Caller lengths for the real memcmp loops

**Question:** Does the core `memcmp` word-scan/byte-fallback shape need a loop
rewrite, or does a caller length bound admit the unchanged body? How does
stock verifier work grow with that bound?

**Setup:** Ten load-only controls of one saved WK-lowered function on canonical
stock Linux in KVM. Root linkage and the diagnostic caller's length vary;
two controls also run ordinary LLVM loop/induction cleanup. The original
read helpers, scalar-tail ABI and Linux loop/return behavior remain present.

**Result:** All controls emit the identical 51-slot root with zero BPF stack.
Static caller lengths 0–7, 0–8, 0–64, 0–512 and 0–4,096 admit at 185, 416,
2,918, 25,430 and 205,526 processed instructions. Both globals and unbounded
static reject at 8,193 pending jumps. The global caller's 0–64 bound does
not reach its independent proof. Cleanup changes neither BPF bytes nor counts.

**What it teaches:** Both real loop shapes are tractable for these finite
caller contracts. Proof work grows with the extent; a larger processed count
can still admit when pending paths stay bounded. Splitting needs contracts
that survive the verification boundary. These synthetic ranges are no
all-caller proof, kernel-object authority, source length cap or product fix.
No BPF entry executes; no timing or whole-image batch runs.

[Analysis](analysis.md), [admission](admission.csv), [BTF linkage](btf.csv),
[IR preparation](shape.csv), [guests](guests.csv), [attempts](attempts.csv),
[partial recovered result](partial.csv), [saved WK row](wk.csv).
Raw: `results/proto-memcmp-length-proof-20261011/`, compressed and retained.
Two interrupted transports precede the completed ten-control guest; their
partial evidence is preserved separately.

```sh
python3 archive/experiments/proto/archive/native-abi/memcmp-length-proof/run.py --out results/<fresh-run>
python3 archive/experiments/proto/archive/native-abi/memcmp-length-proof/extract.py --raw results/<fresh-run>
```

For an interrupted transport, `resume.py --out <same-run> --label <new-label>`
reuses its compiled objects in one fresh guest. C++ performs the LLVM change,
BTF reporting and libbpf loading; Python only orchestrates and extracts.
Canonical IR, BTF and images are not copied.
