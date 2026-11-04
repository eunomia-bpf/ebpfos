# Inlining broke a shape assertion while preserving its safety discriminator

A test that requires an intermediate call to remain can fail after valid inlining even when the intended negative safety property is still enforced. Treating that shape failure as a semantic regression misdiagnoses the compiler.

## What happened

The [September 19 raw contract record](https://github.com/eunomia-bpf/ebpfos/blob/5123cb1e/results/b82bb75-negative-contract-20260919/README.md) captured the exact failing assertRegex: transformed reject_stack_pointer_identity no longer called pointer_bucket. The next assertion, requiring no ebpfos.identity in that stack-derived case, passed. The full transformed module contained zero pointer_bucket definitions; the non-stack consume_inode still received identity while the stack case did not. Captured IR and the documented unittest command are under `results/b82bb75-negative-contract-20260919/`. These are host compiler/test observations, not new stock admissions or runtime pointer authority.

The final assertion repair is retained on September 20 in [ed7c0898](https://github.com/eunomia-bpf/ebpfos/commit/ed7c089825131cf07eaf6994c245b5f789d2d8c2). It removed the `call .*@pointer_bucket` regex, kept the stack body's `ebpfos.identity` absence check, and added a payload check excluding the stack-derived caller from all arena-pointer identity records. The existing positive record remained. The commit reports the exact sidecar test passing and the file's assertion failures falling from two to zero, with ten API/header build errors still present in other checks. This is a completed host assertion repair, not zero failures across the entire compiler suite or stock admission of that pointer path.

## Root cause

The failing predicate checked the presence of an intermediate call after optimization rather than the forbidden identity-minting result. The raw record directly distinguishes the broken shape assertion from the still-working semantic discriminator.

## Options and trade-offs

Pinning a particular IR shape is easy but brittle under legitimate optimization. Checking the actual forbidden effect and a discriminating positive counterpart requires precise semantic expectations and avoids rejecting valid inlining. Removing the entire negative test would lose real safety coverage. Source calls may inline if Linux values/effects remain faithful; stock verification of the emitted program remains independently required. This test failure supplied no performance result and no evidence that stack-derived pointers became authorized.

## Decision and rule location

The September 19 record diagnosed the shape assertion; the [September 20 patch](https://github.com/eunomia-bpf/ebpfos/commit/ed7c089825131cf07eaf6994c245b5f789d2d8c2) repaired that assertion while retaining the negative effect and positive counterpart. [Design Compilation and P3/P4](../../docs/design.md) owns faithful lowering and safe actual effects; [AGENTS.md Safety invariant](../../AGENTS.md) owns honest failures. Separate suite errors and actual compiled-pointer admission do not become successes from this repair.

## Notice it early

When optimization changes a test’s call/body shape, inspect the forbidden effect in both negative and positive cases before classifying the failure. Keep LLVM validity, semantic discrimination and stock admission separate.

The [October 12 root-union controls/CSV](../../experiments/v-verifier/UNION-ROOT-20261012.md)
initially store an integer then dereference its pointer alias. LLVM forwards
the integer into that separate dereference, so the root argument's bounded
output requirement is valid even though the other address remains unproved.
The corrected negative retains a volatile pointer reload from the union.
Both source/IR variants and the failed assertion remain in
`results/v-union-root-20261012/raw.tar.gz`; no unsafe program was executed.

The [October 13 global scalar-contract check/CSV](../../experiments/sc-static-calls/GLOBAL-SCALAR-20261013.md) initially loads three malformed-tag controls successfully: LLVM eliminates calls to their pure identity helpers, so the verifier never visits the tagged globals. Retaining a volatile observation in those shared controls makes the actual calls survive. Both variants and their KVM verdicts remain in `results/sc-global-scalar-20261013/`; an unvisited bad declaration supplies no contract-check verdict. The ordinary callback control also rejects at the existing static-callback gate; a separate exception-callback control exercises the new maximum-contract exclusion.


The October19 [shift-domain host controls](../../experiments/p-asm-files/shift-domain-20261019/controls.csv) initially expect a signed C left shift to carry LLVM nsw. Clang18 emits plain shl,so the proposed overflow negative is accepted without violating the IR contract. Retaining a signed multiply after the shift produces an actual nsw obligation and the expected refusal. The failed source/IR and corrected control remain in the compressed host artifacts;the [setup extract](../../experiments/p-asm-files/shift-domain-20261019/setup.csv) distinguishes that fixture error from the separately repaired zext nneg range proof. No overflow flag is erased.
