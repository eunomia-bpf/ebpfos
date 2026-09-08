// Source storage identity is distinct from authority over the loaded pointee.
// The root names CPU-specialized storage that the packager binds explicitly.
// The production pipeline only inlines/verifies after this transform and
// disables LLVM optimization at codegen. Before enabling alias-based passes,
// represent aliases between this root and every original access to that CPU
// storage; distinct GlobalValues alone cannot express the runtime relationship.
struct PerCpuPointerRoot {
  LLVMValueRef source;
  LLVMValueRef root;
  unsigned alignment;
};

std::vector<PerCpuPointerRoot> lower_percpu_pointer_reads(
    LLVMContextRef context, LLVMModuleRef module) {
  std::vector<PerCpuPointerRoot> roots;
  LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
  const char key[] = "ebpfos.percpu.pointer.read";
  for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
       function = LLVMGetNextFunction(function)) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
         block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef call = LLVMGetFirstInstruction(block), next; call;
           call = next) {
        next = LLVMGetNextInstruction(call);
        if (!LLVMIsACallInst(call) || LLVMGetNumArgOperands(call) != 1)
          continue;
        LLVMValueRef callee = LLVMGetCalledValue(call);
        if (!LLVMIsAFunction(callee)) continue;
        LLVMAttributeRef attribute = LLVMGetStringAttributeAtIndex(
            callee, ~0U, key, sizeof(key) - 1);
        if (!attribute) continue;
        unsigned length = 0;
        const char *value = LLVMGetStringAttributeValue(attribute, &length);
        const std::string mode(value, length);
        if (mode != "ordinary" && mode != "volatile")
          fail("per-CPU source load annotation is invalid");
        LLVMValueRef source = LLVMGetArgOperand(call, 0);
        if (!LLVMIsAGlobalVariable(source) || LLVMIsGlobalConstant(source) ||
            LLVMGetPointerAddressSpace(LLVMTypeOf(source))) continue;
        LLVMTypeRef type = LLVMGlobalGetValueType(source);
        const char *raw_section = LLVMGetSection(source);
        const std::string section = raw_section ? raw_section : "";
        if (LLVMGetTypeKind(type) != 12 || LLVMGetPointerAddressSpace(type) ||
            LLVMGetTypeKind(LLVMTypeOf(call)) != 8 ||
            LLVMGetIntTypeWidth(LLVMTypeOf(call)) != 64 ||
            section.rfind(".data..percpu", 0) != 0 ||
            LLVMABIAlignmentOfType(LLVMGetModuleDataLayout(module), type) < 8 ||
            LLVMABISizeOfType(LLVMGetModuleDataLayout(module), type) != 8)
          continue;
        unsigned alignment = LLVMGetAlignment(source);
        if (!alignment) alignment = LLVMABIAlignmentOfType(LLVMGetModuleDataLayout(module), type);
        if (alignment < 8) continue;
        LLVMValueRef root = nullptr;
        for (const auto &record : roots)
          if (record.source == source) root = record.root;
        if (!root) {
          const std::string symbol = "__ebpfos_percpu_pointer_root_" + name(source);
          if (LLVMGetNamedGlobal(module, symbol.c_str()))
            fail("per-CPU source root name collides");
          root = LLVMAddGlobal(module, type, symbol.c_str());
          LLVMSetAlignment(root, alignment);
          roots.push_back({source, root, alignment});
        }
        LLVMPositionBuilderBefore(builder, call);
        LLVMValueRef load = LLVMBuildLoad2(builder, type, root, "ebpfos.percpu.pointer");
        LLVMSetAlignment(load, alignment);
        LLVMSetVolatile(load, mode == "volatile");
        // Preserve integer consumers too. No loaded bits are fabricated and no
        // arena cast or pointee/lifetime fact follows from the LLVM pointer type.
        LLVMValueRef integer = LLVMBuildPtrToInt(builder, load, LLVMTypeOf(call),
                                                "ebpfos.percpu.pointer.bits");
        LLVMReplaceAllUsesWith(call, integer);
        LLVMInstructionEraseFromParent(call);
      }
    }
  }
  LLVMDisposeBuilder(builder);
  return roots;
}

void emit_percpu_pointer_roots(std::ostream &out,
    const std::vector<PerCpuPointerRoot> &roots, uint64_t base, uint64_t bytes) {
  out << "  \"percpu_pointer_roots\": [";
  bool first = true;
  for (const auto &record : roots) {
    if (!first) out << ",";
    first = false;
    out << "\n    {\"identity\":\"llvm-percpu-pointer-root:" << escape(name(record.root))
        << "\",\"arena_root_symbol\":\"" << escape(name(record.root))
        << "\",\"percpu_source_symbol\":\"" << escape(name(record.source))
        << "\",\"percpu_source_section\":\"" << escape(LLVMGetSection(record.source))
        << "\",\"minimum_bytes\":8,\"storage_alignment\":" << record.alignment
        << ",\"runtime_virtual_base\":" << base << ",\"runtime_arena_bytes\":" << bytes
        << ",\"mutability\":\"successor-owned-writable-arena\""
        << ",\"object_lifetime\":\"percpu-storage-instance\""
        << ",\"pointer_value_authority\":\"unproved\""
        << ",\"lowering_count_policy\":\"canonical-bpf-relocation-closure\"}";
  }
  out << "\n  ],\n";
}
