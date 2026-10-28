This builds the upstream LLVM 18.1.3 BPF target with the native ABI patch,
against the installed LLVM 18.1 development libraries. It uses the upstream
target's SelectionDAG pipeline, register descriptions and machine emitter.
The kernel register contracts and x86 JIT must support the extended ABI before
loading its output. This build is separate from activating it as the production
compiler's default.

Obtain `llvm/lib/Target/BPF` from
[LLVM 18.1.3](https://github.com/llvm/llvm-project/tree/llvmorg-18.1.3/llvm/lib/Target/BPF),
retaining its directory structure. Apply `native-abi.patch` at the LLVM project
root. Apply `stack-args.patch` after it to add native stack arguments, by-value
records and hidden result buffers. This second patch emits BTF frame-layout tags;
normal verifier admission for those layouts is still C4 work. Run the compiler
driver:

```
python3 tools/compiler.py whole-kernel build-native-backend \
  /var/tmp/bpf-codegen PATCHED_LLVM/llvm/lib/Target/BPF /var/tmp/bpf-build 4
```

The target retains LLVM's Apache-2.0-with-LLVM-exception license. Only the BPF
target is rebuilt; the remaining LLVM libraries are unchanged. The executable
links the target and LLVM libraries statically, avoiding duplicate registration
of the stock BPF target's options.
