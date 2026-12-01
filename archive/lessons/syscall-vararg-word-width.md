# A narrow variadic zero became a huge mmap offset

The native syscall wrapper is variadic. Its caller must supply the complete machine-word representation of each syscall argument; a narrow integer literal on the stack can leave upper bytes unspecified.

## Evidence

The October17 [task-agent ABI diagnostic](../experiments/eval/agent-evolution/task-agent/abi-width-analysis.md) first passes native profiling, then admits six real original/proposal bodies and selects the original view before a userspace SIGBUS. Two diagnostic boots reproduce it. The fault occurs at the expected mapped address on unit0; a32KiB memfd is mapped with actual offset`0x7ffc00000000`. Native disassembly shows both mmap calls writing only32 bits of the stacked sixth argument, despite intending offset zero.

The fixed-prototype [native mmap helper](../../experiments/eval/native_mmap_call.h) supplies unsigned-long scalar arguments and a full descriptor word. Corrected disassembly writes64 bits; native profiling and the first full compiled run pass with byte-identical BPF objects. The [CSV cutoff](../experiments/eval/agent-evolution/task-agent/abi-width.csv) retains every diagnostic. Raw:`results/wk-task-agent-20261017T100419Z/`;failed binaries/source, mapping dump and both actual disassemblies remain compressed. Final repeated-order agent results are separate evidence.

## Interpretation

An anonymous or generously sized backing object can hide this caller bug; different caller stack contents can expose it only after a version selection without making that selection the cause. mmap success alone does not establish the backing extent or intended syscall inputs. Do not change verifier semantics or compiled kernel code to compensate for an incorrectly represented userspace argument.

This is a native diagnostic-caller ABI defect, distinct from logical source argument lowering or BPF argument-packet lifetimes. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution claims; the helper removes the observed representation error without a new product gate or runtime branch.

The October19 [mutable-file trial](../../experiments/rt-live/file-trial-20261019-01-analysis.md) repeats the word-width trap in register arguments: `int -1` for a64-bit ftruncate length or fallocate offset generated `mov edx,0xffffffff` / `mov ecx,0xffffffff`, hence positive4294967295. Native and compiled guests both fail two checks per transaction; the native launcher stops after its first phase. Explicit signed-long operands generate full-width RDX/RCX setup and restore the intended EINVAL checks. The failed pair, corrected disassembly and all intermediate attempts remain recorded; no kernel/verifier change compensates for the fixture ABI defect. Raw:`results/rt-file-trial-20261019-01/observed/`;[setup CSV](../experiments/rt-live/file-trial-20261019-01-data/native-argument-width.csv).
