# An IRQ stub used a header-local trap marker after it was undefined

An assembly header can define a marker while emitting its own entry stubs, then undefine it before returning to the including file. Reusing that name afterward leaves an assembler macro's vector expression without its intended numeric value. This is a build-input scope problem, before verifier admission or interrupt execution. [Introduction](https://github.com/eunomia-bpf/ebpfos-linux/commit/d8ce0e1fc2115f43ec6a3e95597ba68f223ae829), [repair](https://github.com/eunomia-bpf/ebpfos-linux/commit/f12a42915afc14e393f5f8efa0327e31d865fb76).

## What happened

On 2026-08-24 kernel [d8ce0e1f](https://github.com/eunomia-bpf/ebpfos-linux/commit/d8ce0e1fc2115f43ec6a3e95597ba68f223ae829) added `idtentry_irq X86_TRAP_OTHER ebpfos_runtime_irq_vector` under CONFIG_EBPFOS_RUNTIME_ROOT immediately after including asm/idtentry.h. The [whole historical header](https://github.com/eunomia-bpf/ebpfos-linux/blob/f12a42915afc14e393f5f8efa0327e31d865fb76/arch/x86/include/asm/idtentry.h) defines X86_TRAP_OTHER as 0xFFFF for its declarations and undefines it at the end. The [assembly macro definitions](https://github.com/eunomia-bpf/ebpfos-linux/blob/f12a42915afc14e393f5f8efa0327e31d865fb76/arch/x86/entry/entry_64.S) pass the vector through idtentry_irq to idtentry, which compares it with the breakpoint vector.

On September 23 [f12a4291](https://github.com/eunomia-bpf/ebpfos-linux/commit/f12a42915afc14e393f5f8efa0327e31d865fb76) replaced that post-include name with the same literal 0xFFFF and explained the undefinition. Parent [6b955bec](https://github.com/eunomia-bpf/ebpfos/commit/6b955becc644d44df178094f7426e407d1fa1f76) pins the repair. The patch records a source correction, without original assembler stderr, a new build result or a guest IRQ result. The separate October 1 [unavailable IRQ symbol](optional-substrate-link-dependencies.md) remains a link failure with an undiagnosed internal dependency; this earlier macro correction does not establish its cause or repair.

## Root cause

The added entry treated a private preprocessor definition as an exported header interface. Inference from the include order and explicit undefinition: the old post-include invocation retained the symbolic token where the assembler's conditional expected the marker's value. The header comment explains that 0xFFFF avoids special trap-vector handling; it is a construction marker, not the hardware IRQ number pushed by the vector stub. No exact historical assembler diagnostic is inferred. [Header definition and lifetime](https://github.com/eunomia-bpf/ebpfos-linux/blob/f12a42915afc14e393f5f8efa0327e31d865fb76/arch/x86/include/asm/idtentry.h), [macro and repaired invocation](https://github.com/eunomia-bpf/ebpfos-linux/blob/f12a42915afc14e393f5f8efa0327e31d865fb76/arch/x86/entry/entry_64.S).

## Options and trade-offs

Using the documented literal is a small local repair and retains the existing entry macro's value, with a duplicated constant to maintain. A separately named shared constant would make the interface explicit but requires header work. Adding the declaration inside the header's existing scope could use the marker directly, but must preserve its C-declaration and assembly-emission roles. Removing the undefinition expands a private name's scope for every includer; choosing an arbitrary real trap vector could select special entry behavior. These are source-interface choices, with no measured performance difference or stock-verifier effect. Today's compiler must preserve configured instruction and interrupt-entry semantics under [Compilation and Execution](../../docs/design.md#compilation); this historical multi-instruction native runtime entry is not permission to retain it as a KOperation. [Exact repair](https://github.com/eunomia-bpf/ebpfos-linux/commit/f12a42915afc14e393f5f8efa0327e31d865fb76), [current architecture](../../docs/design.md#execution).

## Decision and rule location

The historical implementation chose the same numeric marker with an explanatory comment. That source defect is repaired; a fresh execution witness is unreported, and complete compiled Linux IRQ behavior remains **open**. [Design P1/P7/P8](../../docs/design.md#required-properties) owns instruction lifting, real context and hardware entry; [AGENTS.md](../../AGENTS.md#safety-invariant) owns honest build and execution scope. No additional gate or repository rule is needed. [Pinned repair](https://github.com/eunomia-bpf/ebpfos/commit/6b955becc644d44df178094f7426e407d1fa1f76).

## Notice it early

Inspect the preprocessed assembly at the failing invocation and follow each macro argument through the assembler's conditionals. Check definitions after the include, including trailing undefinitions, rather than only locating a definition somewhere in the header. Build the object with the intended configuration before interpreting a later missing-symbol or guest failure as the same problem. These are proposed diagnostics; this history audit executed none. [Actual include and macro consumer](https://github.com/eunomia-bpf/ebpfos-linux/blob/f12a42915afc14e393f5f8efa0327e31d865fb76/arch/x86/entry/entry_64.S).

## BTF flag macro recurrence, 2026-10-12

The declared native-set host build reached the native linker and failed with
`undefined symbol: KF_TRUSTED_ARGS`; evidence is
`results/sc-native-set-20261012/image-build-first-log.gz`. `BTF_ID_FLAGS` stringifies
its flags into assembly, so an undefined preprocessor token can survive C
compilation as a symbol relocation. This pinned kernel no longer defines that
flag: `check_kfunc_args` requires referenced or trusted `KF_ARG_PTR_TO_BTF_ID`
arguments independently. The list therefore uses `0` for the zone and printk
entries and retains the defined `KF_SLEEPABLE` flag for user copy. This fixes
the registration spelling and removes no supported verifier check. Inspect the
actual header and verifier before borrowing a historical flag name; a C
syntax check alone cannot validate an assembly-stringified flag. The failed
host build establishes no guest execution or admission result.
