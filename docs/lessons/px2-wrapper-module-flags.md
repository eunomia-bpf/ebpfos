# Kernel IR wrappers need matching LLVM module flags

A BPF wrapper compiled with ordinary Clang flags would not link to canonical
kernel IR: `wchar_size` conflicted. `-fshort-wchar` matches that kernel build.
Raw: `results/proto-code-quality-20261010/failed-wchar-link.gz` and `link.gz`.
Trade-off: matching the source build's ABI flags keeps the diagnostic wrapper
compatible; deleting conflicting module flags would conceal the mismatch.
