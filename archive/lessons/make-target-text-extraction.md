# Build-wiring text extraction omitted repeated Make declarations

A source-text build check treated a Make target as one contiguous declaration and stopped at the next target header, including a repeated declaration of the same target. It could therefore omit part of the wiring it intended to inspect. Repairing that extraction makes the diagnostic more useful, but finding an option in source text still does not establish the active Make configuration, a completed compiler build or stock admission. [September 24 repair](https://github.com/eunomia-bpf/ebpfos/commit/7947fbf0f9087cf19b54e2e3abd629089f2d9c49).

## What happened

On 2026-09-24 at 01:50 UTC [7947fbf0](https://github.com/eunomia-bpf/ebpfos/commit/7947fbf0f9087cf19b54e2e3abd629089f2d9c49) replaced regular-expression target extraction in the successor stage's build-wiring check with `target_block`. The original expression stopped before a subsequent column-zero target header. The replacement continues across repeated same-name headers, tabbed recipes, comments, blank lines and `ifeq`/`ifneq`/`else`/`endif` lines, stopping at another unrecognized line. This is direct source evidence of the extraction repair, not a reconstructed failing invocation. The one-line commit body names no traceback, passing output or results directory.

The whole [historical check](https://github.com/eunomia-bpf/ebpfos/blob/7947fbf0f9087cf19b54e2e3abd629089f2d9c49/tests/selfhost-successor-stage-preconditions/check-build-wiring.py) reads the Makefile, binding script and loader script. It asserts target/option text, selected prerequisites, four-CPU text and loader source names, then prints `SELFHOST_SUCCESSOR_BUILD_WIRING_PASS` with required/bound/linked labels. It does not invoke Make, build a loader, load a BPF program or execute a guest. Those printed words are assertion labels whose evidence is text presence, not executed linking or verifier verdicts.

Nearby [d896a798](https://github.com/eunomia-bpf/ebpfos/commit/d896a79828fb8c118dbac0fb37c899791725aaf8) added the compiler build prerequisite, and [af40e25c](https://github.com/eunomia-bpf/ebpfos/commit/af40e25c69d4f6bfa9406cd8efbc146de12836c6) made that prerequisite conditional to preserve an explicitly supplied compiler. Their separate [compiler-path lesson](explicit-compiler-path-built-as-output.md) records the actual input/output distinction. The parser repair is a different problem: a diagnostic consumer must inspect the structure its producer really uses.

## Root cause

The original extractor conflated the first textual declaration with the complete target. The repaired helper still recognizes a restricted local layout rather than all Make semantics: it does not evaluate conditions, expand variables or follow included definitions. Inference from its stop condition: a same-name declaration separated by an unrelated target would remain outside the collected block. That is an available control, not a witnessed historical failure. [Whole repair](https://github.com/eunomia-bpf/ebpfos/commit/7947fbf0f9087cf19b54e2e3abd629089f2d9c49).

## Options and trade-offs

A small text recognizer is fast, easy to review and can catch a missing literal option without starting expensive builds. Supporting the observed repeated declarations costs little, but the check must state that narrow scope. Inspecting Make's selected database or the actual command for a chosen configuration requires more orchestration and can answer a stronger dependency question; it still is not execution evidence. A real build and KVM run cost time and disk but establish their respective stages. Make dry-run alone can execute recursive recipes, as the separate [dry-run lesson](recursive-make-dry-run.md) records. None of these diagnostic choices changes Linux behavior, stock-verifier semantics or measured runtime performance.

Today's C++ compiler and libbpf builds still need useful input and command diagnostics, with Python confined to orchestration/tests. Restoring the retired successor executor to obtain a passing wiring label would not fit [design Compilation/Verification and Not part of the design](../../docs/design.md). A broad new admission gate based on text, labels or provenance would not repair this observed parsing bug; [CONTRIBUTING.md](../../CONTRIBUTING.md) limits checks to real properties.

## Decision and rule location

The historical check adopted the restricted line collector in [7947fbf0](https://github.com/eunomia-bpf/ebpfos/commit/7947fbf0f9087cf19b54e2e3abd629089f2d9c49). That is a source repair with no retained execution claim. The successor route is retired; current diagnostic scope and honest failure reporting are owned by [CONTRIBUTING.md](../../CONTRIBUTING.md), and actual build/admission work by [implementation.md](../../docs/implementation.md). Complete Make interpretation was not established by this helper; its inferred coverage limits remain historical limitations, not a new product requirement.

## Notice it early

Compare a target with adjacent repeated headers, definitions under both conditional branches and a proposed separated same-name declaration. Distinguish extracted text from the command selected for actual configuration values. State which stage a PASS describes, and retain an extraction/setup failure separately from a compiler or verifier failure. These are proposed host controls, not runs by this audit. [Actual assertion scope](https://github.com/eunomia-bpf/ebpfos/blob/7947fbf0f9087cf19b54e2e3abd629089f2d9c49/tests/selfhost-successor-stage-preconditions/check-build-wiring.py).
