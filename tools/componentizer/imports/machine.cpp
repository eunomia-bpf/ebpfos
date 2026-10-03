// SPDX-License-Identifier: GPL-2.0
/* Lower x86 cycle-counter imports before retargeting the linked IR to BPF. */
#include "llvm/ADT/STLExtras.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/StringExtras.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Transforms/Utils/Local.h"

using namespace llvm;

static bool pointerExchange64(const InlineAsm &assembly,
                              CallBase &call) {
  if (!assembly.hasSideEffects() || !isa<CallInst>(call) ||
      assembly.getAsmString() != "xchgq ${0:q}, $1" ||
      assembly.getConstraintString() !=
          "=r,=*m,0,*m,~{memory},~{cc},~{dirflag},~{fpsr},~{flags}" ||
      call.arg_size() != 3 || !call.getType()->isPointerTy() ||
      !call.getArgOperand(0)->getType()->isPointerTy() ||
      !call.getArgOperand(1)->getType()->isPointerTy() ||
      call.getArgOperand(2) != call.getArgOperand(0))
    return false;
  Value *pointer = call.getArgOperand(0);
  if (getKnownAlignment(pointer, call.getModule()->getDataLayout(), &call).value() >= 8)
    return true;
  DominatorTree tree(*call.getFunction());
  for (User *use : pointer->users()) {
    auto *load = dyn_cast<LoadInst>(use);
    if (load && load->getFunction() == call.getFunction() &&
        load->getPointerOperand() == pointer && load->getAlign() >= Align(8) &&
        tree.dominates(load, &call))
      return true;
  }
  return false;
}

static void lowerPointerExchange64(CallBase *call) {
  IRBuilder<> builder(call);
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  Value *old = builder.CreateAtomicRMW(AtomicRMWInst::Xchg,
      call->getArgOperand(0), call->getArgOperand(1), MaybeAlign(8),
      AtomicOrdering::SequentiallyConsistent);
  call->replaceAllUsesWith(old);
  call->eraseFromParent();
}

static bool unsignedMul32(const InlineAsm &assembly, const CallBase &call) {
  return !assembly.hasSideEffects() && isa<CallInst>(call) &&
         assembly.getAsmString() == "mull %edx" &&
         assembly.getConstraintString() ==
             "={dx},=&{ax},1,0,~{dirflag},~{fpsr},~{flags}" &&
         call.arg_size() == 2 && call.getType()->isStructTy() &&
         call.getType()->getStructNumElements() == 2 &&
         call.getType()->getStructElementType(0)->isIntegerTy(64) &&
         call.getType()->getStructElementType(1)->isIntegerTy(64) &&
         call.getArgOperand(0)->getType()->isIntegerTy(64) &&
         call.getArgOperand(1)->getType()->isIntegerTy(64);
}

static void lowerUnsignedMul32(CallBase *call) {
  IRBuilder<> builder(call);
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  Type *word = builder.getInt32Ty();
  Value *acc = builder.CreateZExt(builder.CreateTrunc(call->getArgOperand(0), word),
                                  builder.getInt64Ty());
  Value *source = builder.CreateZExt(builder.CreateTrunc(call->getArgOperand(1), word),
                                     builder.getInt64Ty());
  Value *product = builder.CreateMul(acc, source);
  Value *high = builder.CreateLShr(product, builder.getInt64(32));
  Value *low = builder.CreateAnd(product, builder.getInt64(0xffffffffULL));
  Value *result = builder.CreateInsertValue(PoisonValue::get(call->getType()),
                                             high, 0);
  result = builder.CreateInsertValue(result, low, 1);
  call->replaceAllUsesWith(result);
  call->eraseFromParent();
}

static int tscKind(const InlineAsm &assembly, const CallBase &call) {
  if (!assembly.hasSideEffects() || call.arg_size() ||
      !isa<CallInst>(call) || !call.getType()->isStructTy() ||
      call.getType()->getStructNumElements() != 2 ||
      !call.getType()->getStructElementType(0)->isIntegerTy(64) ||
      !call.getType()->getStructElementType(1)->isIntegerTy(64))
    return -1;
  StringRef asmText = assembly.getAsmString();
  StringRef constraints = assembly.getConstraintString();
  if (asmText == "rdtsc" &&
      constraints == "={ax},={dx},~{dirflag},~{fpsr},~{flags}")
    return 0;
  if (constraints == "={ax},={dx},~{ecx},~{dirflag},~{fpsr},~{flags}" &&
      asmText.starts_with("# ALT: oldinstr\n771:\n\t# ALT: oldinstr") &&
      asmText.contains("\n\trdtsc\n") &&
      asmText.contains("\n\tlfence; rdtsc\n") &&
      asmText.contains("\n\trdtscp\n") &&
      asmText.contains(".altinstructions"))
    return 1;
  return -1;
}

static StringRef runtimePointerSymbol(const InlineAsm &assembly,
                                      const CallBase &call) {
  if (assembly.hasSideEffects() || !isa<CallInst>(call) ||
      call.arg_size() != 2 ||
      !(call.getType()->isIntegerTy(64) || call.getType()->isPointerTy()) ||
      assembly.getConstraintString() !=
          "=r,i,i,~{dirflag},~{fpsr},~{flags}")
    return {};
  auto *placeholder = dyn_cast<ConstantInt>(call.getArgOperand(0));
  auto *width = dyn_cast<ConstantInt>(call.getArgOperand(1));
  if (!placeholder || placeholder->getZExtValue() != 0x0123456789abcdefULL ||
      !width || width->getZExtValue() != 8)
    return {};
  StringRef text = assembly.getAsmString();
  StringRef prefix = "mov $1,$0\n1:\n.pushsection runtime_ptr_";
  StringRef suffix =
      ",\"a\"\n\t.long 1b - ${2:c} - .\n.popsection";
  if (!text.starts_with(prefix) || !text.ends_with(suffix)) return {};
  StringRef name = text.drop_front(prefix.size()).drop_back(suffix.size());
  if (name.empty() || !(isAlpha(name.front()) || name.front() == '_') ||
      !llvm::all_of(name, [](char c) { return isAlnum(c) || c == '_'; }))
    return {};
  return name;
}

static void lowerRuntimePointer(CallBase *call, StringRef name) {
  Module &module = *call->getModule();
  IRBuilder<> builder(call);
  GlobalVariable *global = module.getGlobalVariable(name, true);
  if (!global)
    global = new GlobalVariable(module, call->getType(), false,
                                GlobalValue::ExternalLinkage, nullptr, name);
  if (global->getValueType() != call->getType())
    report_fatal_error("runtime pointer symbol has a mismatched type");
  global->setInitializer(nullptr);
  global->setLinkage(GlobalValue::ExternalLinkage);
  global->setVisibility(GlobalValue::DefaultVisibility);
  global->setSection(".ksyms");
  SmallVector<DIGlobalVariableExpression *, 1> variables;
  global->getDebugInfo(variables);
  if (variables.empty()) {
    NamedMDNode *units = module.getNamedMetadata("llvm.dbg.cu");
    auto *unit = units && units->getNumOperands() ?
        dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
    if (!unit) report_fatal_error("runtime pointer symbol needs BTF metadata");
    DIBuilder debug(module, true);
    DIType *word = debug.createBasicType("unsigned long", 64,
                                         dwarf::DW_ATE_unsigned);
    if (call->getType()->isPointerTy())
      word = debug.createPointerType(debug.createUnspecifiedType("void"), 64);
    global->addDebugInfo(debug.createGlobalVariableExpression(
        unit, name, name, unit->getFile(), 0, word, false, false));
    debug.finalize();
  }
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  call->replaceAllUsesWith(builder.CreateLoad(call->getType(), global));
  call->eraseFromParent();
}

