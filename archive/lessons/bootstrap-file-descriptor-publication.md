# Program descriptor publication added a filesystem boot dependency

The earliest usable point for the verifier/JIT need not be the earliest usable point for its public loader wrapper. Publishing a program descriptor introduces filesystem prerequisites beyond admitting and executing code.

## What happened

On 2026-10-10 [cdb43ece](https://github.com/eunomia-bpf/ebpfos/commit/cdb43ece) retained a four-vCPU KVM boot fault at `__anon_inode_getfile+0x5b`, address `0x120`, through `bpf_prog_load` before workqueue initialization; PID 1 panicked. Raw: `results/px3-bootstrap-loader-20261010-01/linux-console.log.gz`. A separate direct-API control admitted two instructions, emitted 27 JIT bytes and returned 74565 at all five tested stages; invalid-pointer controls returned EACCES. Late descriptor publication/close succeeded. Raw: `results/px3-bootstrap-loader-20261010-02/`; [the report](../../experiments/proto/archive/native-abi/bootstrap-loader-stages/analysis.md) records `fa4111f7` test kernel, Clang/LLD 18.1.3 and actual boot prerequisites. The earliest tested stage had one online CPU, IRQs enabled and allocation already available; this locates a working point rather than the earliest possible boot point.

## Root cause

After verification/runtime selection, `bpf_prog_load` publishes an anonymous-inode file descriptor. `anon_inode_init` is an fs_initcall and had not supplied its inode/mount at the earlier call site. The fault incremented a null inode’s reference count. Reaching this stage alone does not measure prior JIT output or execution.

## Options and trade-offs

Direct core APIs avoid the descriptor dependency but require explicit program setup/lifetime management; this native test driver is a diagnostic, not the compiled loader. Waiting for filesystem publication keeps ordinary APIs with later boot prerequisites. Moving native services earlier changes the boot setup and was not tested. P1/P8 require the real bootstrap closure and eventual compiled verifier/JIT; the unchanged stock analysis on a helper-free component supplies no general-loader or performance proof.

## Decision and rule location

[Design Bootstrap/P1/P8](../../docs/design.md) owns handoff and compiled loader dependencies. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns bounded execution and unchanged verifier semantics.

## Notice it early

Trace wrapper allocation/publication calls as well as core verification. Test private admitted-code execution and public descriptor creation separately at each actual boot stage.

## Related lessons

[bootstrap code and loader dependencies](bootstrap-code-and-loader-dependencies.md), [jit return thunk closure](jit-return-thunk-closure.md), [early boot timing resolution](../../docs/dev/lessons/early-boot-timing-resolution.md).
