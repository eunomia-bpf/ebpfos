// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/asm_lifter.h"
#include "percpu_arguments.h"
#include "percpu_current_offset.h"
#include "llvm/ADT/StringMap.h"
#include "llvm/MC/MCParser/AsmLexer.h"
#include <set>

namespace x86_effects {
// Establish storage identity on the complete image, before cutting units.
// MC proves GS operands; explicit CPU-offset selections must have closed,
// bounded scalar views of the same object. Unknown aliases stay unresolved.
inline bool onlyGsMemory(CallBase &call, Value &global, StringMap<bool> &cache, bool gs = true) {
  auto *assembly = dyn_cast<InlineAsm>(call.getCalledOperand());
  if (!assembly) return false;
  std::vector<asm_lifter::BoundOperand> operands;
  unsigned argument = 0, output = 0, next = 12;
  bool used = false;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type == InlineAsm::isClobber) continue;
    bool registerImmediate = constraint.Codes.size() == 2 &&
        ((constraint.Codes[0] == "r" && constraint.Codes[1] == "e") ||
         (constraint.Codes[0] == "e" && constraint.Codes[1] == "r") ||
         (constraint.Codes[0] == "r" && constraint.Codes[1] == "i") ||
         (constraint.Codes[0] == "i" && constraint.Codes[1] == "r") ||
         (constraint.Codes[0] == "q" && constraint.Codes[1] == "i") ||
         (constraint.Codes[0] == "i" && constraint.Codes[1] == "q"));
    if (constraint.isMultipleAlternative ||
        (constraint.Codes.size() != 1 && !registerImmediate)) return false;
    StringRef code = constraint.Codes.front();
    if (registerImmediate) code =
        (constraint.Codes[0] == "q" || constraint.Codes[1] == "q") ? "q" : "r";
    asm_lifter::BoundOperand operand;
    Value *value = nullptr;
    if (constraint.Type == InlineAsm::isInput || constraint.isIndirect) {
      if (argument == call.arg_size()) return false;
      value = call.getArgOperand(argument++);
    }
    int64_t offset = 0;
    bool source = value && GetPointerBaseWithConstantOffset(value, offset,
        call.getModule()->getDataLayout()) == &global;
    if (!source && value && constraint.isIndirect && code=="m") {
      auto *type=call.getParamElementType(argument-1);
      if (type && type->isSized() && !call.getModule()->getDataLayout().getTypeStoreSize(type).isScalable())
        if (auto field=cpuFieldAddress(value,call.getModule()->getDataLayout().getTypeStoreSize(type),
                                      call.getModule()->getDataLayout()))
          source=field->global==&global;
    }
    if (source) {
      if (constraint.isIndirect && code == "m") operand.text = "(%r11)";
      else if (!constraint.isIndirect && code == "i") {
        operand.address = "__cpu_source"; operand.text = "$__cpu_source";
      } else return false;
      used = true;
    } else if (constraint.isIndirect && code == "m") {
      if (next > 15) return false;
      operand.text = "(" + asm_lifter::registerText(next++, 64) + ")";
    } else if (constraint.Type == InlineAsm::isInput &&
               code.size() == 1 && code.front() >= '0' && code.front() <= '9') {
      unsigned tied = code.front() - '0';
      if (tied >= operands.size()) return false;
      operand = operands[tied];
    } else if (code == "i" || code == "n" || code == "I") {
      auto *integer = dyn_cast_or_null<ConstantInt>(value);
      if (!integer || integer->getBitWidth() > 64) return false;
      operand.text = "$" + std::to_string(integer->getSExtValue());
    } else {
      Type *type = value ? value->getType() : call.getType();
      if (auto *record = dyn_cast<StructType>(type)) {
        if (output >= record->getNumElements()) return false;
        type = record->getElementType(output);
      }
      unsigned bits = type->isIntegerTy() ? type->getIntegerBitWidth() : 64;
      if (bits != 8 && bits != 16 && bits != 32 && bits != 64) return false;
      if (code == "{ax}") operand.text = asm_lifter::registerText(0, bits);
      else if (code == "{cx}") operand.text = asm_lifter::registerText(1, bits);
      else if (code == "r" || code == "q" || code == "er" || code.starts_with("{@cc")) {
        if (next > 15) return false;
        operand.reg = "R" + std::to_string(next);
        operand.text = asm_lifter::registerText(next++, bits);
      } else return false;
    }
    if (constraint.Type == InlineAsm::isOutput && !constraint.isIndirect) ++output;
    operands.push_back(std::move(operand));
  }
  if (!used || argument != call.arg_size()) return false;
  std::string expanded;
  if (!asm_lifter::expand(assembly->getAsmString(), operands, expanded, true)) return false;
  std::string cacheKey = std::string(gs ? "GS:" : "plain:") + expanded;
  auto cached = cache.find(cacheKey);
  if (cached != cache.end()) return cached->second;
  bool valid = true, observed = false;
  SmallVector<MCInst, 4> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> info;
  auto inspect = [&](const MCInst &instruction, const MCInstrInfo &opcodes,
                     const MCRegisterInfo &registers, MCContext &,
                     const MCSubtargetInfo &, const Target &) {
    for (unsigned i = 0; i < instruction.getNumOperands(); ++i) {
      const auto &operand = instruction.getOperand(i);
      bool base = operand.isReg() && operand.getReg() &&
          StringRef(registers.getName(operand.getReg())) == "R11";
      bool symbol = false;
      if (operand.isExpr()) {
        auto *reference = dyn_cast<MCSymbolRefExpr>(operand.getExpr());
        symbol = reference && reference->getSymbol().getName() == "__cpu_source";
      }
      if (!base && !symbol) continue;
      // LEA accepts a segment spelling but ignores its base. It is an
      // escaping template address, not a CPU-relative memory access.
      valid &= opcodes.get(instruction.getOpcode()).mayLoad() ||
               opcodes.get(instruction.getOpcode()).mayStore();
      if (base) {
        if (i + 4 >= instruction.getNumOperands()) { valid = false; continue; }
        const auto &scale = instruction.getOperand(i + 1);
        const auto &index = instruction.getOperand(i + 2);
        const auto &displacement = instruction.getOperand(i + 3);
        valid &= scale.isImm() && scale.getImm() == 1 &&
            index.isReg() && !index.getReg() &&
            displacement.isImm() && displacement.getImm() == 0;
      }
      // X86 MC memory tuple: base, scale, index, displacement, segment.
      unsigned segment = base ? i + 4 : i + 1;
      if (segment >= instruction.getNumOperands()) { valid = false; continue; }
      const auto &part = instruction.getOperand(segment);
      valid &= part.isReg() && (gs ? (part.getReg() &&
          StringRef(registers.getName(part.getReg())) == "GS") : !part.getReg());
      observed = true;
    }
  };
  bool result = asm_lifter::parse(expanded, instructions, registers, info, inspect,
                                 false, true) && valid && observed;
  cache[cacheKey] = result; return result;
}

