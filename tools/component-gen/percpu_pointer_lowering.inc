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

// Materialized accesses can invalidate old memory(none)/argmem-only summaries.
// Widen effects on changed functions and their direct callers, including call sites.
void invalidate_percpu_memory_summaries(LLVMModuleRef module,
    std::unordered_set<LLVMValueRef> affected) {
  std::vector<unsigned> kinds;
  for (const std::string key : {"memory", "readnone", "readonly", "writeonly",
       "argmemonly", "inaccessiblememonly", "inaccessiblemem_or_argmemonly"}) {
    unsigned kind = LLVMGetEnumAttributeKindForName(key.c_str(), key.size());
    if (kind) kinds.push_back(kind);
  }
  bool changed;
  do {
    changed = false;
    for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
         function = LLVMGetNextFunction(function)) {
      for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
           block = LLVMGetNextBasicBlock(block)) {
        for (LLVMValueRef call = LLVMGetFirstInstruction(block); call;
             call = LLVMGetNextInstruction(call)) {
          if (!LLVMIsACallInst(call) || !affected.count(LLVMGetCalledValue(call))) continue;
          for (unsigned kind : kinds) LLVMRemoveCallSiteEnumAttribute(call, ~0U, kind);
          changed |= affected.insert(function).second;
        }
      }
    }
  } while (changed);
  for (LLVMValueRef function : affected)
    for (unsigned kind : kinds) LLVMRemoveEnumAttributeAtIndex(function, ~0U, kind);
}

std::vector<PerCpuPointerRoot> lower_percpu_pointer_accesses(
    LLVMContextRef context, LLVMModuleRef module) {
  std::vector<PerCpuPointerRoot> roots;
  std::unordered_set<LLVMValueRef> affected;
  LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
  const char key[] = "ebpfos.percpu.pointer.read";
  const char store_key[] = "ebpfos.percpu.pointer.write";
  for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
       function = LLVMGetNextFunction(function)) {
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
         block = LLVMGetNextBasicBlock(block)) {
      for (LLVMValueRef call = LLVMGetFirstInstruction(block), next; call;
           call = next) {
        next = LLVMGetNextInstruction(call);
        if (!LLVMIsACallInst(call)) continue;
        LLVMValueRef callee = LLVMGetCalledValue(call);
        if (!LLVMIsAFunction(callee)) continue;
        LLVMAttributeRef attribute = LLVMGetStringAttributeAtIndex(
            callee, ~0U, key, sizeof(key) - 1);
        LLVMAttributeRef store_attribute = LLVMGetStringAttributeAtIndex(
            callee, ~0U, store_key, sizeof(store_key) - 1);
        if (attribute && store_attribute) fail("ambiguous per-CPU memory operation");
        const bool is_store = store_attribute != nullptr;
        if (is_store) attribute = store_attribute;
        if (!attribute) continue;
        if (LLVMGetNumArgOperands(call) != (is_store ? 2U : 1U))
          fail("per-CPU source memory arity is invalid");
        LLVMValueRef stored_pointer = nullptr;
        if (is_store) {
          if (LLVMGetTypeKind(LLVMTypeOf(call)) != 0) continue;
          LLVMValueRef bits = LLVMGetArgOperand(call, 1);
          if (LLVMGetTypeKind(LLVMTypeOf(bits)) != 8 ||
              LLVMGetIntTypeWidth(LLVMTypeOf(bits)) != 64 ||
              !(LLVMIsAPtrToIntInst(bits) ||
                (LLVMIsAConstantExpr(bits) && LLVMGetConstOpcode(bits) == 39 /* LLVMPtrToInt */)))
            continue;
          stored_pointer = LLVMGetOperand(bits, 0);
          if (LLVMGetTypeKind(LLVMTypeOf(stored_pointer)) != 12 ||
              LLVMGetPointerAddressSpace(LLVMTypeOf(stored_pointer))) continue;
        } else if (LLVMGetTypeKind(LLVMTypeOf(call)) != 8 ||
                   LLVMGetIntTypeWidth(LLVMTypeOf(call)) != 64) continue;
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
        if (is_store) {
          LLVMValueRef store = LLVMBuildStore(builder, stored_pointer, root);
          LLVMSetAlignment(store, alignment);
          LLVMSetVolatile(store, mode == "volatile");
        } else {
          LLVMValueRef load = LLVMBuildLoad2(builder, type, root, "ebpfos.percpu.pointer");
          LLVMSetAlignment(load, alignment);
          LLVMSetVolatile(load, mode == "volatile");
          // Preserve integer consumers without fabricating loaded bits.
          LLVMValueRef integer = LLVMBuildPtrToInt(builder, load, LLVMTypeOf(call),
                                                  "ebpfos.percpu.pointer.bits");
          LLVMReplaceAllUsesWith(call, integer);
        }
        affected.insert(function);
        LLVMInstructionEraseFromParent(call);
      }
    }
  }
  LLVMDisposeBuilder(builder);
  invalidate_percpu_memory_summaries(module, std::move(affected));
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
