# Compiling the script handler did not register it for exec

A binary-format implementation present in compiled code is unavailable to exec until its initialization installs it in Linux's handler list. The successor launch adapter registered ELF only, even after its declared init workload became a shebang script. [September 20 repair](https://github.com/eunomia-bpf/ebpfos/commit/32e4b9720d9114569b12b582e4c9f2b52a2c28d3).

## What happened

On 2026-09-20 [32e4b972](https://github.com/eunomia-bpf/ebpfos/commit/32e4b9720d9114569b12b582e4c9f2b52a2c28d3) found that the adapter called `init_elf_binfmt()` but omitted `init_script_binfmt()`. Its full body reports that both functions already existed as compiled BPF; the missing dependency was the registration call. The [whole adapter](https://github.com/eunomia-bpf/ebpfos/blob/32e4b9720d9114569b12b582e4c9f2b52a2c28d3/tools/component-gen/target-successor-linux-console-adapter.ll) adds script initialization after successful ELF initialization and returns either registration error before launch. The changed host test requires both declarations and calls; the commit reports LLVM 18 assembly, passing host checks and a failing reverted-call assertion. It identifies no raw run or new KVM script launch and requires regeneration of the changed load image.

The pinned [whole script loader](https://github.com/eunomia-bpf/ebpfos-linux/blob/090ec7f361f9aa7ff320b414fd2521c7af5c3355/fs/binfmt_script.c) registers `script_format` from a core initcall. The inspected `search_binary_handler()` in [Linux exec](https://github.com/eunomia-bpf/ebpfos-linux/blob/090ec7f361f9aa7ff320b414fd2521c7af5c3355/fs/exec.c) traverses the registered list and returns `-ENOEXEC` when none accepts the image. **Source inference:** merely retaining the script loader cannot make `/etc/init.d/rcS` executable through that list. This is an explicit error path, not evidence of an observed silent guest failure. The earlier [fixture correction](init-oracle-ran-a-different-command.md) tested direct script execution under the host kernel, whose initialization did not validate the successor list.

## Root cause

Inference from the [adapter before/after](https://github.com/eunomia-bpf/ebpfos/commit/32e4b9720d9114569b12b582e4c9f2b52a2c28d3): compilation closure was treated as enough to provide boot state. The launch path manually sequenced some Linux initialization and omitted the script loader's installation effect. Presence, registration and execution are separate obligations.

## Options and trade-offs

Calling the actual registration function repairs the missing source effect with little adapter work and adds its compiled dependencies. Executing the shell explicitly avoids script loading but changes the declared exec path and tests less. Deriving and compiling the configured Linux initialization sequence costs more compiler/boot work and preserves all relevant registrations automatically, fitting today's unmodified-source design. None of the host assertions supplies stock admission, actual script execution or a speed result. The verifier must still check the linked initialization and exec code. [Historical repair](https://github.com/eunomia-bpf/ebpfos/commit/32e4b9720d9114569b12b582e4c9f2b52a2c28d3), [Design Compilation, Bootstrap and P4](../../docs/design.md).

## Decision and rule location

The historical adapter added script registration with error propagation. That source omission is repaired; a compiled script-launch witness remains **open** in this evidence. [Design Bootstrap](../../docs/design.md) now requires the complete compiled kernel and runtime, and [AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence) owns real KVM claims. The hand-built donor adapter and its Python checks are historical evidence, not today's product implementation. [Contemporary donor design](https://github.com/eunomia-bpf/ebpfos/blob/32e4b9720d9114569b12b582e4c9f2b52a2c28d3/docs/design.md).

## Notice it early

Follow each declared executable format into the source registration and its boot call, then test the actual declared executable. Compare a retained but unregistered handler with a registered one; require the error path to stay visible. These proposed controls extend the historical call-presence assertion without claiming it proves initialization or execution. [Actual source control](https://github.com/eunomia-bpf/ebpfos/commit/32e4b9720d9114569b12b582e4c9f2b52a2c28d3).