struct CpuSelection { IntToPtrInst *pointer; Value *cpu; int64_t offset; bool current = false; };

// The kernel's static per-CPU convention: ptrtoint(template + field) plus
// __per_cpu_offset[cpu]. Only dereferenced instance views are supported;
// serialization, escapes and alternate offset producers remain unresolved.
inline Value *explicitCpuIndex(Value *value, Module &module) {
  auto *load = dyn_cast<LoadInst>(value);
  if (!load || !load->getType()->isIntegerTy(64) || load->isVolatile() || load->isAtomic()) return nullptr;
  auto *element = dyn_cast<GEPOperator>(load->getPointerOperand());
  if (!element || element->getNumIndices() != 2) return nullptr;
  auto *table = dyn_cast<GlobalVariable>(element->getPointerOperand()->stripPointerCasts());
  if (!table || table != module.getGlobalVariable("__per_cpu_offset", true)) return nullptr;
  auto *array = dyn_cast<ArrayType>(table->getValueType());
  if (!array || !array->getElementType()->isIntegerTy(64) ||
      array->getNumElements() != cpuInstances(module)) return nullptr;
  auto index = element->idx_begin();
  auto *zero = dyn_cast<ConstantInt>(index->get());
  if (!zero || !zero->isZero()) return nullptr;
  return (++index)->get();
}

