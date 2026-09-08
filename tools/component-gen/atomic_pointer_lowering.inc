// Exact source atomics expose reference updates without asserting object lifetime.
extern "C" {
LLVMAttributeRef LLVMCreateStringAttribute(LLVMContextRef, const char *, unsigned, const char *, unsigned);
LLVMValueRef LLVMBuildAtomicRMW(LLVMBuilderRef, unsigned, LLVMValueRef, LLVMValueRef, unsigned, int);
LLVMValueRef LLVMBuildAtomicCmpXchg(LLVMBuilderRef, LLVMValueRef, LLVMValueRef, LLVMValueRef, unsigned, unsigned, int);
LLVMValueRef LLVMBuildZExt(LLVMBuilderRef, LLVMValueRef, LLVMTypeRef, const char *);
LLVMValueRef LLVMBuildExtractValue(LLVMBuilderRef, LLVMValueRef, unsigned, const char *);
int LLVMIsPackedStruct(LLVMTypeRef);
}

unsigned atomic_source_alignment(LLVMModuleRef module, LLVMValueRef function,
                                LLVMValueRef pointer, unsigned depth = 0) {
  if (depth > 16) return 0;
  unsigned kind = LLVMGetEnumAttributeKindForName("align", 5);
  LLVMAttributeRef attr = nullptr;
  for (unsigned i = 0; i < LLVMCountParams(function); ++i)
    if (LLVMGetParam(function, i) == pointer)
      attr = LLVMGetEnumAttributeAtIndex(function, i + 1, kind);
  if (LLVMIsACallInst(pointer)) {
    attr = LLVMGetCallSiteEnumAttribute(pointer, 0, kind);
    LLVMValueRef callee = LLVMGetCalledValue(pointer);
    if (!attr && LLVMIsAFunction(callee)) attr = LLVMGetEnumAttributeAtIndex(callee, 0, kind);
  }
  if (attr) return static_cast<unsigned>(LLVMGetEnumAttributeValue(attr));
  if (LLVMIsAAllocaInst(pointer)) return alloca_slice_alignment(module, pointer, 0);
  if (LLVMIsAGlobalVariable(pointer)) return LLVMGetAlignment(pointer);
  uint64_t offset = 0;
  if (constant_gep_byte_offset(module, pointer, offset)) {
    unsigned alignment = atomic_source_alignment(module, function, LLVMGetOperand(pointer, 0), depth + 1);
    while (alignment && offset % alignment) alignment >>= 1;
    return alignment;
  }
  return 0;
}

// Constant offsets preserve alignment modulo their difference. This establishes
// alignment only, never pointee identity, extent, or write authority.
bool atomic_constant_base(LLVMModuleRef module, LLVMValueRef &pointer,
                          uint64_t &offset) {
  offset = 0;
  for (unsigned depth = 0; LLVMIsAGetElementPtrInst(pointer); ++depth) {
    uint64_t displacement = 0;
    if (depth == 16 || !constant_gep_byte_offset(module, pointer, displacement) ||
        !checked_stack_local_offset_add(offset, displacement, offset)) return false;
    pointer = LLVMGetOperand(pointer, 0);
  }
  return true;
}

// Follow only unique predecessor chains: every inspected access dominates call.
unsigned atomic_dominating_alignment(LLVMModuleRef module, LLVMValueRef function, LLVMValueRef call,
                                     LLVMValueRef pointer) {
  unsigned alignment = 0;
  LLVMBasicBlockRef block = LLVMGetInstructionParent(call);
  LLVMValueRef stop = call;
  std::unordered_set<LLVMBasicBlockRef> seen;
  while (block && seen.insert(block).second) {
    for (LLVMValueRef inst = LLVMGetFirstInstruction(block); inst && inst != stop;
         inst = LLVMGetNextInstruction(inst)) {
      LLVMValueRef address = LLVMIsALoadInst(inst) ? LLVMGetOperand(inst, 0) :
                             LLVMIsAStoreInst(inst) ? LLVMGetOperand(inst, 1) : nullptr;
      if (!address) continue;
      unsigned observed = LLVMGetAlignment(inst);
      if (address != pointer) {
        LLVMValueRef source_base = address, target_base = pointer;
        uint64_t source_offset = 0, target_offset = 0;
        if (!atomic_constant_base(module, source_base, source_offset) ||
            !atomic_constant_base(module, target_base, target_offset) ||
            source_base != target_base) continue;
        uint64_t difference = source_offset >= target_offset ?
            source_offset - target_offset : target_offset - source_offset;
        while (observed && difference % observed) observed >>= 1;
      }
      alignment = std::max(alignment, observed);
    }
    LLVMBasicBlockRef predecessor = nullptr;
    for (LLVMBasicBlockRef candidate = LLVMGetFirstBasicBlock(function); candidate;
         candidate = LLVMGetNextBasicBlock(candidate)) {
      LLVMValueRef term = LLVMGetBasicBlockTerminator(candidate);
      for (unsigned i = 0; term && i < LLVMGetNumSuccessors(term); ++i)
        if (LLVMGetSuccessor(term, i) == block) {
          if (predecessor && predecessor != candidate) return alignment;
          predecessor = candidate;
        }
    }
    block = predecessor;
    stop = nullptr;
  }
  return alignment;
}

