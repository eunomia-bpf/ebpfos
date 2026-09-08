// Expose source allocator arguments at their consumers without inventing
// allocation size, object lifetime, or writable pointer authority.
unsigned inline_source_allocator_forwarders(LLVMContextRef context, LLVMModuleRef module) {
  const unsigned noalias = LLVMGetEnumAttributeKindForName("noalias", 7);
  const unsigned noinline = LLVMGetEnumAttributeKindForName("noinline", 8);
  const unsigned alwaysinline = LLVMGetEnumAttributeKindForName("alwaysinline", 12);
  unsigned count = 0;
  for (LLVMValueRef function = LLVMGetFirstFunction(module); function;
       function = LLVMGetNextFunction(function)) {
    LLVMTypeRef type = LLVMGlobalGetValueType(function);
    LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function);
    if (!block || LLVMGetNextBasicBlock(block) || LLVMIsFunctionVarArg(type) ||
        LLVMGetTypeKind(LLVMGetReturnType(type)) != 12 ||
        !LLVMGetEnumAttributeAtIndex(function, 0, noalias) ||
        LLVMGetEnumAttributeAtIndex(function, ~0U, noinline)) continue;
    LLVMValueRef allocation = nullptr;
    bool valid = true;
    for (LLVMValueRef inst = LLVMGetFirstInstruction(block); inst;
         inst = LLVMGetNextInstruction(inst)) {
      if (LLVMIsACallInst(inst)) {
        LLVMValueRef target = LLVMGetCalledValue(inst);
        if (allocation || !LLVMIsAFunction(target) || target == function ||
            LLVMTypeOf(inst) != LLVMGetReturnType(type)) { valid = false; break; }
        allocation = inst;
      } else if (LLVMIsAReturnInst(inst)) {
        if (!allocation || LLVMGetNumOperands(inst) != 1 ||
            LLVMGetOperand(inst, 0) != allocation) valid = false;
      } else if (LLVMIsALoadInst(inst)) {
        if (allocation || LLVMGetVolatile(inst) || LLVMGetOrdering(inst)) valid = false;
      } else if (LLVMIsAGetElementPtrInst(inst) ||
                 LLVMGetInstructionOpcode(inst) == 31 /* LLVMZExt */) {
        if (allocation) valid = false;
      } else valid = false;
      if (!valid) break;
    }
    if (!valid || !allocation) continue;
    for (LLVMUseRef use = LLVMGetFirstUse(function); use; use = LLVMGetNextUse(use)) {
      LLVMValueRef call = LLVMGetUser(use);
      if (!LLVMIsACallInst(call) || LLVMGetCalledValue(call) != function ||
          LLVMGetCallSiteEnumAttribute(call, ~0U, noinline)) continue;
      LLVMAddCallSiteAttribute(call, ~0U,
          LLVMCreateEnumAttribute(context, alwaysinline, 0));
      ++count;
    }
  }
  return count;
}