inline bool closedInstanceView(IntToPtrInst &pointer, uint64_t size, StringMap<bool> &cache) {
  // Follow ordinary compiled calls as part of the same storage view. Passing
  // the pointer does not grant trust to a loaded pointer member: those loads
  // retain their source IR and must still pass the stock pointer analysis.
  // Address observations, escapes, unknown calls and cross-object accesses
  // cannot be rebound to independently allocated CPU instances.
  struct View { Value *base; int64_t offset; };
  SmallVector<View, 16> roots{{&pointer, 0}};
  std::set<std::pair<Value *, int64_t>> visited;
  const auto &layout = pointer.getModule()->getDataLayout();
  auto position = [&](Value *address, View view) -> std::optional<int64_t> {
    int64_t delta = 0, offset = 0;
    if (GetPointerBaseWithConstantOffset(address, delta, layout) != view.base ||
        __builtin_add_overflow(view.offset, delta, &offset) ||
        offset < 0 || uint64_t(offset) > size) return std::nullopt;
    return offset;
  };
  auto bounded = [&](Value *address, Type *type, View view) {
    if (!type || !type->isSized() || layout.getTypeStoreSize(type).isScalable()) return false;
    auto offset = position(address, view);
    return offset && layout.getTypeStoreSize(type) <= size - uint64_t(*offset);
  };
  while (!roots.empty()) {
    View view = roots.pop_back_val();
    if (!visited.insert({view.base, view.offset}).second) continue;
    SmallPtrSet<User *, 16> seen;
    SmallVector<User *, 16> pending(view.base->users());
    while (!pending.empty()) {
      auto *user = pending.pop_back_val();
      if (!seen.insert(user).second) continue;
      if (isa<GEPOperator>(user) || isa<BitCastOperator>(user)) {
        append_range(pending, user->users()); continue;
      }
      if (auto *load = dyn_cast<LoadInst>(user)) {
        if (!bounded(load->getPointerOperand(), load->getType(), view)) return false;
      } else if (auto *store = dyn_cast<StoreInst>(user)) {
        if (!bounded(store->getPointerOperand(), store->getValueOperand()->getType(), view) ||
            (store->getValueOperand()->getType()->isPointerTy() &&
             getUnderlyingObject(store->getValueOperand()) == view.base)) return false;
      } else if (auto *atomic = dyn_cast<AtomicRMWInst>(user)) {
        if (!atomic->getValOperand()->getType()->isIntegerTy() ||
            !bounded(atomic->getPointerOperand(), atomic->getValOperand()->getType(), view)) return false;
      } else if (auto *atomic = dyn_cast<AtomicCmpXchgInst>(user)) {
        if (!atomic->getNewValOperand()->getType()->isIntegerTy() ||
            !bounded(atomic->getPointerOperand(), atomic->getNewValOperand()->getType(), view)) return false;
      } else if (auto *call = dyn_cast<CallBase>(user)) {
        auto *callee = call->getCalledFunction();
        bool assembly = isa<InlineAsm>(call->getCalledOperand());
        if (!assembly && (!callee || callee->isDeclaration() || callee->isVarArg() ||
                          call->getNumOperandBundles())) return false;
        for (unsigned i = 0; i < call->arg_size(); ++i) {
          auto *address = call->getArgOperand(i);
          if (!address->getType()->isPointerTy() || getUnderlyingObject(address) != view.base) continue;
          if (assembly) {
            if (!bounded(address, call->getParamElementType(i), view)) return false;
          } else {
            auto offset = position(address, view);
            if (!offset || i >= callee->arg_size() ||
                !callee->getArg(i)->getType()->isPointerTy() ||
                callee->getArg(i)->getType()->getPointerAddressSpace()) return false;
            roots.push_back({callee->getArg(i), *offset});
          }
        }
        if (assembly && !onlyGsMemory(*call, *view.base, cache, false)) return false;
      } else return false;
    }
  }
  return true;
}

inline bool discoverCpuSelections(GlobalVariable &global,
    SmallVectorImpl<CpuSelection> &selections, StringMap<bool> &cache) {
  SmallPtrSet<User *, 16> seen;
  SmallVector<User *, 16> pending(global.users());
  const auto &layout = global.getParent()->getDataLayout();
  while (!pending.empty()) {
    auto *user = pending.pop_back_val();
    if (!seen.insert(user).second) continue;
    if (auto *record = dyn_cast<GlobalVariable>(user)) {
      if (record->getName() == "llvm.used" || record->getName() == "llvm.compiler.used" ||
          record->getSection().starts_with(".discard.")) continue;
      return false;
    }
    if (isa<GEPOperator>(user) || isa<BitCastOperator>(user) || isa<ConstantArray>(user)) {
      append_range(pending, user->users()); continue;
    }
    if (auto *call = dyn_cast<CallBase>(user)) {
      if (!onlyGsMemory(*call, global, cache)) return false;
      continue;
    }
    auto *integer = dyn_cast<PtrToIntOperator>(user);
    if (!integer || !integer->getType()->isIntegerTy(64)) return false;
    int64_t offset = 0;
    if (GetPointerBaseWithConstantOffset(integer->getPointerOperand(), offset, layout) != &global ||
        offset < 0 || uint64_t(offset) >= layout.getTypeAllocSize(global.getValueType())) return false;
    for (auto *use : integer->users()) {
      auto *add = dyn_cast<BinaryOperator>(use);
      if (!add || add->getOpcode() != Instruction::Add) return false;
      auto *cpu = explicitCpuIndex(add->getOperand(add->getOperand(0) == integer ? 1 : 0), *global.getParent());
      auto *current = cpu ? nullptr : currentCpuOffset(
          add->getOperand(add->getOperand(0) == integer ? 1 : 0), *global.getParent(), cache);
      if (!cpu && !current) return false;
      for (auto *conversion : add->users()) {
        auto *pointer = dyn_cast<IntToPtrInst>(conversion);
        if (!pointer || pointer->getAddressSpace() || !closedInstanceView(*pointer, layout.getTypeAllocSize(global.getValueType()) - uint64_t(offset), cache)) return false;
        selections.push_back({pointer, cpu ? cpu : current, offset, bool(current)});
      }
    }
  }
  return true;
}

