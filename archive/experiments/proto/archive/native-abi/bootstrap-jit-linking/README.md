# A stock JIT return can depend on code outside the component

Question added after the requested sequence: is an admitted constant-return
component's JIT text self-contained when CPU mitigations are enabled?

Setup: the same Clang 18 two-instruction component and minimal KVM boot caller
as `bootstrap-precompiled`. This time the export guest uses the existing
GCC-built development image with its default mitigations. It exports exact JIT
text and its runtime address, then identifies the final jump's target from
that guest's `/proc/kallsyms`. The second KVM guest copies the tiny component
text at 0x50000 without changing bytes or linking external code. This is a
linking diagnostic, not a product code cache or a proposed text rewriter.

Result: **31 JIT bytes**. The final instruction jumps to
`retbleed_return_thunk` in the source kernel. Exact text in the early guest
did not return; KVM reported **exit 8 (`KVM_EXIT_SHUTDOWN`)**. Its unchanged
relative displacement was -509901551, giving an unmapped destination after
the code move. The raw failure is retained and treated as the measured
negative result. In the earlier image without mitigations the same BPF
component emitted 27 bytes ending in RET and returned successfully.

What it teaches: the source BPF call graph is not the complete emitted-code
dependency graph. Even a constant-return component can acquire an external
return thunk from the JIT and CPU mitigation selection. Early handoff needs
those bindings and code available at their final addresses. This does not
justify disabling mitigations in the product or rewriting verified bytecode.
It also does not establish an exact relocatable component-loading mechanism.
The returned target was measured from the real guest, rather than inferred
only from `emit_return` in the current source.

Raw: `results/px3-bootstrap-linking-20261010-02/` (`linux-console.log.gz`,
full verifier log in `guest-logs.tar.gz`, `early-boot.log.gz`, `build.log.gz`,
`summary.json`). `-01/` captured the same failure without runtime-symbol
identification. Image read in place:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3, build #63, 2026-10-03.
No canonical input or image copied.

Reproduce: `python3 archive/experiments/proto/archive/native-abi/bootstrap-jit-linking/run.py --out
results/px3-bootstrap-linking-<unique-run>`; optional `--image` may select a
different return policy, which is reported rather than assumed.
