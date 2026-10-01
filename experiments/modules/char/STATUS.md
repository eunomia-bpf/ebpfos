# M3 character devices (2026-10-01)

- Unchanged `drivers/char/mem.c` compiles to LLVM IR and a diagnostic BPF ELF with Clang 18.1.3 and the shared arena ABI pass. Raw commands, logs and object: `results/m3-20261001/char-mem-abi-object/`; the no-MMU arch scaffold is used. The object is not loadable as a component: physical-memory imports and other foreign resources remain unresolved. Arena compat provides isolation, not verification.
- Real 4-vCPU KVM native-route baseline: `results/m3-char-native-20261001T101426Z/guest.log`. Live open FDs for `/dev/null`, `/dev/zero` and `/dev/full` preserved expected read/write/llseek results through attach and detach; the route recorded 1, 1 and 2 native entries. Read syscalls on null/zero and all llseek calls still use native slots outside the current generic route.
- Incremental cost so far: generic compile driver 67 lines, arena runtime declaration 7 lines, `asm/io.h` 3 lines; no new effects or kernel route code yet.
- Next: lower the selected source methods to typed iterator effects, extend generic file routing for read/llseek and fault fallback, then load and publish in KVM on the same FDs.