inline void analyzeCpuStorage(Module &module) {
  if (!module.getNamedMetadata("ebpfos.cpu.instances")) {
    unsigned count = cpuInstances(module);
    if (count) module.getOrInsertNamedMetadata("ebpfos.cpu.instances")->addOperand(
        MDNode::get(module.getContext(), ConstantAsMetadata::get(
            ConstantInt::get(Type::getInt32Ty(module.getContext()), count))));
  }
  // Inline/file asm can name a symbol without an LLVM operand/use edge.
  // Such addresses need relocation-aware storage lowering; do not create a
  // second instance object while a literal symbol still selects the old one.
  StringMap<SmallVector<GlobalVariable *, 1>> symbols;
  for (auto &global : module.globals()) if (global.getSection().starts_with(".data..percpu")) {
    symbols[global.getName()].push_back(&global);
    SmallVector<DIGlobalVariableExpression *, 1> info; global.getDebugInfo(info);
    for (auto *description : info) {
      auto *variable = description->getVariable();
      if (!variable->getName().empty()) symbols[variable->getName()].push_back(&global);
      if (!variable->getLinkageName().empty()) symbols[variable->getLinkageName()].push_back(&global);
    }
  }
  InitializeAllTargetInfos(); InitializeAllTargetMCs();
  std::string error; const Target *target = TargetRegistry::lookupTarget("x86_64-pc-linux-gnu", error);
  if (!target) report_fatal_error(Twine(error));
  std::unique_ptr<MCRegisterInfo> registers(target->createMCRegInfo("x86_64-pc-linux-gnu"));
  std::unique_ptr<MCAsmInfo> info(target->createMCAsmInfo(*registers, "x86_64-pc-linux-gnu", MCTargetOptions()));
  SmallPtrSet<GlobalVariable *, 16> literal;
  SmallPtrSet<Function *, 16> literalFunctions;
  auto scan = [&](StringRef text, bool moduleMetadata = false) {
    AsmLexer lexer(*info); lexer.setBuffer(text);
    bool statementStart = true, discard = false;
    bool sectionOperand = false;
    StringRef section, previous;
    SmallVector<StringRef, 4> sections;
    while (!lexer.Lex().is(AsmToken::Eof)) {
      if (lexer.getTok().is(AsmToken::EndOfStatement)) {
        statementStart = true; discard = false; sectionOperand = false; continue;
      }
      if (statementStart) {
        // LLVM's .lto_discard lists IR-provided symbols for the assembler;
        // it emits no access or relocation. This is not an assembly alias
        // or a GS operand, and must not prevent giving the IR object one
        // coherent set of CPU instances. All other literal uses still count.
        discard = lexer.getTok().is(AsmToken::Identifier) &&
            lexer.getTok().getString() == ".lto_discard";
        statementStart = false;
        if (moduleMetadata && lexer.getTok().is(AsmToken::Identifier)) {
          StringRef directive = lexer.getTok().getString();
          if (directive == ".section" || directive == ".pushsection") {
            if (directive == ".pushsection") sections.push_back(section);
            sectionOperand = true; continue;
          }
          if (directive == ".previous") {
            std::swap(section, previous); continue;
          }
          if (directive == ".popsection") {
            section = sections.empty() ? StringRef() : sections.pop_back_val();
            continue;
          }
          if (directive == ".text" || directive == ".data" || directive == ".bss") {
            previous = section; section = directive; continue;
          }
        }
      }
      if (sectionOperand) {
        previous = section;
        section = lexer.getTok().is(AsmToken::String) ? lexer.getTok().getStringContents() :
            lexer.getTok().is(AsmToken::Identifier) ? lexer.getTok().getString() : StringRef();
        sectionOperand = false;
        continue;
      }
      // Linux's .export_symbol records linker exports, not executable
      // accesses to a native object. Component exports refer to the compiled
      // object's storage; these native-address records are not runtime data.
      // Only module metadata gets this treatment. A real literal operand,
      // alias or relocation in any other section still prevents lowering.
      if (discard || (moduleMetadata && section == ".export_symbol")) continue;
      if (!lexer.getTok().is(AsmToken::Identifier)) continue;
      if (auto *function = module.getFunction(lexer.getTok().getString())) literalFunctions.insert(function);
      auto found = symbols.find(lexer.getTok().getString());
      if (found != symbols.end()) for (auto *global : found->second) literal.insert(global);
    }
  };
  scan(module.getModuleInlineAsm(), true);
  for (auto &function : module) for (auto &block : function) for (auto &instruction : block)
    if (auto *call = dyn_cast<CallBase>(&instruction))
      if (auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand())) scan(assembly->getAsmString());
  unsigned eligible = 0, unresolved = 0, selected = 0;
  StringMap<bool> cache;
  DenseMap<CallInst *, Value *> currentCpus;
  SmallVector<GlobalVariable *, 32> globals;
  for (auto &global : module.globals())
    if (global.getSection().starts_with(".data..percpu")) globals.push_back(&global);
  for (GlobalVariable *source : globals) {
    auto &global = *source;
    global.setMetadata("ebpfos.percpu.gs-only", nullptr);
    bool valid = global.hasInitializer() && !global.isConstant() && !global.getAddressSpace() &&
        !literal.contains(&global) && global.getValueType()->isSized() &&
        !module.getDataLayout().getTypeAllocSize(global.getValueType()).isScalable() &&
        module.getDataLayout().getTypeAllocSize(global.getValueType()) > 0;
    SmallVector<CpuSelection, 4> selections;
    if (valid) valid = discoverCpuSelections(global, selections, cache);
    // A closed view retains its actual record, initialization and pointer
    // members. Rebinding storage adds no annotation to a loaded pointer slot.
    if (valid) {
      global.setMetadata("ebpfos.percpu.gs-only", MDNode::get(module.getContext(), {}));
      for (auto selection : selections) {
        Value *cpu = selection.cpu;
        if (selection.current) {
          auto *read = cast<CallInst>(cpu);
          auto &selectedCpu = currentCpus[read];
          if (!selectedCpu) {
            // Select at the source offset read, not at its later dereference.
            // The entry must keep its CPU pinned across this selection, as
            // for every other GS access. The stock helper supplies the range.
            IRBuilder<> atRead(read); atRead.SetCurrentDebugLocation(read->getDebugLoc());
            selectedCpu = atRead.CreateCall(FunctionType::get(atRead.getInt32Ty(), false),
                ConstantExpr::getIntToPtr(atRead.getInt64(8), atRead.getPtrTy()), {}, "cpu.offset.instance");
          }
          cpu = selectedCpu;
        }
        IRBuilder<> builder(selection.pointer);
        auto *address = cpuInstanceAddress(builder, global, selection.offset, cpu);
        if (!address) report_fatal_error("proved CPU selection could not be lowered");
        selection.pointer->replaceAllUsesWith(address);
        auto *sum = dyn_cast<Instruction>(selection.pointer->getOperand(0));
        selection.pointer->eraseFromParent();
        if (sum && sum->use_empty()) {
          // Keep a shared offset read alive until all source objects have
          // been visited, including a nonvolatile read that ordinary DCE
          // would otherwise erase while currentCpus still names it.
          if (selection.current) sum->eraseFromParent();
          else RecursivelyDeleteTriviallyDeadInstructions(sum);
        }
        ++selected;
      }
      ++eligible;
    } else ++unresolved;
  }
  unsigned current = 0;
  for (auto &[read, cpu] : currentCpus) {
    ++current;
    // Volatile asm is removed only when every result use has been translated.
    // Remaining integer observations/unknown objects retain the source read.
    if (read->use_empty()) read->eraseFromParent();
  }
  unsigned arguments = lowerCpuArguments(module, literalFunctions);
  errs() << "U_PERCPU_ARGUMENTS changed=" << arguments << '\n';
  errs() << "U_PERCPU_STORAGE gs_only=" << eligible << " unresolved=" << unresolved << " explicit=" << selected << " current_offsets=" << current << '\n';
}
}
