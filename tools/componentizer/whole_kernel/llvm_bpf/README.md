This builds the upstream LLVM 18.1.3 BPF target with the native ABI patch,
against the installed LLVM 18.1 development libraries. It uses the upstream
target's SelectionDAG pipeline, register descriptions and machine emitter.
The kernel register contracts and x86 JIT must support the extended ABI before
loading its output. The whole-image compiler build uses this target by default.

Obtain `llvm/lib/Target/BPF` from
[LLVM 18.1.3](https://github.com/llvm/llvm-project/tree/llvmorg-18.1.3/llvm/lib/Target/BPF),
retaining its directory structure. Apply `native-abi.patch` at the LLVM project
root. Apply `enum-forward.patch` to encode forward enum declarations without sizes
as the empty four-byte enums used by libbpf. Complete enum sizes remain unchanged.
Apply `stack-args.patch` after the native ABI patch to add native stack arguments,
by-value records and hidden result buffers. This second patch emits BTF frame-layout tags;
ordinary global verification supports the integer forms. Native kfunc/callx
stack values and pointer-bearing value contracts remain C4 work. Run the compiler
driver:

```
python3 tools/compiler.py whole-kernel build-native-backend \
  /var/tmp/bpf-codegen PATCHED_LLVM/llvm/lib/Target/BPF /var/tmp/bpf-build 4
```

The target retains LLVM's Apache-2.0-with-LLVM-exception license. Only the BPF
target is rebuilt; the remaining LLVM libraries are unchanged. The executable
links the target and LLVM libraries statically, avoiding duplicate registration
of the stock BPF target's options.

Pass `auto` as the source directory to fetch only the pinned BPF target files,
apply the compiler patches and build against the installed SDK. The source cache and
build output remain in the chosen build directory; an explicit source directory
continues to support an offline build.

`bit-counts.patch` uses LLVM's standard expansion for leading and trailing
zero counts on both legal integer widths. The defined-zero variants return
the operand width at zero; the undefined-zero variants retain their source
precondition. The target routes population count through LLVM's register-only
expansion, avoiding an unsupported constant-pool lookup. These operations use
ordinary BPF arithmetic, without a helper call or a run-time safety check.