static StringRef runtimeShiftSymbol(const InlineAsm &assembly,
                                    const CallBase &call) {
  if (assembly.hasSideEffects() || !isa<CallInst>(call) ||
      call.arg_size() != 1 || call.getType() != call.getArgOperand(0)->getType() ||
      !(call.getType()->isIntegerTy(32) || call.getType()->isIntegerTy(64)) ||
      assembly.getConstraintString() !=
          "=r,0,~{dirflag},~{fpsr},~{flags}")
    return {};
  StringRef text = assembly.getAsmString();
  StringRef prefix = "shrl $$12,${0:k}\n1:\n.pushsection runtime_shift_";
  StringRef suffix = ",\"a\"\n\t.long 1b - 1 - .\n.popsection";
  if (!text.starts_with(prefix) || !text.ends_with(suffix)) return {};
  StringRef name = text.drop_front(prefix.size()).drop_back(suffix.size());
  if (name.empty() || !(isAlpha(name.front()) || name.front() == '_') ||
      !llvm::all_of(name, [](char c) { return isAlnum(c) || c == '_'; }))
    return {};
  return name;
}

static void lowerRuntimeShift(CallBase *call, StringRef name) {
  Module &module = *call->getModule();
  IRBuilder<> builder(call);
  GlobalVariable *global = module.getGlobalVariable(name, true);
  if (!global)
    global = new GlobalVariable(module, builder.getInt32Ty(), false,
                                GlobalValue::ExternalLinkage, nullptr, name);
  if (!global->getValueType()->isIntegerTy(32))
    report_fatal_error("runtime shift symbol must be a 32-bit integer");
  global->setInitializer(nullptr);
  global->setLinkage(GlobalValue::ExternalLinkage);
  global->setVisibility(GlobalValue::DefaultVisibility);
  global->setSection(".ksyms");
  SmallVector<DIGlobalVariableExpression *, 1> variables;
  global->getDebugInfo(variables);
  if (variables.empty()) {
    NamedMDNode *units = module.getNamedMetadata("llvm.dbg.cu");
    auto *unit = units && units->getNumOperands() ?
        dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
    if (!unit) report_fatal_error("runtime shift symbol needs BTF metadata");
    DIBuilder debug(module, true);
    DIType *word = debug.createBasicType("unsigned int", 32,
                                         dwarf::DW_ATE_unsigned);
    global->addDebugInfo(debug.createGlobalVariableExpression(
        unit, name, name, unit->getFile(), 0, word, false, false));
    debug.finalize();
  }
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  // shrl uses the low five count bits and clears the upper half of a 64-bit result.
  Value *value = builder.CreateTrunc(call->getArgOperand(0), builder.getInt32Ty());
  Value *shift = builder.CreateAnd(builder.CreateLoad(builder.getInt32Ty(), global),
                                   builder.getInt32(31));
  Value *result = builder.CreateZExtOrTrunc(builder.CreateLShr(value, shift),
                                            call->getType());
  call->replaceAllUsesWith(result);
  call->eraseFromParent();
}

static int alternativeMoveFeature(const InlineAsm &assembly, const CallBase &call) {
  if (!assembly.hasSideEffects() || !isa<CallInst>(call) ||
      call.arg_size() != 3 || !call.getType()->isIntegerTy(64) ||
      !call.getArgOperand(0)->getType()->isIntegerTy(32) ||
      !call.getArgOperand(1)->getType()->isIntegerTy(64) ||
      !call.getArgOperand(2)->getType()->isIntegerTy(64) ||
      assembly.getConstraintString() !=
          "=r,i,i,i,~{dirflag},~{fpsr},~{flags}")
    return -1;
  StringRef text = assembly.getAsmString();
  if (!text.starts_with("# ALT: oldinstr\n771:\n\tmovq $2,$0\n") ||
      !text.contains("# ALT: replacement\n774:\n\tmovq $3,$0\n") ||
      !text.contains(".altinstructions"))
    return -1;
  size_t marker = text.find(".4byte (");
  if (marker == StringRef::npos) return -1;
  StringRef rest = text.drop_front(marker + 8);
  size_t end = rest.find(')');
  if (end == StringRef::npos) return -1;
  StringRef expression = rest.take_front(end).trim();
  auto [word, bit] = expression.split('+');
  auto [wordNumber, width] = word.trim().split('*');
  unsigned w, b, stride;
  if (wordNumber.trim().getAsInteger(10, w) ||
      width.trim().getAsInteger(10, stride) || stride != 32 ||
      bit.trim().getAsInteger(10, b) || b >= 32 || w > 255)
    return -1;
  return static_cast<int>(w * 32 + b);
}

static int alternativeBranchFeature(const InlineAsm &assembly,
                                    const CallBase &call) {
  if (!assembly.hasSideEffects() || !isa<CallBrInst>(call) ||
      call.arg_size() != 3 || !call.getType()->isVoidTy() ||
      !call.getArgOperand(0)->getType()->isIntegerTy(16) ||
      !call.getArgOperand(1)->getType()->isIntegerTy(32) ||
      !call.getArgOperand(2)->getType()->isPointerTy() ||
      cast<CallBrInst>(call).getNumIndirectDests() != 2 ||
      assembly.getConstraintString() !=
          "i,i,i,!i,!i,~{dirflag},~{fpsr},~{flags}")
    return -1;
  StringRef text = assembly.getAsmString();
  if (!text.starts_with("# ALT: oldinstr\n771:\n\t# ALT: oldinstr\n771:\n\tjmp 6f\n") ||
      !text.contains(".4byte ( 3*32+21)") ||
      !text.contains(".4byte ${0:c}") ||
      !text.contains("# ALT: replacement\n774:\n\tjmp ${4:l}\n") ||
      !text.contains("testb $1, ${2:a}\n jnz ${3:l}\n jmp ${4:l}"))
    return -1;
  auto *feature = dyn_cast<ConstantInt>(call.getArgOperand(0));
  auto *mask = dyn_cast<ConstantInt>(call.getArgOperand(1));
  if (!feature || !mask || feature->getZExtValue() >= 8192 ||
      mask->getZExtValue() != (1U << (feature->getZExtValue() & 7)))
    return -1;
  return static_cast<int>(feature->getZExtValue());
}

