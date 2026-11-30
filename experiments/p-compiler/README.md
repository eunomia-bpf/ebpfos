# Compiler emission and export experiments

These studies examine source emission, native instruction transport, frame/ABI metadata and export throughput. Mechanism controls retain their exact compiler and guest inputs rather than standing in for whole-image measurement.

[Parallel export qualification](export-speed/analysis.md), job49 plus retained-data reader57, compares128real functions:213.715s serial and120.013s with two load workers. Final object bytes, manifests and result fields match; the recorded speed ratio is1.78 for this sample. [The configuration](export-speed/config.json) identifies the source receipt and raw comparison. Later build-cache diagnostics are separate from KVM export timing.

Run one existing native-versus-compiled KVM control:

```sh
python3 -m tools.componentizer.whole_kernel.native_sequence_kvm --compiler /workspaces/asm-inputs/build/bpf-codegen --kernel-build /workspaces/asmjit-inputs/build --image /workspaces/asm-inputs/transport/alignstack.bzImage --inputs /workspaces/asm-inputs/codegen-kvm --work /workspaces/asm-inputs/build/kvm-control --output results/compiler-source-example --csv results/compiler-source-example.csv
```

The control requires its recorded compiler and prepared kernel inputs. It checks effects of compiled source fixtures; it does not establish verification of trusted native sequences. [The compiler report](c6/analysis.md) describes frame alignment, exception paths and original-object AOT comparisons. Export-qualification raw data is `/workspaces/store/export-speed-load-pool/qualification-128/comparison.json`; source/JIT controls retain `results/asm/` and `results/section/` raw directories. Historical inputs must be retrieved from their producing system for exact replay.
