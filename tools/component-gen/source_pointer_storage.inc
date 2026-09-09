#pragma once
// Closed source storage domains. This proves stable global object lifetime only;
// allocator returns and exposed storage remain unproved, never arena-retagged.
extern "C" int LLVMIsExternallyInitialized(LLVMValueRef);
extern "C" const char *LLVMGetModuleInlineAsm(LLVMModuleRef, size_t *);
extern "C" LLVMValueRef LLVMIsAInlineAsm(LLVMValueRef);
extern "C" unsigned LLVMGetLinkage(LLVMValueRef);
extern "C" LLVMValueRef LLVMIsAArgument(LLVMValueRef);
extern "C" LLVMValueRef LLVMGetParamParent(LLVMValueRef);
extern "C" unsigned LLVMGetNumOperandBundles(LLVMValueRef);
struct SourceStoredPointer {
  LLVMValueRef storage = nullptr;
  uint64_t offset = 0;
  std::vector<LLVMValueRef> origins;
  std::vector<LLVMValueRef> loads;
  std::vector<LLVMValueRef> establishing_stores;
};
namespace source_pointer_storage {
static bool local(LLVMValueRef value) {
  const unsigned linkage = LLVMGetLinkage(value);
  return linkage == 8 || linkage == 9; // LLVMInternalLinkage / LLVMPrivateLinkage
}
static void add(std::vector<LLVMValueRef> &values, LLVMValueRef value) {
  if (std::find(values.begin(), values.end(), value) == values.end()) values.push_back(value);
}
static bool pointer_storage_type(LLVMTypeRef type) {
  if (LLVMGetTypeKind(type) == 12) return !LLVMGetPointerAddressSpace(type);
  if (LLVMGetTypeKind(type) == 11) return pointer_storage_type(LLVMGetElementType(type));
  if (LLVMGetTypeKind(type) == 10)
    for (unsigned i = 0; i < LLVMCountStructElementTypes(type); ++i)
      if (pointer_storage_type(LLVMStructGetTypeAtIndex(type, i))) return true;
  return false;
}
// A shared read wrapper observes its actual argument, not every slot passed at
// other call sites. Keep the call (and thus load volatility/alignment/ordering)
// intact; only expose this exact body's storage effect to the closure analysis.
static bool exact_pointer_read(LLVMValueRef call, LLVMValueRef address,
                               LLVMTypeRef stored_type) {
  LLVMValueRef function = LLVMGetCalledValue(call);
  if (LLVMGetNumOperandBundles(call) || !LLVMIsAFunction(function) || !local(function) ||
      LLVMCountParams(function) != 1 || LLVMGetNumArgOperands(call) != 1 ||
      LLVMGetArgOperand(call, 0) != address || LLVMTypeOf(call) != stored_type)
    return false;
  LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function);
  if (!block || LLVMGetNextBasicBlock(block)) return false;
  LLVMValueRef load = LLVMGetFirstInstruction(block);
  if (!load || !LLVMIsALoadInst(load) || LLVMTypeOf(load) != stored_type ||
      LLVMGetOperand(load, 0) != LLVMGetParam(function, 0)) return false;
  LLVMValueRef ret = LLVMGetNextInstruction(load);
  return ret && LLVMIsAReturnInst(ret) && LLVMGetNumOperands(ret) == 1 &&
         LLVMGetOperand(ret, 0) == load && !LLVMGetNextInstruction(ret);
}
// Require an executed source write before observation. Frozen runtime bytes may
// legitimately differ from the ELF initializer, which therefore is not admission
// evidence for an initial live load. Joins/loops without a unique chain reject.
static bool established_before(LLVMValueRef observation,
                               const std::vector<LLVMValueRef> &stores) {
  LLVMBasicBlockRef block = LLVMGetInstructionParent(observation);
  LLVMValueRef function = LLVMGetBasicBlockParent(block);
  std::vector<LLVMBasicBlockRef> seen;
  LLVMValueRef limit = observation;
  while (block) {
    if (std::find(seen.begin(), seen.end(), block) != seen.end()) return false;
    seen.push_back(block);
    for (LLVMValueRef instruction = LLVMGetFirstInstruction(block);
         instruction && instruction != limit; instruction = LLVMGetNextInstruction(instruction))
      if (std::find(stores.begin(), stores.end(), instruction) != stores.end()) return true;
    LLVMBasicBlockRef predecessor = nullptr;
    for (LLVMBasicBlockRef candidate = LLVMGetFirstBasicBlock(function); candidate;
         candidate = LLVMGetNextBasicBlock(candidate)) {
      LLVMValueRef term = LLVMGetBasicBlockTerminator(candidate);
      for (unsigned i = 0; term && i < LLVMGetNumSuccessors(term); ++i)
        if (LLVMGetSuccessor(term, i) == block) {
          if (predecessor && predecessor != candidate) return false;
          predecessor = candidate;
        }
    }
    block = predecessor; limit = nullptr;
  }
  return false;
}
struct Analysis {
  LLVMModuleRef module;
  std::vector<LLVMValueRef> resolving;
  std::vector<std::pair<LLVMValueRef, uint64_t>> analyzing;
  bool origins(LLVMValueRef value, std::vector<LLVMValueRef> &out) {
    if (!value || LLVMGetTypeKind(LLVMTypeOf(value)) != 12 ||
        LLVMGetPointerAddressSpace(LLVMTypeOf(value))) return false;
    if (LLVMIsAGlobalVariable(value)) {
      if (!local(value) || !LLVMGetInitializer(value)) return false;
      add(out, value); return true;
    }
    if (LLVMIsNull(value)) { add(out, value); return true; }
    if (std::find(resolving.begin(), resolving.end(), value) != resolving.end()) return false;
    resolving.push_back(value);
    bool ok = false;
    if (LLVMIsASelectInst(value)) {
      ok = origins(LLVMGetOperand(value, 1), out) && origins(LLVMGetOperand(value, 2), out);
    } else if (LLVMIsAPHINode(value)) {
      ok = LLVMCountIncoming(value) != 0;
      for (unsigned i = 0; ok && i < LLVMCountIncoming(value); ++i)
        ok = origins(LLVMGetIncomingValue(value, i), out);
    } else if (LLVMIsAArgument(value)) {
      LLVMValueRef function = LLVMGetParamParent(value);
      unsigned index = 0;
      while (index < LLVMCountParams(function) && LLVMGetParam(function, index) != value) ++index;
      ok = local(function) && index < LLVMCountParams(function);
      unsigned calls = 0;
      for (LLVMUseRef use = LLVMGetFirstUse(function); ok && use; use = LLVMGetNextUse(use)) {
        LLVMValueRef call = LLVMGetUser(use);
        ok = LLVMIsACallInst(call) && LLVMGetCalledValue(call) == function &&
             index < LLVMGetNumArgOperands(call) && origins(LLVMGetArgOperand(call, index), out);
        ++calls;
      }
      ok &= calls != 0;
    } else if (LLVMIsACallInst(value)) {
      LLVMValueRef function = LLVMGetCalledValue(value);
      ok = LLVMIsAFunction(function) && local(function) && LLVMGetFirstBasicBlock(function);
      unsigned returns = 0;
      for (LLVMBasicBlockRef block = ok ? LLVMGetFirstBasicBlock(function) : nullptr; ok && block;
           block = LLVMGetNextBasicBlock(block)) {
        LLVMValueRef term = LLVMGetBasicBlockTerminator(block);
        if (LLVMIsAReturnInst(term)) {
          ok = LLVMGetNumOperands(term) == 1 && origins(LLVMGetOperand(term, 0), out); ++returns;
        }
      }
      ok &= returns != 0;
    }
    resolving.pop_back(); return ok;
  }
  bool slot(LLVMValueRef root, uint64_t offset, SourceStoredPointer &result) {
    const auto key = std::make_pair(root, offset);
    if (!LLVMIsAGlobalVariable(root) || !local(root) || LLVMIsExternallyInitialized(root) || !LLVMGetInitializer(root) ||
        std::find(analyzing.begin(), analyzing.end(), key) != analyzing.end()) return false;
    LLVMTypeRef type = LLVMGlobalGetValueType(root);
    uint64_t remaining = offset;
    LLVMValueRef init = LLVMGetInitializer(root);
    while (LLVMGetTypeKind(type) == 10 || LLVMGetTypeKind(type) == 11) {
      if (LLVMGetTypeKind(type) == 11) {
        LLVMTypeRef element = LLVMGetElementType(type);
        const uint64_t bytes = LLVMABISizeOfType(LLVMGetModuleDataLayout(module), element);
        if (!bytes || remaining / bytes >= LLVMGetArrayLength2(type)) return false;
        const uint64_t index = remaining / bytes;
        remaining %= bytes;
        type = element;
        if (LLVMIsNull(init)) init = LLVMConstNull(type);
        else {
          if (index >= static_cast<uint64_t>(LLVMGetNumOperands(init))) return false;
          init = LLVMGetOperand(init, static_cast<unsigned>(index));
        }
        continue;
      }
      unsigned field = 0;
      const unsigned fields = LLVMCountStructElementTypes(type);
      for (; field < fields; ++field) {
        uint64_t begin = LLVMOffsetOfElement(LLVMGetModuleDataLayout(module), type, field);
        LLVMTypeRef item = LLVMStructGetTypeAtIndex(type, field);
        if (remaining >= begin && remaining - begin < LLVMABISizeOfType(LLVMGetModuleDataLayout(module), item)) {
          remaining -= begin; type = item;
          init = LLVMIsNull(init) ? LLVMConstNull(type) : LLVMGetOperand(init, field);
          break;
        }
      }
      if (field == fields) return false;
    }
    if (remaining || LLVMGetTypeKind(type) != 12 || LLVMGetPointerAddressSpace(type) ||
        LLVMABISizeOfType(LLVMGetModuleDataLayout(module), type) != 8) return false;
    result.storage = root; result.offset = offset;
    if (!origins(init, result.origins)) return false;
    analyzing.push_back(key);
    std::vector<std::pair<LLVMValueRef, uint64_t>> pending{{root, 0}}, seen;
    bool ok = true;
    for (size_t n = 0; ok && n < pending.size(); ++n) {
      const auto current = pending[n];
      if (std::find(seen.begin(), seen.end(), current) != seen.end()) continue;
      seen.push_back(current);
      for (LLVMUseRef use = LLVMGetFirstUse(current.first); ok && use; use = LLVMGetNextUse(use)) {
        LLVMValueRef user = LLVMGetUser(use);
        uint64_t delta = 0;
        if (LLVMIsAGetElementPtrInst(user) && LLVMGetOperand(user, 0) == current.first &&
            constant_gep_byte_offset(module, user, delta) && delta <= UINT64_MAX - current.second) {
          pending.push_back({user, current.second + delta}); continue;
        }
        if (LLVMIsALoadInst(user) && LLVMGetOperand(user, 0) == current.first) {
          uint64_t bytes = LLVMABISizeOfType(LLVMGetModuleDataLayout(module), LLVMTypeOf(user));
          if (current.second == offset && bytes == 8 && LLVMTypeOf(user) == type) add(result.loads, user);
          else if (current.second < offset + 8 && bytes > offset - std::min(offset, current.second)) ok = false;
          continue;
        }
        if (LLVMIsAStoreInst(user) && LLVMGetOperand(user, 0) == current.first) {
          ok = false; break; // Storage address escape, including store ptr @slot, ptr @slot.
        }
        if (LLVMIsAStoreInst(user) && LLVMGetOperand(user, 1) == current.first) {
          LLVMValueRef value = LLVMGetOperand(user, 0);
          uint64_t bytes = LLVMABISizeOfType(LLVMGetModuleDataLayout(module), LLVMTypeOf(value));
          if (current.second == offset && bytes == 8 && LLVMTypeOf(value) == type) {
            ok = origins(value, result.origins);
            if (ok) add(result.establishing_stores, user);
          }
          else if (current.second < offset + 8 && bytes > offset - std::min(offset, current.second)) ok = false;
          continue;
        }
        if (LLVMIsACallInst(user)) {
          if (LLVMGetNumOperandBundles(user)) { ok = false; break; }
          if (current.second == offset && exact_pointer_read(user, current.first, type)) {
            add(result.loads, user);
            continue;
          }
          LLVMValueRef callee = LLVMGetCalledValue(user);
          if (LLVMIsAFunction(callee) && name(callee).rfind("llvm.memcpy.", 0) == 0 &&
              LLVMGetNumArgOperands(user) == 4 && LLVMGetArgOperand(user, 0) == current.first &&
              current.second == offset && LLVMIsAConstantInt(LLVMGetArgOperand(user, 2)) &&
              LLVMConstIntGetZExtValue(LLVMGetArgOperand(user, 2)) == 8) {
            SourceStoredPointer source;
            ok = slot(LLVMGetArgOperand(user, 1), 0, source) &&
                 established_before(user, source.establishing_stores);
            if (ok) {
              for (LLVMValueRef origin : source.origins) add(result.origins, origin);
              add(result.establishing_stores, user);
            }
            continue;
          }
          if (LLVMIsAFunction(callee) && name(callee).rfind("llvm.memcpy.", 0) == 0 &&
              LLVMGetNumArgOperands(user) == 4 && LLVMGetArgOperand(user, 1) == current.first &&
              LLVMGetArgOperand(user, 0) != current.first &&
              LLVMIsAConstantInt(LLVMGetArgOperand(user, 2))) continue; // Read only; destination owns its closure.
          if (LLVMIsAFunction(callee) && local(callee) && LLVMGetFirstBasicBlock(callee)) {
            bool found = false;
            for (unsigned arg = 0; arg < LLVMGetNumArgOperands(user); ++arg)
              if (LLVMGetArgOperand(user, arg) == current.first) {
                if (arg >= LLVMCountParams(callee)) { ok = false; break; }
                for (LLVMUseRef f = LLVMGetFirstUse(callee); ok && f; f = LLVMGetNextUse(f)) {
                  LLVMValueRef call = LLVMGetUser(f);
                  ok = LLVMIsACallInst(call) && LLVMGetCalledValue(call) == callee &&
                       arg < LLVMGetNumArgOperands(call) && LLVMGetArgOperand(call, arg) == current.first;
                }
                if (!ok) break;
                pending.push_back({LLVMGetParam(callee, arg), current.second}); found = true;
              }
            if (found) continue;
          }
        }
        ok = false; // Atomic/partial writes, constant aliases, escapes, unmodelled consumers.
      }
    }
    analyzing.pop_back(); return ok;
  }
};
} // namespace source_pointer_storage
bool source_pointer_storage_has_untracked_assembly(LLVMModuleRef module) {
  size_t assembly_bytes = 0;
  LLVMGetModuleInlineAsm(module, &assembly_bytes);
  if (assembly_bytes) return true;
  for (LLVMValueRef function = LLVMGetFirstFunction(module); function; function = LLVMGetNextFunction(function))
    for (LLVMBasicBlockRef block = LLVMGetFirstBasicBlock(function); block; block = LLVMGetNextBasicBlock(block))
      for (LLVMValueRef instruction = LLVMGetFirstInstruction(block); instruction;
           instruction = LLVMGetNextInstruction(instruction))
        if (LLVMIsACallInst(instruction) && LLVMIsAInlineAsm(LLVMGetCalledValue(instruction))) return true;
  return false;
}
bool discover_source_pointer_storage(LLVMModuleRef module, LLVMValueRef root,
                                     uint64_t offset, SourceStoredPointer &result) {
  if (source_pointer_storage_has_untracked_assembly(module)) return false;
  SourceStoredPointer candidate;
  source_pointer_storage::Analysis analysis{module, {}, {}};
  if (!analysis.slot(root, offset, candidate)) return false;
  result = std::move(candidate); return true;
}
// Re-express proved live alternatives as source object roots. The live load is
// retained as the selector; this is not an initializer substitution or scalar
// cast. Call only on a successful closed-domain relation from this module.
unsigned materialize_source_pointer_storage(LLVMContextRef context,
                                           const SourceStoredPointer &relation) {
  if (relation.origins.size() < 2) return 0;
  unsigned changed = 0;
  LLVMBuilderRef builder = LLVMCreateBuilderInContext(context);
  for (LLVMValueRef load : relation.loads) {
    if (!source_pointer_storage::established_before(load, relation.establishing_stores)) continue;
    LLVMValueRef next = LLVMGetNextInstruction(load);
    if (!next || LLVMTypeOf(load) != LLVMTypeOf(relation.origins.front())) continue;
    std::vector<std::pair<LLVMValueRef, unsigned>> uses;
    for (LLVMUseRef use = LLVMGetFirstUse(load); use; use = LLVMGetNextUse(use)) {
      LLVMValueRef user = LLVMGetUser(use);
      for (int index = 0; index < LLVMGetNumOperands(user); ++index)
        if (LLVMGetOperand(user, index) == load) uses.push_back({user, static_cast<unsigned>(index)});
    }
    if (uses.empty()) continue;
    LLVMPositionBuilderBefore(builder, next);
    LLVMValueRef selected = relation.origins.back();
    for (size_t i = relation.origins.size() - 1; i-- > 0;) {
      LLVMValueRef equal = LLVMBuildICmp(builder, 32, load, relation.origins[i],
                                        "ebpfos.storage.live.identity");
      selected = LLVMBuildSelect(builder, equal, relation.origins[i], selected,
                                 "ebpfos.storage.proved.object");
    }
    for (const auto &use : uses) LLVMSetOperand(use.first, use.second, selected);
    ++changed;
  }
  LLVMDisposeBuilder(builder); return changed;
}
unsigned lower_source_pointer_storage(LLVMContextRef context, LLVMModuleRef module) {
  if (source_pointer_storage_has_untracked_assembly(module)) return 0;
  unsigned changed = 0;
  std::vector<SourceStoredPointer> relations;
  for (LLVMValueRef global = LLVMGetFirstGlobal(module); global; global = LLVMGetNextGlobal(global)) {
    if (!source_pointer_storage::local(global) || !LLVMGetInitializer(global)) continue;
    std::vector<std::pair<LLVMTypeRef, uint64_t>> fields{{LLVMGlobalGetValueType(global), 0}};
    for (size_t i = 0; i < fields.size(); ++i) {
      LLVMTypeRef type = fields[i].first;
      const uint64_t offset = fields[i].second;
      if (!source_pointer_storage::pointer_storage_type(type)) continue;
      if (LLVMGetTypeKind(type) == 10) {
        for (unsigned n = 0; n < LLVMCountStructElementTypes(type); ++n)
          fields.push_back({LLVMStructGetTypeAtIndex(type, n), offset +
              LLVMOffsetOfElement(LLVMGetModuleDataLayout(module), type, n)});
      } else if (LLVMGetTypeKind(type) == 11) {
        LLVMTypeRef element = LLVMGetElementType(type);
        const uint64_t bytes = LLVMABISizeOfType(LLVMGetModuleDataLayout(module), element);
        const uint64_t count = LLVMGetArrayLength2(type);
        if (!bytes || count > (UINT64_MAX - offset) / bytes) continue;
        for (uint64_t n = 0; n < count; ++n)
          fields.push_back({element, offset + n * bytes});
      } else if (LLVMGetTypeKind(type) == 12 && !LLVMGetPointerAddressSpace(type) &&
                 LLVMABISizeOfType(LLVMGetModuleDataLayout(module), type) == 8) {
        SourceStoredPointer relation;
        source_pointer_storage::Analysis analysis{module, {}, {}};
        if (analysis.slot(global, offset, relation))
          relations.push_back(std::move(relation));
      }
    }
  }
  for (const auto &relation : relations) changed += materialize_source_pointer_storage(context, relation);
  return changed;
}