static bool percpuRead64(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) &&
         call.arg_size() == 1 && call.getType()->isIntegerTy(64) &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         assembly.getAsmString() == "movq %gs:$1, $0" &&
         assembly.getConstraintString() ==
             "=r,*m,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuRead16(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) &&
         call.arg_size() == 1 && call.getType()->isIntegerTy(16) &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         assembly.getAsmString() == "movw %gs:$1, $0" &&
         assembly.getConstraintString() ==
             "=r,*m,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuRead32(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) && call.arg_size() == 1 &&
         call.getType()->isIntegerTy(32) &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         assembly.getAsmString() == "movl %gs:$1, $0" &&
         assembly.getConstraintString() ==
             "=r,*m,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuRead8(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) && call.arg_size() == 1 &&
         call.getType()->isIntegerTy(8) &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         assembly.getAsmString() == "movb %gs:$1, $0" &&
         assembly.getConstraintString() ==
             "=q,*m,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuWrite64(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) && call.arg_size() == 2 &&
         call.getType()->isVoidTy() &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         call.getArgOperand(1)->getType()->isIntegerTy(64) &&
         assembly.getAsmString() == "movq $1, %gs:$0" &&
         assembly.getConstraintString() ==
             "=*m,re,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuWrite32(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) && call.arg_size() == 2 &&
         call.getType()->isVoidTy() &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         call.getArgOperand(1)->getType()->isIntegerTy(32) &&
         assembly.getAsmString() == "movl $1, %gs:$0" &&
         assembly.getConstraintString() ==
             "=*m,ri,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuWrite16(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) && call.arg_size() == 2 &&
         call.getType()->isVoidTy() &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         call.getArgOperand(1)->getType()->isIntegerTy(16) &&
         assembly.getAsmString() == "movw $1, %gs:$0" &&
         assembly.getConstraintString() ==
             "=*m,ri,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuWrite8(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) && call.arg_size() == 2 &&
         call.getType()->isVoidTy() &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         call.getArgOperand(1)->getType()->isIntegerTy(8) &&
         assembly.getAsmString() == "movb $1, %gs:$0" &&
         assembly.getConstraintString() ==
             "=*m,qi,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuDec64(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) && call.arg_size() == 2 &&
         call.getType()->isVoidTy() &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         call.getArgOperand(1)->getType()->isPointerTy() &&
         assembly.getAsmString() == "decq %gs:$0" &&
         assembly.getConstraintString() ==
             "=*m,*m,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuDec32(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) && call.arg_size() == 2 &&
         call.getType()->isVoidTy() &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         call.getArgOperand(1) == call.getArgOperand(0) &&
         assembly.getAsmString() == "decl %gs:$0" &&
         assembly.getConstraintString() ==
             "=*m,*m,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuInc64(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) && call.arg_size() == 2 &&
         call.getType()->isVoidTy() &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         call.getArgOperand(1)->getType()->isPointerTy() &&
         assembly.getAsmString() == "incq %gs:$0" &&
         assembly.getConstraintString() ==
             "=*m,*m,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuInc32Loaded(const InlineAsm &assembly,
                              const CallBase &call) {
  return isa<CallInst>(call) && call.arg_size() == 2 &&
         call.getType()->isVoidTy() &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         call.getArgOperand(1) == call.getArgOperand(0) &&
         isa<LoadInst>(call.getArgOperand(0)) &&
         assembly.getAsmString() == "incl %gs:$0" &&
         assembly.getConstraintString() ==
             "=*m,*m,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuAdd64(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) && call.arg_size() == 3 &&
         call.getType()->isVoidTy() &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         call.getArgOperand(1)->getType()->isIntegerTy(64) &&
         call.getArgOperand(2) == call.getArgOperand(0) &&
         assembly.getAsmString() == "addq $1, %gs:$0" &&
         assembly.getConstraintString() ==
             "=*m,re,*m,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuAdd32(const InlineAsm &assembly, const CallBase &call) {
  return !assembly.hasSideEffects() && isa<CallInst>(call) &&
         call.arg_size() == 3 && call.getType()->isVoidTy() &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         call.getArgOperand(1)->getType()->isIntegerTy(32) &&
         call.getArgOperand(2) == call.getArgOperand(0) &&
         assembly.getAsmString() == "addl $1, %gs:$0" &&
         assembly.getConstraintString() ==
             "=*m,ri,*m,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuAnd32(const InlineAsm &assembly, const CallBase &call) {
  return !assembly.hasSideEffects() && isa<CallInst>(call) &&
         call.arg_size() == 3 && call.getType()->isVoidTy() &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         call.getArgOperand(1)->getType()->isIntegerTy(32) &&
         call.getArgOperand(2)->getType()->isPointerTy() &&
         assembly.getAsmString() == "andl $1, %gs:$0" &&
         assembly.getConstraintString() ==
             "=*m,ri,*m,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuOr32(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) && call.arg_size() == 3 &&
         call.getType()->isVoidTy() &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         call.getArgOperand(1)->getType()->isIntegerTy(32) &&
         call.getArgOperand(2)->getType()->isPointerTy() &&
         assembly.getAsmString() == "orl $1, %gs:$0" &&
         assembly.getConstraintString() ==
             "=*m,ri,*m,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuOr16(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) && call.arg_size() == 3 &&
         call.getType()->isVoidTy() &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         call.getArgOperand(1)->getType()->isIntegerTy(16) &&
         call.getArgOperand(2)->getType()->isPointerTy() &&
         assembly.getAsmString() == "orw $1, %gs:$0" &&
         assembly.getConstraintString() ==
             "=*m,ri,*m,~{dirflag},~{fpsr},~{flags}";
}

static bool percpuCmpxchg32(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) && call.arg_size() == 4 &&
         call.getType()->isStructTy() &&
         call.getType()->getStructNumElements() == 2 &&
         call.getType()->getStructElementType(0)->isIntegerTy(8) &&
         call.getType()->getStructElementType(1)->isIntegerTy(32) &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         call.getArgOperand(1)->getType()->isIntegerTy(32) &&
         call.getArgOperand(2)->getType()->isIntegerTy(32) &&
         call.getArgOperand(3) == call.getArgOperand(0) &&
         assembly.getAsmString() == "cmpxchgl $3, %gs:$2" &&
         assembly.getConstraintString() ==
             "={@ccz},={ax},=*m,r,1,*m,~{memory},~{dirflag},~{fpsr},~{flags}";
}

static bool percpuCmpxchg8(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) && call.arg_size() == 4 &&
         call.getType()->isStructTy() &&
         call.getType()->getStructNumElements() == 2 &&
         call.getType()->getStructElementType(0)->isIntegerTy(8) &&
         call.getType()->getStructElementType(1)->isIntegerTy(8) &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         call.getArgOperand(1)->getType()->isIntegerTy(8) &&
         call.getArgOperand(2)->getType()->isIntegerTy(8) &&
         call.getArgOperand(3) == call.getArgOperand(0) &&
         assembly.getAsmString() == "cmpxchgb $3, %gs:$2" &&
         assembly.getConstraintString() ==
             "={@ccz},={ax},=*m,q,1,*m,~{memory},~{dirflag},~{fpsr},~{flags}";
}

static bool percpuCmpxchg64(const InlineAsm &assembly, const CallBase &call) {
  return isa<CallInst>(call) && call.arg_size() == 4 &&
         call.getType()->isStructTy() &&
         call.getType()->getStructNumElements() == 2 &&
         call.getType()->getStructElementType(0)->isIntegerTy(8) &&
         call.getType()->getStructElementType(1)->isIntegerTy(64) &&
         call.getArgOperand(0)->getType()->isPointerTy() &&
         call.getArgOperand(1)->getType()->isIntegerTy(64) &&
         call.getArgOperand(2)->getType()->isIntegerTy(64) &&
         call.getArgOperand(3) == call.getArgOperand(0) &&
         assembly.getAsmString() == "cmpxchgq $3, %gs:$2" &&
         assembly.getConstraintString() ==
             "={@ccz},={ax},=*m,r,1,*m,~{memory},~{dirflag},~{fpsr},~{flags}";
}

static bool preemptScheduleThunk(const InlineAsm &assembly) {
  return assembly.hasSideEffects() &&
         (assembly.getAsmString() == "call preempt_schedule_thunk" ||
          assembly.getAsmString() == "call preempt_schedule_notrace_thunk") &&
         assembly.getConstraintString() ==
             "={rsp},{rsp},~{dirflag},~{fpsr},~{flags}";
}

static bool preemptEnableFlagUsers(const CallBase &call) {
  bool sawSchedule = false;
  for (const User *user : call.users()) {
    if (isa<DbgInfoIntrinsic>(user)) continue;
    auto *compare = dyn_cast<ICmpInst>(user);
    if (!compare || compare->getOperand(0) != &call)
      return false;
    auto *number = dyn_cast<ConstantInt>(compare->getOperand(1));
    if (!number) return false;
    if (compare->getPredicate() == ICmpInst::ICMP_ULT &&
        number->equalsInt(2)) {
      if (!all_of(compare->users(), [](const User *use) {
            auto *assume = dyn_cast<IntrinsicInst>(use);
            return assume && assume->getIntrinsicID() == Intrinsic::assume;
          }))
        return false;
      continue;
    }
    if (compare->getPredicate() != ICmpInst::ICMP_EQ ||
        !number->isZero() || !compare->hasOneUse())
      return false;
    auto *branch = dyn_cast<BranchInst>(*compare->user_begin());
    if (!branch || !branch->isConditional() ||
        branch->getCondition() != compare)
      return false;
    // The false edge is the source preempt_enable() schedule thunk. The
    // native kfunc already performs that scheduling when it enables preemption.
    bool thunk = any_of(*branch->getSuccessor(1), [](const Instruction &insn) {
      auto *next = dyn_cast<CallBase>(&insn);
      auto *assembly = next ? dyn_cast<InlineAsm>(next->getCalledOperand()) : nullptr;
      return assembly && preemptScheduleThunk(*assembly);
    });
    if (!thunk) return false;
    sawSchedule = true;
  }
  return sawSchedule;
}

static bool rspRegister(const CallInst *call, StringRef name) {
  if (!call || !call->getCalledFunction() ||
      call->getCalledFunction()->getName() != name || call->arg_empty())
    return false;
  auto *metadata = dyn_cast<MetadataAsValue>(call->getArgOperand(0));
  auto *node = metadata ? dyn_cast<MDNode>(metadata->getMetadata()) : nullptr;
  auto *label = node && node->getNumOperands() == 1 ?
                dyn_cast<MDString>(node->getOperand(0)) : nullptr;
  return label && label->getString() == "rsp";
}

