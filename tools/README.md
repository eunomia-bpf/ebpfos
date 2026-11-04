# Shared tools

Start with [the job-to-module map](../docs/code-map.md) to find the implementation to extend.

- [componentizer/](componentizer/README.md): source discovery, LLVM compiler passes and component preparation; command: `python3 tools/compiler.py`.
- [aot/](aot/README.md): source export and normal Kbuild image linking.
- [eval/](eval/README.md): evaluation commands and workload comparisons; command: `python3 -m tools.eval`.
- [kvm_guest/](kvm_guest/): guest transport and process ownership.
- [rt.py](rt.py): the command interface to [runtime/](../runtime/README.md).
