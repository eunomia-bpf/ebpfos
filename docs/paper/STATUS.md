# Paper lane status

- Current-design draft: `main.tex` and seven included section files.
- Builds with `make` (two `pdflatex` passes); no TeX warnings in `main.log`.
- Evidence: `experiments/e1-carrier/README.md`, `experiments/e2-ownership/README.md`, `experiments/z-componentizer/README.md`, `configs/KERNEL-DELTA.md`, and `runtime/`.
- Raw runs cited under `results/`; these remain untracked.
- Latest included result: source-derived `dummy_xmit` method takeover in KVM (`e75d6a7`), with native object state and remaining methods.
- Open outcome: automatically generated, verifier-admitted live-object takeover and differential equivalence in KVM.
- Next: update measured results as other lanes commit; keep pending results labeled TODO.