static bool hweight64Alt(const InlineAsm &assembly, const CallBase &call) {
  StringRef source = assembly.getAsmString();
  return !assembly.hasSideEffects() && isa<CallInst>(call) &&
         call.arg_size() == 2 && call.getType()->isStructTy() &&
         call.getType()->getStructNumElements() == 2 &&
         call.getType()->getStructElementType(0)->isIntegerTy(64) &&
         call.getType()->getStructElementType(1)->isIntegerTy(64) &&
         call.getArgOperand(0)->getType()->isIntegerTy(64) &&
         call.getArgOperand(1)->getType()->isIntegerTy(64) &&
         assembly.getConstraintString() ==
             "={ax},={rsp},{di},{rsp},~{dirflag},~{fpsr},~{flags}" &&
         source.starts_with("# ALT: oldinstr\n771:\n\tcall __sw_hweight64\n") &&
         source.contains(".4byte ( 4*32+23)") &&
         source.contains("# ALT: replacement\n774:\n\tpopcntq $2, $0\n") &&
         source.ends_with("775:\n.popsection\n");
}

static bool lowerHweight64Alt(CallBase *call) {
  auto *read = dyn_cast<CallInst>(call->getArgOperand(1));
  if (!rspRegister(read, "llvm.read_register.i64") || !read->hasOneUse())
    return false;
  SmallVector<CallInst *, 4> writes;
  for (User *user : call->users()) {
    if (isa<DbgInfoIntrinsic>(user)) continue;
    auto *extract = dyn_cast<ExtractValueInst>(user);
    if (!extract || extract->getNumIndices() != 1) return false;
    if (extract->getIndices()[0] != 1) continue;
    for (User *use : extract->users()) {
      if (isa<DbgInfoIntrinsic>(use)) continue;
      auto *write = dyn_cast<CallInst>(use);
      if (!rspRegister(write, "llvm.write_register.i64") ||
          write->arg_size() != 2 || write->getArgOperand(1) != extract ||
          !write->use_empty())
        return false;
      writes.push_back(write);
    }
  }
  IRBuilder<> builder(call);
  Function *ctpop = Intrinsic::getDeclaration(call->getModule(), Intrinsic::ctpop,
                                               builder.getInt64Ty());
  Value *count = builder.CreateCall(ctpop, {call->getArgOperand(0)});
  Value *result = builder.CreateInsertValue(PoisonValue::get(call->getType()),
                                             count, 0);
  for (CallInst *write : writes) write->eraseFromParent();
  call->replaceAllUsesWith(result);
  call->eraseFromParent();
  read->eraseFromParent();
  return true;
}

static bool getUserAsm(const InlineAsm &assembly, const CallBase &call) {
  if (!assembly.hasSideEffects() || !isa<CallInst>(call) ||
      call.arg_size() != 3 || !call.getType()->isStructTy() ||
      call.getType()->getStructNumElements() != 3 ||
      !call.getType()->getStructElementType(0)->isPointerTy() ||
      !call.getType()->getStructElementType(1)->isIntegerTy(64) ||
      !call.getType()->getStructElementType(2)->isIntegerTy(64) ||
      !call.getArgOperand(0)->getType()->isPointerTy() ||
      !call.getArgOperand(1)->getType()->isIntegerTy(64) ||
      !call.getArgOperand(2)->getType()->isIntegerTy(64) ||
      assembly.getAsmString() != "call __get_user_${4:c}" ||
      assembly.getConstraintString() !=
          "={ax},={rdx},={rsp},0,i,{rsp},~{dirflag},~{fpsr},~{flags}")
    return false;
  auto *size = dyn_cast<ConstantInt>(call.getArgOperand(1));
  return size && (size->equalsInt(1) || size->equalsInt(2) ||
                  size->equalsInt(4) || size->equalsInt(8));
}

static unsigned kernelNoFaultReadWidth(const InlineAsm &assembly,
                                      const CallBase &call) {
  if (!assembly.hasSideEffects() || !isa<CallBrInst>(call) ||
      call.arg_size() != 1 || !call.getArgOperand(0)->getType()->isPointerTy() ||
      cast<CallBrInst>(call).getNumIndirectDests() != 1)
    return 0;
  auto text = assembly.getAsmString();
  auto [head, tail] = StringRef(text).split("$1,$0\n");
  if (tail != " .pushsection __ex_table, \"aM\", @progbits, 12\n"
              " .balign 4\n .long (1b) - .\n .long (${2:l}) - .\n"
              " .long 3 \n .popsection\n")
    return 0;
  unsigned width = head == "\n1:\tmovq " ? 64 :
                   head == "\n1:\tmovl " ? 32 :
                   head == "\n1:\tmovw " ? 16 :
                   head == "\n1:\tmovb " ? 8 : 0;
  if (!width || !call.getType()->isIntegerTy(width) ||
      assembly.getConstraintString() !=
          (width == 8 ? "=q,*m,!i,~{dirflag},~{fpsr},~{flags}" :
                        "=r,*m,!i,~{dirflag},~{fpsr},~{flags}"))
    return 0;
  return width;
}

static void lowerKernelNoFaultRead(CallBrInst *call, unsigned width) {
  IRBuilder<> entry(&*call->getFunction()->getEntryBlock().getFirstInsertionPt());
  Value *slot = entry.CreateAlloca(call->getType());
  IRBuilder<> builder(call);
  builder.CreateStore(ConstantInt::get(call->getType(), 0), slot);
  FunctionType *type = FunctionType::get(builder.getInt64Ty(),
      {builder.getPtrTy(), builder.getInt64Ty(), builder.getPtrTy()}, false);
  Value *helper = ConstantExpr::getIntToPtr(
      builder.getInt64(113), builder.getPtrTy());
  Value *error = builder.CreateCall(type, helper,
      {slot, builder.getInt64(width / 8), call->getArgOperand(0)});
  Value *value = builder.CreateLoad(call->getType(), slot);
  call->replaceAllUsesWith(value);
  builder.CreateCondBr(builder.CreateICmpNE(error, builder.getInt64(0)),
                       call->getIndirectDest(0), call->getDefaultDest());
  call->eraseFromParent();
}

static bool lowerGetUser(CallBase *call) {
  auto *read = dyn_cast<CallInst>(call->getArgOperand(2));
  if (!rspRegister(read, "llvm.read_register.i64") || !read->hasOneUse())
    return false;
  SmallVector<CallInst *, 4> writes;
  for (User *user : call->users()) {
    if (isa<DbgInfoIntrinsic>(user)) continue;
    auto *extract = dyn_cast<ExtractValueInst>(user);
    if (!extract || extract->getNumIndices() != 1) return false;
    if (extract->getIndices()[0] != 2) continue;
    for (User *use : extract->users()) {
      if (isa<DbgInfoIntrinsic>(use)) continue;
      auto *write = dyn_cast<CallInst>(use);
      if (!rspRegister(write, "llvm.write_register.i64") ||
          write->arg_size() != 2 || write->getArgOperand(1) != extract ||
          !write->use_empty())
        return false;
      writes.push_back(write);
    }
  }
  IRBuilder<> entry(&*call->getFunction()->getEntryBlock().getFirstInsertionPt());
  Value *slot = entry.CreateAlloca(entry.getInt64Ty());
  IRBuilder<> builder(call);
  builder.CreateStore(builder.getInt64(0), slot);
  FunctionType *type = FunctionType::get(builder.getInt64Ty(),
      {builder.getPtrTy(), builder.getInt64Ty(), builder.getPtrTy()}, false);
  Value *helper = ConstantExpr::getIntToPtr(
      builder.getInt64(112), builder.getPtrTy());
  Value *error = builder.CreateCall(type, helper,
      {slot, call->getArgOperand(1), call->getArgOperand(0)});
  Value *value = builder.CreateLoad(builder.getInt64Ty(), slot);
  Value *result = builder.CreateInsertValue(PoisonValue::get(call->getType()),
                                            builder.CreateIntToPtr(error, builder.getPtrTy()), 0);
  result = builder.CreateInsertValue(result, value, 1);
  for (CallInst *write : writes) write->eraseFromParent();
  call->replaceAllUsesWith(result);
  call->eraseFromParent();
  read->eraseFromParent();
  return true;
}

