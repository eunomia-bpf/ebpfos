# Paper versus artifact correction, 2026-09-08

Audited `docs/paper/main.tex` against current AGENTS.md, implementation.md,
formal/ComponentGraphPublish.cfg and the retained rollback matrix and v66
compiler KVM failure. This is a factual consistency correction, not a new
scientific direction or an acceptance review.

Major conflicts corrected: the permanent native verifier/nucleus claim opposed
the authorized source/LLVM-first donor-retirement target; the implementation
section presented historical hooks as the current delivery path; refinement
and evaluation wording could be read as completed results. The paper now states
the current stored-pointer admission failure, separates individual executed
operations from workload continuity, and bounds the TLC result: one object,
three roles, two call identifiers, two epochs and two operations; 853 distinct
states and 13 expected matrix outcomes. The compositional theorem remains open.

Validation: `make -C docs/paper` completed both pdflatex passes. Raw output is
`latex-build.log`. No KVM rerun was needed for this paper-only correction.
Existing RQs and result placeholders remain. Literature, baselines, full workload
execution and complete formal claims remain unfinished. This is research
maintenance alongside the independent implementation worker, not a product
milestone or evidence that BusyBox runs.
