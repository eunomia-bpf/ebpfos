# Runtime object roots (v59)

Full source image, portal and compiler request generation passed. Focused suite:
52 tests passed. LLVM emitted both declarations in llvm-runtime-object-roots.json.

The real four-vCPU KVM compiler accepted the prior offset-56 read at trace
142406 with map value size 4096. It failed at trace 627, writing through the
scalar value loaded from the preemption-count pointer slot, after 423 processed
instructions. No artifact or BusyBox success. See sibling
upstream-jit-busybox-compiler-20260908-runtime-object-roots-v59 for raw output,
command, exact identities, manifest and failure status.

Object roots bind to owned rw runtime segments, not scalar conversions. The
existing native runtime cannot yet publish object-specific admitted roots and
now rejects them rather than resolving them incorrectly to the whole arena.
The compiler diagnostic uses the historical v32 runtime layout and existing
pinned compiler kernel. It is not the final fresh workload gate.

Owning instruction roots audited (symlinks resolved): AGENTS.md,
docs/implementation.md, .agents/skills/ebpfos-milestone-delivery/SKILL.md,
/workspaces/.agent-state/ebpfos-supervisor/launch-prompt.txt. No remaining
mandatory-local-model or dirty-tree stop found there; no instruction repair
was needed in this step. No competing implementation worker was active.

Pass build: clang++ -std=c++17 tools/component-gen/ebpfos_pointer_provenance_pass.cpp
$(llvm-config --cxxflags --ldflags) -l:libLLVM.so.18.1
-o .build/selfhost-successor-tools/ebpfos-pointer-provenance-v59