static void collectPreemptScheduleThunks(
    CallBase *enable, SmallVectorImpl<CallInst *> &thunks) {
  for (User *user : enable->users()) {
    auto *compare = dyn_cast<ICmpInst>(user);
    if (!compare || compare->getPredicate() != ICmpInst::ICMP_EQ ||
        !isa<ConstantInt>(compare->getOperand(1)) ||
        !cast<ConstantInt>(compare->getOperand(1))->isZero() ||
        !compare->hasOneUse())
      continue;
    auto *branch = dyn_cast<BranchInst>(*compare->user_begin());
    if (!branch || !branch->isConditional()) continue;
    for (Instruction &instruction : *branch->getSuccessor(1)) {
      auto *thunk = dyn_cast<CallInst>(&instruction);
      auto *assembly = thunk ? dyn_cast<InlineAsm>(thunk->getCalledOperand()) : nullptr;
      if (assembly && preemptScheduleThunk(*assembly) &&
          thunk->arg_size() == 1 && thunk->getType()->isIntegerTy(64) &&
          !is_contained(thunks, thunk))
        thunks.push_back(thunk);
    }
  }
}

static void removePreemptScheduleThunks(ArrayRef<CallInst *> thunks) {
  SmallPtrSet<CallInst *, 4> removed;
  for (CallInst *thunk : thunks) {
    if (removed.contains(thunk) || !thunk->hasOneUse()) continue;
    auto *phi = dyn_cast<PHINode>(*thunk->user_begin());
    if (!phi || !phi->hasOneUse()) continue;
    auto *write = dyn_cast<CallInst>(*phi->user_begin());
    if (!rspRegister(write, "llvm.write_register.i64") ||
        write->arg_size() != 2 || write->getArgOperand(1) != phi ||
        !write->use_empty())
      continue;
    SmallVector<CallInst *, 4> group;
    SmallVector<CallInst *, 4> reads;
    bool paired = true;
    for (Value *incoming : phi->incoming_values()) {
      auto *member = dyn_cast<CallInst>(incoming);
      if (!member || !is_contained(thunks, member) || !member->hasOneUse() ||
          member->arg_size() != 1) {
        paired = false;
        break;
      }
      auto *read = dyn_cast<CallInst>(member->getArgOperand(0));
      if (!rspRegister(read, "llvm.read_register.i64") ||
          !read->hasOneUse()) {
        paired = false;
        break;
      }
      if (!is_contained(group, member)) {
        group.push_back(member);
        reads.push_back(read);
      }
    }
    if (!paired) continue;
    write->eraseFromParent();
    phi->eraseFromParent();
    for (CallInst *member : group) {
      removed.insert(member);
      member->eraseFromParent();
    }
    for (CallInst *read : reads) read->eraseFromParent();
  }
  for (CallInst *thunk : thunks) {
    if (removed.contains(thunk)) continue;
    auto *read = dyn_cast<CallInst>(thunk->getArgOperand(0));
    if (!rspRegister(read, "llvm.read_register.i64") ||
        !read->hasOneUse() || !thunk->hasOneUse())
      continue;
    auto *write = dyn_cast<CallInst>(*thunk->user_begin());
    if (!rspRegister(write, "llvm.write_register.i64") ||
        write->arg_size() != 2 || write->getArgOperand(1) != thunk ||
        !write->use_empty())
      continue;
    write->eraseFromParent();
    thunk->eraseFromParent();
    read->eraseFromParent();
  }
}

static int preemptCountKind(const InlineAsm &assembly, const CallBase &call) {
  if (!isa<CallInst>(call) || call.arg_size() != 2 ||
      call.getArgOperand(0) != call.getArgOperand(1))
    return -1;
  auto *global = dyn_cast<GlobalVariable>(call.getArgOperand(0)->stripPointerCasts());
  if (!global || global->getName() != "__preempt_count" ||
      !global->getSection().starts_with(".data..percpu"))
    return -1;
  if (assembly.getAsmString() == "incl %gs:$0" &&
      call.getType()->isVoidTy() &&
      assembly.getConstraintString() ==
          "=*m,*m,~{dirflag},~{fpsr},~{flags}")
    return 0;
  if (assembly.hasSideEffects() &&
      assembly.getAsmString() == "decl %gs:$0" &&
      call.getType()->isIntegerTy(8) &&
      assembly.getConstraintString() ==
          "=*m,={@cce},*m,~{memory},~{dirflag},~{fpsr},~{flags}" &&
      preemptEnableFlagUsers(call))
    return 1;
  return -1;
}

static GlobalVariable *percpuGlobal(
    Value *pointer, const SmallPtrSetImpl<GlobalVariable *> &percpu) {
  auto *global = dyn_cast<GlobalVariable>(pointer->stripPointerCasts());
  if (!global)
    if (auto *constant = dyn_cast<ConstantExpr>(pointer))
      if (constant->getOpcode() == Instruction::GetElementPtr)
        global = dyn_cast<GlobalVariable>(constant->getOperand(0));
  return global && percpu.contains(global) ? global : nullptr;
}

static Value *thisCpuPointer(IRBuilder<> &builder, GlobalVariable *global) {
  // Helper 154 accepts only a per-CPU BTF ksym. The stock verifier checks the
  // symbol and gives the result its BTF type; no integer kernel address enters
  // the component.
  // The split closure can carry a copy of the kernel global's initializer.
  // Refer to the native symbol rather than creating component-owned storage.
  global->setInitializer(nullptr);
  global->setLinkage(GlobalValue::ExternalLinkage);
  global->setVisibility(GlobalValue::DefaultVisibility);
  global->setSection(".ksyms");
  FunctionType *type = FunctionType::get(builder.getPtrTy(), {builder.getPtrTy()}, false);
  Value *helper = ConstantExpr::getIntToPtr(
      ConstantInt::get(builder.getInt64Ty(), 154), builder.getPtrTy());
  return builder.CreateCall(type, helper, {global});
}

static bool lowerIndexedPerCpuPointers(
    Function &function, const SmallPtrSetImpl<GlobalVariable *> &percpu) {
  struct Site { IntToPtrInst *cast; GlobalVariable *global; Value *cpu; };
  SmallVector<Site, 8> sites;
  for (BasicBlock &block : function)
    for (Instruction &instruction : block) {
      auto *cast = dyn_cast<IntToPtrInst>(&instruction);
      auto *add = cast ? dyn_cast<BinaryOperator>(cast->getOperand(0)) : nullptr;
      if (!add || add->getOpcode() != Instruction::Add) continue;
      for (unsigned side = 0; side != 2; ++side) {
        auto *constant = dyn_cast<ConstantExpr>(add->getOperand(side));
        auto *load = dyn_cast<LoadInst>(add->getOperand(1 - side));
        if (!constant || constant->getOpcode() != Instruction::PtrToInt ||
            !load || load->isVolatile()) continue;
        auto *global = percpuGlobal(constant->getOperand(0), percpu);
        auto *index = dyn_cast<GEPOperator>(load->getPointerOperand());
        if (!global || !index || index->getNumIndices() != 2 ||
            !isa<GlobalVariable>(index->getPointerOperand()) ||
            index->getPointerOperand()->getName() != "__per_cpu_offset" ||
            !isa<ConstantInt>(index->getOperand(1)) ||
            !llvm::cast<ConstantInt>(index->getOperand(1))->isZero()) continue;
        Value *cpu = index->getOperand(2);
        if (auto *extend = dyn_cast<SExtInst>(cpu)) cpu = extend->getOperand(0);
        else if (auto *extend = dyn_cast<ZExtInst>(cpu)) cpu = extend->getOperand(0);
        if (!cpu->getType()->isIntegerTy(32)) continue;
        sites.push_back({cast, global, cpu});
        break;
      }
    }
  for (const Site &site : sites) {
    // The verifier types helper 153's result from the BTF per-CPU symbol.
    // Helper 153 returns null above nr_cpu_ids; check before any pointer use.
    site.global->setInitializer(nullptr);
    site.global->setLinkage(GlobalValue::ExternalLinkage);
    site.global->setVisibility(GlobalValue::DefaultVisibility);
    site.global->setSection(".ksyms");
    IRBuilder<> builder(site.cast);
    FunctionType *type = FunctionType::get(builder.getPtrTy(),
                                           {builder.getPtrTy(), builder.getInt32Ty()}, false);
    Value *helper = ConstantExpr::getIntToPtr(
        ConstantInt::get(builder.getInt64Ty(), 153), builder.getPtrTy());
    Value *pointer = builder.CreateCall(type, helper, {site.global, site.cpu});
    BasicBlock *current = site.cast->getParent();
    BasicBlock *valid = current->splitBasicBlock(site.cast->getNextNode(),
                                                  "percpu.valid");
    BasicBlock *invalid = BasicBlock::Create(function.getContext(),
                                             "percpu.invalid", &function, valid);
    current->getTerminator()->eraseFromParent();
    builder.SetInsertPoint(current);
    builder.CreateCondBr(builder.CreateIsNotNull(pointer), valid, invalid);
    builder.SetInsertPoint(invalid);
    if (function.getReturnType()->isVoidTy()) builder.CreateRetVoid();
    else builder.CreateRet(Constant::getNullValue(function.getReturnType()));
    site.cast->replaceAllUsesWith(pointer);
    site.cast->eraseFromParent();
  }
  return !sites.empty();
}