unsigned lower_source_atomics(LLVMContextRef context, LLVMModuleRef module) {
  unsigned count = 0;
  std::unordered_set<LLVMValueRef> affected, lowered_callees;
  LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
  for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
       function = LLVMGetNextFunction(function))
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block;
         block = LLVMGetNextBasicBlock(block))
      for (LLVMValueRef call = LLVMGetFirstInstruction(block), next; call; call = next) {
        next = LLVMGetNextInstruction(call);
        if (!LLVMIsACallInst(call)) continue;
        LLVMValueRef callee = LLVMGetCalledValue(call);
        if (!LLVMIsAFunction(callee)) continue;
        LLVMAttributeRef attr = LLVMGetStringAttributeAtIndex(callee, ~0U, "ebpfos.source.atomic", 20);
        if (!attr) continue;
        unsigned length = 0;
        const char *value = LLVMGetStringAttributeValue(attr, &length);
        std::string mode(value, length);
        bool compare = mode == "cmpxchg64";
        if (mode != "add64" && mode != "subzero64" && mode != "xadd32" && mode != "add32" && mode != "sub32" &&
            mode != "subzero32" && mode != "addnegative32" && !compare)
          fail("unknown source atomic contract");
        unsigned bits = mode == "xadd32" || mode == "add32" || mode == "sub32" ||
                        mode == "subzero32" || mode == "addnegative32" ? 32 : 64;
        bool no_result = mode == "add64" || mode == "add32" || mode == "sub32";
        bool subtract = mode == "subzero64" || mode == "subzero32" || mode == "sub32";
        unsigned arity = compare ? 5 : 3;
        unsigned first = compare ? 1 : 0;
        LLVMTypeRef ft = LLVMGlobalGetValueType(callee);
        if (LLVMGetNumArgOperands(call) != arity || LLVMCountParamTypes(ft) != arity ||
            LLVMIsFunctionVarArg(ft) || LLVMGetFunctionCallConv(callee) || LLVMGetInstructionCallConv(call)) continue;
        LLVMTypeRef parameters[5] = {};
        LLVMGetParamTypes(ft, parameters);
        bool mismatch = LLVMTypeOf(call) != LLVMGetReturnType(ft);
        for (unsigned i = 0; i < arity; ++i)
          mismatch |= parameters[i] != LLVMTypeOf(LLVMGetArgOperand(call, i));
        if (mismatch) continue;
        LLVMValueRef pointer = LLVMGetArgOperand(call, first), operand = LLVMGetArgOperand(call, first + 1);
        if (pointer != LLVMGetArgOperand(call, first + 2) || LLVMGetTypeKind(LLVMTypeOf(pointer)) != 12 ||
            LLVMGetPointerAddressSpace(LLVMTypeOf(pointer)) || LLVMGetTypeKind(LLVMTypeOf(operand)) != 8 ||
            LLVMGetIntTypeWidth(LLVMTypeOf(operand)) != bits) continue;
        LLVMTypeRef result_type = LLVMTypeOf(call);
        unsigned result_kind = LLVMGetTypeKind(result_type);
        LLVMValueRef output = compare ? LLVMGetArgOperand(call, 0) : nullptr;
        LLVMTypeRef aggregate = nullptr;
        if (compare) {
          if (LLVMTypeOf(LLVMGetArgOperand(call, 4)) != LLVMTypeOf(operand) || result_kind != 0 ||
              !LLVMIsAAllocaInst(output) || LLVMGetPointerAddressSpace(LLVMTypeOf(output))) continue;
          aggregate = LLVMGetAllocatedType(output);
          if (LLVMGetTypeKind(aggregate) != 10 || LLVMIsPackedStruct(aggregate) || LLVMCountStructElementTypes(aggregate) != 2 ||
              LLVMStructGetTypeAtIndex(aggregate, 0) != LLVMInt8TypeInContext(context) ||
              LLVMStructGetTypeAtIndex(aggregate, 1) != LLVMTypeOf(operand) ||
              LLVMOffsetOfElement(LLVMGetModuleDataLayout(module), aggregate, 1) != 8 ||
              LLVMABISizeOfType(LLVMGetModuleDataLayout(module), aggregate) != 16 ||
              atomic_source_alignment(module, function, output) < 8) continue;
        } else if (no_result ? result_kind != 0 :
                   result_kind != 8 || LLVMGetIntTypeWidth(result_type) != (mode == "xadd32" ? 32U : 8U)) continue;
        unsigned alignment = std::max(callsite_argument_alignment(call, first),
            atomic_source_alignment(module, function, pointer));
        alignment = std::max(alignment, atomic_dominating_alignment(module, function, call, pointer));
        if (alignment < bits / 8) continue;
        LLVMPositionBuilderBefore(builder, call);
        LLVMValueRef atomic = nullptr, replacement = nullptr;
        if (compare) {
          atomic = LLVMBuildAtomicCmpXchg(builder, pointer, LLVMGetArgOperand(call, 4), operand, 7, 7, 0);
          LLVMValueRef old = LLVMBuildExtractValue(builder, atomic, 0, "ebpfos.atomic.old");
          LLVMValueRef success = LLVMBuildExtractValue(builder, atomic, 1, "ebpfos.atomic.success");
          LLVMValueRef flag = LLVMBuildZExt(builder, success, LLVMInt8TypeInContext(context), "ebpfos.atomic.flag");
          LLVMValueRef indices[] = {LLVMConstInt(LLVMInt32TypeInContext(context), 0, 0), LLVMConstInt(LLVMInt32TypeInContext(context), 0, 0)};
          LLVMValueRef flag_slot = LLVMBuildGEP2(builder, aggregate, output, indices, 2, "ebpfos.atomic.flag.slot");
          LLVMValueRef flag_store = LLVMBuildStore(builder, flag, flag_slot);
          LLVMSetAlignment(flag_store, 1);
          indices[1] = LLVMConstInt(LLVMInt32TypeInContext(context), 1, 0);
          LLVMValueRef old_slot = LLVMBuildGEP2(builder, aggregate, output, indices, 2, "ebpfos.atomic.old.slot");
          LLVMValueRef old_store = LLVMBuildStore(builder, old, old_slot);
          LLVMSetAlignment(old_store, 8);
        } else {
          atomic = LLVMBuildAtomicRMW(builder, subtract ? 2 : 1, pointer, operand, 7, 0);
          if (mode == "xadd32") replacement = atomic;
          if (mode == "subzero64" || mode == "subzero32" || mode == "addnegative32") {
            LLVMValueRef result = subtract ?
                LLVMBuildSub(builder, atomic, operand, "ebpfos.atomic.new") :
                LLVMBuildAdd(builder, atomic, operand, "ebpfos.atomic.new");
            LLVMValueRef zero = LLVMBuildICmp(builder, mode == "addnegative32" ? 40 /* LLVMIntSLT */ : 32, result, LLVMConstInt(LLVMTypeOf(operand), 0, 0), "ebpfos.atomic.zero");
            replacement = LLVMBuildZExt(builder, zero, result_type, "ebpfos.atomic.flag");
          }
        }
        LLVMSetAlignment(atomic, alignment);
        LLVMSetVolatile(atomic, 1);
        if (replacement) LLVMReplaceAllUsesWith(call, replacement);
        LLVMInstructionEraseFromParent(call);
        lowered_callees.insert(callee);
        affected.insert(function);
        ++count;
      }
  for (LLVMValueRef callee : lowered_callees)
    if (!LLVMGetFirstUse(callee)) {
      const char marker[] = "ebpfos.source.atomic.fully-lowered";
      LLVMAddAttributeAtIndex(callee, ~0U,
          LLVMCreateStringAttribute(context, marker, sizeof(marker) - 1, "1", 1));
    }
  LLVMDisposeBuilder(builder);
  invalidate_percpu_memory_summaries(module, std::move(affected));
  return count;
}
