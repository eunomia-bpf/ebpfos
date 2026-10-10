# A direct-call baseline can include different tail-call optimization

In the closed-dispatch KVM prototype, native Clang emitted tail jumps for both
direct dispatch and function-pointer dispatch; BPF kept the dispatcher's
call/return pair. Raw: `results/proto-closed-dispatch-uniform-20261010/` native
disassembly and timing archives. A call-cost comparison must report that
compiler difference rather than attribute the entire gap to register or
instruction quality; the fixture now uses identical XOR work in every target.