static Value *thisCpuPointer(IRBuilder<> &builder, Value *target,
    const SmallPtrSetImpl<GlobalVariable *> &percpu) {
  SmallVector<GEPOperator *, 4> offsets;
  Value *base = target;
  while (auto *ge = dyn_cast<GEPOperator>(base)) {
    offsets.push_back(ge);
    base = ge->getPointerOperand();
  }
  Value *pointer;
  if (auto *global = percpuGlobal(base, percpu)) {
    if (global->getName() == "this_cpu_off") return nullptr;
    pointer = thisCpuPointer(builder, global);
  } else {
    // The x86 %gs operand identifies a per-CPU pointer loaded from a native
    // object. Helper 154 requires the stock verifier to prove MEM_PERCPU.
    if (!isa<LoadInst>(base)) return nullptr;
    FunctionType *type = FunctionType::get(builder.getPtrTy(),
                                           {builder.getPtrTy()}, false);
    Value *helper = ConstantExpr::getIntToPtr(
        ConstantInt::get(builder.getInt64Ty(), 154), builder.getPtrTy());
    pointer = builder.CreateCall(type, helper, {base});
  }
  for (GEPOperator *ge : reverse(offsets)) {
    SmallVector<Value *, 4> indices(ge->idx_begin(), ge->idx_end());
    pointer = builder.CreateGEP(ge->getSourceElementType(), pointer, indices);
  }
  return pointer;
}

static bool lowerPerCpuAddress(
    CallBase *offsetRead, const SmallPtrSetImpl<GlobalVariable *> &percpu) {
  auto *offsetGlobal = percpuGlobal(offsetRead->getArgOperand(0), percpu);
  if (!offsetGlobal || offsetGlobal->getName() != "this_cpu_off" ||
      offsetRead->getArgOperand(0)->stripPointerCasts() != offsetGlobal)
    return false;
  SmallVector<Instruction *, 8> dead;
  bool changed = false;
  for (User *user : make_early_inc_range(offsetRead->users())) {
    auto *add = dyn_cast<BinaryOperator>(user);
    if (!add || add->getOpcode() != Instruction::Add) continue;
    Value *other = add->getOperand(add->getOperand(0) == offsetRead ? 1 : 0);
    auto *constant = dyn_cast<ConstantExpr>(other);
    if (!constant || constant->getOpcode() != Instruction::PtrToInt) continue;
    auto *global = percpuGlobal(constant->getOperand(0), percpu);
    if (!global || global->getName() == "this_cpu_off") continue;
    SmallVector<IntToPtrInst *, 4> casts;
    for (User *use : add->users()) {
      auto *cast = dyn_cast<IntToPtrInst>(use);
      if (cast) casts.push_back(cast);
      else if (!isa<DbgInfoIntrinsic>(use)) { casts.clear(); break; }
    }
    if (casts.empty()) continue;
    IRBuilder<> builder(add);
    Value *pointer = thisCpuPointer(builder, global);
    for (IntToPtrInst *cast : casts) {
      cast->replaceAllUsesWith(pointer);
      dead.push_back(cast);
    }
    add->replaceAllUsesWith(PoisonValue::get(add->getType()));
    dead.push_back(add);
    changed = true;
  }
  for (Instruction *instruction : dead) instruction->eraseFromParent();
  if (changed) {
    bool onlyDebug = all_of(offsetRead->users(),
                            [](User *user) { return isa<DbgInfoIntrinsic>(user); });
    if (onlyDebug) {
      offsetRead->replaceAllUsesWith(PoisonValue::get(offsetRead->getType()));
      offsetRead->eraseFromParent();
    }
  }
  return changed;
}

static bool lowerPerCpuRead(
    CallBase *call, const SmallPtrSetImpl<GlobalVariable *> &percpu,
    bool isVolatile) {
  IRBuilder<> builder(call);
  Value *pointer = thisCpuPointer(builder, call->getArgOperand(0), percpu);
  if (!pointer) return false;
  LoadInst *value = builder.CreateLoad(call->getType(), pointer);
  value->setVolatile(isVolatile);
  call->replaceAllUsesWith(value);
  call->eraseFromParent();
  return true;
}

static bool lowerPerCpuWrite(
    CallBase *call, const SmallPtrSetImpl<GlobalVariable *> &percpu,
    bool isVolatile, unsigned width) {
  Value *target = call->getArgOperand(0);
  IRBuilder<> builder(call);
  Value *pointer = nullptr;
  if (width == 8) {
    // A byte needs no stronger alignment. A loaded per-CPU base is accepted
    // only if helper 154 and the stock verifier prove its provenance.
    pointer = thisCpuPointer(builder, target, percpu);
  } else {
    auto *ge = dyn_cast<GEPOperator>(target);
    Value *base = ge ? ge->getPointerOperand() : target;
    auto *global = percpuGlobal(base, percpu);
    if (!global || global->getName() == "this_cpu_off" ||
        base->stripPointerCasts() != global ||
        getKnownAlignment(target, call->getModule()->getDataLayout(), call).value() <
            width / 8)
      return false;
    pointer = thisCpuPointer(builder, global);
    if (ge) {
      SmallVector<Value *, 4> indices(ge->idx_begin(), ge->idx_end());
      pointer = builder.CreateGEP(ge->getSourceElementType(), pointer, indices);
    }
  }
  if (!pointer) return false;
  StoreInst *store = builder.CreateStore(call->getArgOperand(1), pointer);
  store->setVolatile(isVolatile);
  store->setAlignment(Align(width / 8));
  call->eraseFromParent();
  return true;
}

static bool lowerPerCpuCmpxchg(
    CallBase *call, const SmallPtrSetImpl<GlobalVariable *> &percpu,
    unsigned width) {
  Value *target = call->getArgOperand(0);
  auto *ge = dyn_cast<GEPOperator>(target);
  Value *base = ge ? ge->getPointerOperand() : target;
  auto *global = percpuGlobal(base, percpu);
  if (!global || global->getName() == "this_cpu_off" ||
      base->stripPointerCasts() != global ||
      getKnownAlignment(target, call->getModule()->getDataLayout(), call).value() <
          width / 8)
    return false;
  IRBuilder<> builder(call);
  Value *pointer = thisCpuPointer(builder, global);
  if (ge) {
    SmallVector<Value *, 4> indices(ge->idx_begin(), ge->idx_end());
    pointer = builder.CreateGEP(ge->getSourceElementType(), pointer, indices);
  }
  Value *pair = builder.CreateAtomicCmpXchg(
      pointer, call->getArgOperand(2), call->getArgOperand(1),
      MaybeAlign(width / 8),
      AtomicOrdering::SequentiallyConsistent,
      AtomicOrdering::SequentiallyConsistent);
  Value *success = builder.CreateZExt(builder.CreateExtractValue(pair, 1),
                                     builder.getInt8Ty());
  Value *result = builder.CreateInsertValue(
      PoisonValue::get(call->getType()), success, 0);
  result = builder.CreateInsertValue(result, builder.CreateExtractValue(pair, 0), 1);
  call->replaceAllUsesWith(result);
  call->eraseFromParent();
  return true;
}

