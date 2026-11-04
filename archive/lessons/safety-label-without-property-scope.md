# A generic safety comparison lacked a stated property

Calling one OS mechanism safer does not say whether the claim concerns memory access, policy-output validation, permissions, lifetime or complete filesystem correctness. A smaller implementation boundary alone does not establish all those properties.

## What happened

The [July 12 logic review](https://github.com/eunomia-bpf/ebpfos/blob/179e642a/docs/tmp/cycle-0000-20260712T202757-0700/02-write-gate/iter-refine-writing-20260712T210327-0700/round-3-logic-flow.md) required concrete RQ3 safety evidence. The [July 14 review](https://github.com/eunomia-bpf/ebpfos/blob/179e642a/docs/tmp/bootstrap/step-0002-20260713T004618-0700/02-write-gate/iter-refine-writing-20260714T143346-0700/2026-07-14-round-3-logic-flow.md) again found undefined “safer” wording and separated verifier bounds, kernel validation of action outputs, malformed-decision containment and lower-filesystem ownership from full filesystem correctness. These were writing and evidence-scope repairs, not executed containment tests or a safety proof.

The [June 26 introduction](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/详细讨论/01-namei_ext-技术系统介绍与背景.md) proposes fault containment limited to fail-closed or sibling misnaming as an alternative to a broad safety claim. The same document also identifies symlink/mount traversal and audit/path-policy questions, and its companion [design review](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/详细讨论/02-namei_ext-深度研究-撞车检索-对抗性审查-研究方向.md) lists the containment statement as a proposed research direction. It supplies no complete proof or executed fault matrix. Inference: verifier-bounded invocation and syntactic name validation alone do not establish every system-wide consequence in that proposed set. Keeping the desired property explicit is useful; calling it proved would repeat the scope error. The historical hook is retired, and today each claimed property needs its actual source/lifetime/context argument.

## Root cause

The cited reviews identify an undefined comparative claim that mixed implementation size and ownership with independent safety obligations. Inference: accepting the phrase without naming the property would let one successful check stand in for several untested ones.

## Options and trade-offs

Naming each property makes a comparison reviewable at small documentation cost, but actual lifetime, permission and concurrency evidence still takes implementation and experiment work. Counting methods or code size is cheap descriptive evidence, not a safety theorem. Delegating semantics to native Linux reduced the old policy boundary while retaining native dependencies; today’s compiled Linux must preserve those semantics itself. Stock verifier admission is necessary for its stated properties and does not by itself prove full Linux equivalence or progress. No performance result follows from narrower wording.

## Decision and rule location

The historical claim was narrowed; the native delegation architecture is retired. [Design Safety, Verification and P4/P5](../../docs/design.md) owns today’s actual obligations and [AGENTS.md Safety invariant](../../AGENTS.md) forbids weakened verification and exaggerated proof claims. Complete compiled-kernel safety and behavior remain open.

## Notice it early

For every safety adjective, state the forbidden failure, responsible mechanism and evidence. Keep memory safety, authorization, lifetime, progress and functional equivalence separate when their checks differ.
