# REVIEW-007: shared empty-assembly recognition

## Question

Can source and IR analyses share one decision about whether a template emits no instruction, while keeping their different proof obligations explicit?

## Setup

Added the lightweight shared `plan/asm_barrier.h` predicate and replaced the four template-empty checks in source CFG facts, preemption summaries, source-value effects and native-query analysis. All use whitespace-trimmed emptiness. The source CFG reader still separately requires no input/output operands, no asm-goto and its original memory/cc clobber vocabulary before claiming preserved execution context. Other consumer checks are retained.

Focused controls run the actual preemption-summary plugin, the existing native-query control executable and the existing source resource/barrier fixture. The preemption fixture includes a whitespace-only barrier and confirms that the analysis leaves IR unchanged. A real four-CPU, 2048-MiB KVM guest boots the retained Linux 7.1.8 IMAGE kernel and executes the freshly built source-facts plugin and native-query controls. Its C input distinguishes empty/whitespace templates from unusual clobbers, input operands and a real instruction. Inputs remain under `/workspaces/AUDIT-inputs/build/review007`; raw output is under `results/review-007/`.

Only the include and shared predicate call from the dirty source CFG header are committed; unrelated pending source-analysis edits remain with their owner. The code-map row lands with the new shared header.

## Results

| Control | Result |
|---|---|
| Preemption summaries, including whitespace | Passed; input IR unchanged |
| Existing native-query scope controls | Passed |
| Existing source barrier/resource fixture | 1 passed |
| Actual source plugin and native-query controls in KVM | Passed; unusual clobbers and operands retain source-context obligations |

## Limits

The shared predicate states only that the template emits no machine instruction. It grants no operand, ordering, lifetime, memory or execution-context proof by itself. The KVM controls execute compiler/analysis helpers; no new BPF kernel execution or whole-image admission is claimed. No full make test or coverage command was run.

## Conclusion

REVIEW-007 is fixed through one shared template predicate and caller-specific proof checks. Focused host and real KVM controls pass.