static bool lowerPerCpuCmpxchg8(
    CallBase *call, const SmallPtrSetImpl<GlobalVariable *> &percpu) {
  IRBuilder<> builder(call);
  Value *pointer = thisCpuPointer(builder, call->getArgOperand(0), percpu);
  if (!pointer) return false;
  FunctionCallee effect = call->getModule()->getOrInsertFunction(
      "bpf_ebpfos_effect_atomic_cmpxchg8",
      FunctionType::get(builder.getInt8Ty(),
                        {builder.getPtrTy(), builder.getInt32Ty(),
                         builder.getInt8Ty(), builder.getInt8Ty()}, false));
  cast<Function>(effect.getCallee())->setSection(".ksyms");
  Value *old = builder.CreateCall(effect,
      {pointer, builder.getInt32(1), call->getArgOperand(2),
       call->getArgOperand(1)});
  Value *success = builder.CreateZExt(
      builder.CreateICmpEQ(old, call->getArgOperand(2)), builder.getInt8Ty());
  Value *result = builder.CreateInsertValue(
      PoisonValue::get(call->getType()), success, 0);
  result = builder.CreateInsertValue(result, old, 1);
  call->replaceAllUsesWith(result);
  call->eraseFromParent();
  return true;
}

static bool lowerPerCpuCounterChange(
    CallBase *call, const SmallPtrSetImpl<GlobalVariable *> &percpu,
    AtomicRMWInst::BinOp operation, unsigned width) {
  Value *target = call->getArgOperand(0);
  if (call->getArgOperand(1) != target) return false;
  IRBuilder<> builder(call);
  // Preserve field offsets on named or runtime-loaded per-CPU objects.
  // Helper 154 requires stock-verifier per-CPU pointer provenance, and
  // the width-specific BPF atomic requires its alignment and write proof.
  Value *pointer = thisCpuPointer(builder, target, percpu);
  if (!pointer) return false;
  Value *one = ConstantInt::get(builder.getIntNTy(width), 1);
  builder.CreateAtomicRMW(operation, pointer, one, MaybeAlign(width / 8),
                          AtomicOrdering::SequentiallyConsistent);
  call->eraseFromParent();
  return true;
}

static bool lowerPerCpuAddValue(
    CallBase *call, const SmallPtrSetImpl<GlobalVariable *> &percpu,
    unsigned width) {
  Value *target = call->getArgOperand(0);
  auto *ge = dyn_cast<GEPOperator>(target);
  Value *base = ge ? ge->getPointerOperand() : target;
  auto *global = percpuGlobal(base, percpu);
  // Accept a named per-CPU object or one field GEP from it. A pointer loaded
  // from component state cannot be passed to the typed current-CPU helper.
  if (!global || global->getName() == "this_cpu_off" ||
      base->stripPointerCasts() != global ||
      getKnownAlignment(target, call->getModule()->getDataLayout(), call).value() <
          width / 8)
    return false;
  IRBuilder<> builder(call);
  Value *pointer = thisCpuPointer(builder, global);
  if (ge) {
    SmallVector<Value *, 4> indices(ge->idx_begin(), ge->idx_end());
    pointer = builder.CreateGEP(ge->getSourceElementType(), pointer, indices);
  }
  builder.CreateAtomicRMW(AtomicRMWInst::Add, pointer,
                          call->getArgOperand(1), MaybeAlign(width / 8),
                          AtomicOrdering::SequentiallyConsistent);
  call->eraseFromParent();
  return true;
}

static bool lowerPerCpuBitwise32(
    CallBase *call, const SmallPtrSetImpl<GlobalVariable *> &percpu,
    AtomicRMWInst::BinOp operation) {
  auto *global = percpuGlobal(call->getArgOperand(0), percpu);
  if (!global || global->getName() == "this_cpu_off" ||
      call->getArgOperand(0)->stripPointerCasts() != global ||
      call->getArgOperand(2)->stripPointerCasts() != global ||
      global->getAlign().valueOrOne().value() < 4)
    return false;
  IRBuilder<> builder(call);
  Value *pointer = thisCpuPointer(builder, global);
  builder.CreateAtomicRMW(operation, pointer, call->getArgOperand(1),
                          MaybeAlign(4), AtomicOrdering::SequentiallyConsistent);
  call->eraseFromParent();
  return true;
}

static bool lowerPerCpuOr16(
    CallBase *call, const SmallPtrSetImpl<GlobalVariable *> &percpu) {
  auto *global = percpuGlobal(call->getArgOperand(0), percpu);
  if (!global || global->getName() == "this_cpu_off" ||
      call->getArgOperand(0)->stripPointerCasts() != global ||
      call->getArgOperand(2)->stripPointerCasts() != global ||
      global->getAlign().valueOrOne().value() < 2)
    return false;
  IRBuilder<> builder(call);
  Value *pointer = thisCpuPointer(builder, global);
  FunctionType *type = FunctionType::get(builder.getVoidTy(),
      {builder.getPtrTy(), builder.getInt32Ty(), builder.getInt16Ty()}, false);
  FunctionCallee effect = call->getModule()->getOrInsertFunction(
      "bpf_ebpfos_effect_atomic_or16", type);
  cast<Function>(effect.getCallee())->setSection(".ksyms");
  builder.CreateCall(effect,
      {pointer, builder.getInt32(2), call->getArgOperand(1)});
  call->eraseFromParent();
  return true;
}

namespace {
static void describeImports(Module &module) {
  NamedMDNode *units = module.getNamedMetadata("llvm.dbg.cu");
  auto *unit = units && units->getNumOperands() ?
      dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
  if (!unit) report_fatal_error("machine imports require BTF debug metadata");
  DIBuilder debug(module, true);
  DIFile *file = unit->getFile();
  DIType *u32 = debug.createBasicType("unsigned int", 32, dwarf::DW_ATE_unsigned);
  DIType *u8 = debug.createBasicType("unsigned char", 8, dwarf::DW_ATE_unsigned_char);
  DIType *u16 = debug.createBasicType("unsigned short", 16,
                                      dwarf::DW_ATE_unsigned);
  DIType *ptr = debug.createPointerType(nullptr, 64);
  DIType *u64 = debug.createBasicType("unsigned long long", 64,
                                       dwarf::DW_ATE_unsigned);
  auto describe = [&](StringRef name, ArrayRef<Metadata *> types) {
    Function *function = module.getFunction(name);
    if (!function || function->getSubprogram()) return;
    auto *type = debug.createSubroutineType(debug.getOrCreateTypeArray(types));
    function->setSubprogram(debug.createFunction(
        file, name, name, file, 0, type, 0, DINode::FlagPrototyped,
        DISubprogram::SPFlagOptimized));
  };
  describe("bpf_ebpfos_effect_tsc", {u64, u32});
  describe("bpf_ebpfos_effect_cpu_feature", {u32, u32});
  describe("bpf_ebpfos_effect_atomic_cmpxchg8", {u8, ptr, u32, u8, u8});
  describe("bpf_ebpfos_effect_atomic_or16", {nullptr, ptr, u32, u16});
  describe("bpf_preempt_disable", {nullptr});
  describe("bpf_preempt_enable", {nullptr});
  debug.finalize();
}

struct MachineImports : PassInfoMixin<MachineImports> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    bool changed = false;
    SmallPtrSet<GlobalVariable *, 32> percpu;
    for (GlobalVariable &global : module.globals())
      if (global.getSection().starts_with(".data..percpu"))
        percpu.insert(&global);
    for (Function &function : module)
      changed |= lowerIndexedPerCpuPointers(function, percpu);
    // Resolve offset arithmetic before turning any per-CPU symbol into a
    // BTF ksym, since the original section identifies the source object.
    for (Function &function : module) {
      SmallVector<CallInst *, 4> preemptThunks;
      for (BasicBlock &block : function)
        for (Instruction &instruction : make_early_inc_range(block)) {
          auto *call = dyn_cast<CallBase>(&instruction);
          auto *assembly = call ? dyn_cast<InlineAsm>(call->getCalledOperand()) : nullptr;
          if (assembly && percpuRead64(*assembly, *call))
            changed |= lowerPerCpuAddress(call, percpu);
        }
    for (Function &function : module)
      for (BasicBlock &block : function)
        for (Instruction &instruction : make_early_inc_range(block)) {
          auto *call = dyn_cast<CallBase>(&instruction);
          auto *assembly = call ? dyn_cast<InlineAsm>(call->getCalledOperand()) : nullptr;
          if (!assembly) continue;
          if (pointerExchange64(*assembly, *call)) {
            lowerPointerExchange64(call);
            changed = true;
            continue;
          }
          if (unsignedMul32(*assembly, *call)) {
            lowerUnsignedMul32(call);
            changed = true;
            continue;
          }
          StringRef runtimeSymbol = runtimePointerSymbol(*assembly, *call);
          if (!runtimeSymbol.empty()) {
            lowerRuntimePointer(call, runtimeSymbol);
            changed = true;
            continue;
          }
          runtimeSymbol = runtimeShiftSymbol(*assembly, *call);
          if (!runtimeSymbol.empty()) {
            lowerRuntimeShift(call, runtimeSymbol);
            changed = true;
            continue;
          }
          int preemptKind = preemptCountKind(*assembly, *call);
          if (preemptKind >= 0) {
            IRBuilder<> builder(call);
            StringRef name = preemptKind ? "bpf_preempt_enable" :
                                          "bpf_preempt_disable";
            FunctionCallee effect = module.getOrInsertFunction(
                name, FunctionType::get(builder.getVoidTy(), false));
            cast<Function>(effect.getCallee())->setSection(".ksyms");
            builder.CreateCall(effect);
            if (preemptKind) {
              collectPreemptScheduleThunks(call, preemptThunks);
              call->replaceAllUsesWith(builder.getInt8(0));
            }
            call->eraseFromParent();
            changed = true;
            continue;
          }
          if (hweight64Alt(*assembly, *call) && lowerHweight64Alt(call)) {
            changed = true;
            continue;
          }
          if (getUserAsm(*assembly, *call) && lowerGetUser(call)) {
            changed = true;
            continue;
          }
          unsigned noFaultWidth = kernelNoFaultReadWidth(*assembly, *call);
          if (noFaultWidth) {
            lowerKernelNoFaultRead(cast<CallBrInst>(call), noFaultWidth);
            changed = true;
            continue;
          }
          int branchFeature = alternativeBranchFeature(*assembly, *call);
          if (branchFeature >= 0) {
            auto *branch = cast<CallBrInst>(call);
            IRBuilder<> builder(branch);
            FunctionCallee effect = module.getOrInsertFunction(
                "bpf_ebpfos_effect_cpu_feature",
                FunctionType::get(builder.getInt32Ty(), {builder.getInt32Ty()}, false));
            cast<Function>(effect.getCallee())->setSection(".ksyms");
            Value *enabled = builder.CreateCall(effect, {builder.getInt32(branchFeature)});
            builder.CreateCondBr(builder.CreateICmpNE(enabled, builder.getInt32(0)),
                                 branch->getIndirectDest(0), branch->getIndirectDest(1));
            branch->eraseFromParent();
            changed = true;
            continue;
          }
          if ((percpuRead64(*assembly, *call) ||
               percpuRead32(*assembly, *call) ||
               percpuRead16(*assembly, *call) ||
               percpuRead8(*assembly, *call)) &&
              lowerPerCpuRead(call, percpu, assembly->hasSideEffects())) {
            changed = true;
            continue;
          }
          if ((percpuWrite64(*assembly, *call) ||
               percpuWrite32(*assembly, *call) ||
               percpuWrite16(*assembly, *call) ||
               percpuWrite8(*assembly, *call)) &&
              lowerPerCpuWrite(call, percpu, assembly->hasSideEffects(),
                               percpuWrite8(*assembly, *call) ? 8 :
                               percpuWrite16(*assembly, *call) ? 16 :
                               percpuWrite32(*assembly, *call) ? 32 : 64)) {
            changed = true;
            continue;
          }
          if ((percpuCmpxchg32(*assembly, *call) ||
               percpuCmpxchg64(*assembly, *call)) &&
              lowerPerCpuCmpxchg(call, percpu,
                  call->getType()->getStructElementType(1)->getIntegerBitWidth())) {
            changed = true;
            continue;
          }
          if (percpuCmpxchg8(*assembly, *call) &&
              lowerPerCpuCmpxchg8(call, percpu)) {
            changed = true;
            continue;
          }
          if ((percpuInc32Loaded(*assembly, *call) ||
               percpuDec32(*assembly, *call) ||
               percpuDec64(*assembly, *call) ||
               percpuInc64(*assembly, *call)) &&
              lowerPerCpuCounterChange(
                  call, percpu,
                  (percpuInc32Loaded(*assembly, *call) ||
                   percpuInc64(*assembly, *call)) ? AtomicRMWInst::Add :
                                                   AtomicRMWInst::Sub,
                  (percpuInc32Loaded(*assembly, *call) ||
                   percpuDec32(*assembly, *call)) ? 32 : 64)) {
            changed = true;
            continue;
          }
          if ((percpuAnd32(*assembly, *call) ||
               percpuOr32(*assembly, *call)) &&
              lowerPerCpuBitwise32(
                  call, percpu, percpuOr32(*assembly, *call) ?
                  AtomicRMWInst::Or : AtomicRMWInst::And)) {
            changed = true;
            continue;
          }
          if (percpuOr16(*assembly, *call) &&
              lowerPerCpuOr16(call, percpu)) {
            changed = true;
            continue;
          }
          if ((percpuAdd64(*assembly, *call) || percpuAdd32(*assembly, *call)) &&
              lowerPerCpuAddValue(call, percpu,
                  call->getArgOperand(1)->getType()->getIntegerBitWidth())) {
            changed = true;
            continue;
          }
          int feature = alternativeMoveFeature(*assembly, *call);
          if (feature >= 0) {
            IRBuilder<> builder(call);
            FunctionCallee effect = module.getOrInsertFunction(
                "bpf_ebpfos_effect_cpu_feature",
                FunctionType::get(builder.getInt32Ty(), {builder.getInt32Ty()}, false));
            cast<Function>(effect.getCallee())->setSection(".ksyms");
            Value *enabled = builder.CreateCall(effect, {builder.getInt32(feature)});
            Value *result = builder.CreateSelect(
                builder.CreateICmpNE(enabled, builder.getInt32(0)),
                call->getArgOperand(2), call->getArgOperand(1));
            call->replaceAllUsesWith(result);
            call->eraseFromParent();
            changed = true;
            continue;
          }
          int ordered = tscKind(*assembly, *call);
          if (ordered < 0) continue;
          IRBuilder<> builder(call);
          FunctionCallee effect = module.getOrInsertFunction(
              "bpf_ebpfos_effect_tsc",
              FunctionType::get(builder.getInt64Ty(), {builder.getInt32Ty()}, false));
          cast<Function>(effect.getCallee())->setSection(".ksyms");
          Value *cycles = builder.CreateCall(effect, {builder.getInt32(ordered)});
          Value *low = builder.CreateZExt(
              builder.CreateTrunc(cycles, builder.getInt32Ty()), builder.getInt64Ty());
          Value *high = builder.CreateLShr(cycles, builder.getInt64(32));
          Value *result = builder.CreateInsertValue(PoisonValue::get(call->getType()), low, 0);
          result = builder.CreateInsertValue(result, high, 1);
          call->replaceAllUsesWith(result);
          call->eraseFromParent();
          changed = true;
        }
      removePreemptScheduleThunks(preemptThunks);
    }
    if (changed) describeImports(module);
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "u-machine-imports", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "u-machine-imports") return false;
                  passes.addPass(MachineImports());
                  return true;
                });
          }};
}
