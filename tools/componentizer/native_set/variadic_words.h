// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/TargetParser/Triple.h"
#include <map>
#include <string>

namespace ebpfos::native_set {
// Recover only the compiler's complete, local SysV GP frame. Values stay
// LLVM values: pointer words never become integer addresses. This reader
// adds no contract to the old call and does not change its instructions.
struct VariadicWords {
  llvm::CallInst *call = nullptr;
  llvm::SmallVector<llvm::Value *> arguments;
  unsigned fixed = 0;
  unsigned dynamicStrings = 0;
  std::string profile, reason;
  std::string format;
};
// Integer, byte and C-string printf conversions only. Pointer extensions,
// positional formats, floating point and %n require other argument contracts.
inline bool variadicFormatMatches(llvm::StringRef format, llvm::StringRef profile) {
  size_t argument = 0;
  auto consume = [&](char kind) { return argument < profile.size() && profile[argument++] == kind; };
  for (size_t i = 0; i < format.size(); ++i) {
    if (format[i] != '%') continue;
    if (++i == format.size()) return false;
    if (format[i] == '%') continue;
    while (i < format.size() && llvm::StringRef("-+ #0").contains(format[i])) ++i;
    if (i < format.size() && format[i] == '*') { if (!consume('w')) return false; ++i; }
    else while (i < format.size() && format[i] >= '0' && format[i] <= '9') ++i;
    if (i < format.size() && format[i] == '.') {
      ++i;
      if (i < format.size() && format[i] == '*') { if (!consume('w')) return false; ++i; }
      else while (i < format.size() && format[i] >= '0' && format[i] <= '9') ++i;
    }
    bool qualified = false;
    if (i < format.size() && llvm::StringRef("hlztL").contains(format[i])) {
      char length = format[i++]; qualified = true;
      if (i < format.size() && (length == 'h' || length == 'l') && format[i] == length) ++i;
    }
    if (i == format.size()) return false;
    if (llvm::StringRef("diouxX").contains(format[i])) { if (!consume('w')) return false; }
    else if (format[i] == 'c' && !qualified) { if (!consume('w')) return false; }
    else if (format[i] == 's' && !qualified) { if (!consume('s')) return false; }
    else return false;
  }
  return argument == profile.size();
}
inline VariadicWords describeVariadicWords(VariadicWords result,
    llvm::SmallVector<llvm::Value *> values, unsigned maximum, bool direct = false) {
  using namespace llvm;
  auto refuse = [&](StringRef why) { result.reason = why.str(); return result; };
  if (values.size() > maximum) return refuse("more than " + std::to_string(maximum) + " physical C arguments");
  for (unsigned i = result.fixed; i < values.size(); ++i) {
    Value *value = values[i];
    // Direct C calls retain default-promoted int operands. The fixed word
    // interface carries their low 32 bits in an i64, as the existing SysV
    // frame lowering does. Do not reinterpret pointers or accept FP/records.
    if (value->getType()->isIntegerTy(64) || (direct && value->getType()->isIntegerTy(32))) result.profile += "w";
    else if (value->getType()->isPointerTy() && value->getType()->getPointerAddressSpace() == 0) {
      auto *global = dyn_cast<GlobalVariable>(getUnderlyingObject(value));
      StringRef text;
      auto *data = global && global->hasInitializer() ? dyn_cast<ConstantDataArray>(global->getInitializer()) : nullptr;
      // A literal %s conversion determines the pointer's call ABI. The
      // exported textN__str formal still requires the stock verifier's
      // constant, NUL-terminated string proof at every outgoing call. Do not
      // decide that proof here or encode a dynamic pointer as an integer.
      if (!global || !global->isConstant() || !data || !data->isCString() || !getConstantStringInfo(value, text))
        ++result.dynamicStrings;
      result.profile += "s";
    } else return refuse("non-word variadic argument");
  }
  result.arguments = std::move(values);
  unsigned formatIndex = result.fixed - 1;
  if (!result.arguments[formatIndex]->getType()->isPointerTy())
    return refuse("last fixed argument is not a format pointer");
  auto *formatGlobal = dyn_cast<GlobalVariable>(getUnderlyingObject(result.arguments[formatIndex]));
  auto *formatData = formatGlobal && formatGlobal->hasInitializer() ?
      dyn_cast<ConstantDataArray>(formatGlobal->getInitializer()) : nullptr;
  StringRef format;
  if (!formatGlobal || !formatGlobal->isConstant() || !formatData || !formatData->isCString() ||
      !getConstantStringInfo(result.arguments[formatIndex], format)) return refuse("format is not a literal C string");
  result.format = format.str();
  if (!variadicFormatMatches(format, result.profile)) return refuse("format requires another argument contract");
  return result;
}
inline VariadicWords recoverDirectVariadicWords(llvm::CallInst &call, unsigned maximum) {
  using namespace llvm;
  VariadicWords result; result.call = &call;
  auto refuse = [&](StringRef why) { result.reason = why.str(); return result; };
  auto *callee = call.getCalledFunction();
  auto &layout = call.getModule()->getDataLayout();
  Triple target(call.getModule()->getTargetTriple());
  if (!callee || !callee->isVarArg() || !callee->arg_size() || callee->arg_size() > 4 ||
      call.getFunctionType() != callee->getFunctionType() ||
      callee->getCallingConv() != CallingConv::C || call.getCallingConv() != CallingConv::C ||
      callee->getAddressSpace() || callee->hasFnAttribute(Attribute::Naked) ||
      call.isMustTailCall() || call.hasOperandBundles() || call.arg_size() < callee->arg_size() ||
      target.getArch() != Triple::x86_64 || !target.isOSLinux() ||
      !layout.isLittleEndian() || layout.getPointerSizeInBits(0) != 64)
    return refuse("unsupported direct variadic interface");
  for (unsigned index = 0; index < call.arg_size(); ++index)
    for (auto kind : {Attribute::ByVal, Attribute::ByRef, Attribute::InAlloca, Attribute::Preallocated,
                      Attribute::StructRet, Attribute::InReg, Attribute::Nest, Attribute::SwiftSelf,
                      Attribute::SwiftError})
      if (call.paramHasAttr(index, kind) || (index < callee->arg_size() && callee->hasParamAttribute(index, kind)))
        return refuse("unsupported direct variadic argument ABI");
  result.fixed = callee->arg_size();
  return describeVariadicWords(std::move(result), {call.args().begin(), call.args().end()}, maximum, true);
}
inline VariadicWords recoverVariadicWords(llvm::CallInst &call, unsigned maximum = 5) {
  using namespace llvm;
  if (auto *callee = call.getCalledFunction(); callee && callee->isVarArg())
    return recoverDirectVariadicWords(call, maximum);
  VariadicWords result; result.call = &call;
  auto refuse = [&](StringRef why) { result.reason = why.str(); return result; };
  auto *callee = call.getCalledFunction();
  if (!callee || !callee->hasFnAttribute("ebpfos.varargs") ||
      callee->getFnAttribute("ebpfos.varargs").getValueAsString() !=
          "sysv-x86_64-gp6-overflow8" || call.getCallingConv() != CallingConv::C ||
      call.isMustTailCall() || call.hasOperandBundles() ||
      call.arg_size() < 2 || call.arg_size() > 5)
    return refuse("unsupported variadic interface");
  result.fixed = call.arg_size() - 1;
  auto *list = dyn_cast<AllocaInst>(call.getArgOperand(result.fixed)->stripPointerCasts());
  auto *record = list ? dyn_cast<StructType>(list->getAllocatedType()) : nullptr;
  if (!record || record->getNumElements() != 4 ||
      !record->getElementType(0)->isIntegerTy(32) ||
      !record->getElementType(1)->isIntegerTy(32) ||
      !(record->getElementType(2)->isPointerTy() && record->getElementType(2)->getPointerAddressSpace() == 0) ||
      !(record->getElementType(3)->isPointerTy() && record->getElementType(3)->getPointerAddressSpace() == 0))
    return refuse("missing local GP list");
  const auto &layout = call.getModule()->getDataLayout();
  if (!layout.isLittleEndian() || layout.getPointerSizeInBits(0) != 64 ||
      layout.getTypeAllocSize(record) != 24)
    return refuse("non-SysV GP layout");
  auto stores = [&](AllocaInst *allocation, std::map<int64_t, StoreInst *> &out) {
    if (!allocation) return false;
    SmallVector<Value *> pending{allocation}; SmallPtrSet<Value *, 16> seen;
    while (!pending.empty()) {
      Value *value = pending.pop_back_val();
      if (!seen.insert(value).second) continue;
      for (User *user : value->users()) {
        if (isa<GetElementPtrInst>(user) || isa<BitCastInst>(user)) {
          pending.push_back(cast<Value>(user)); continue;
        }
        if (auto *intrinsic = dyn_cast<IntrinsicInst>(user);
            intrinsic && (intrinsic->isLifetimeStartOrEnd() || isa<DbgInfoIntrinsic>(intrinsic))) continue;
        if (user == &call && value == list) continue;
        auto *store = dyn_cast<StoreInst>(user);
        if (!store || store->isVolatile() || store->isAtomic() ||
            store->getParent() != call.getParent() || !store->comesBefore(&call)) return false;
        // The save areas' only escape is their address in this same list.
        if (store->getValueOperand() == value) {
          int64_t offset = 0;
          auto *base = GetPointerBaseWithConstantOffset(store->getPointerOperand(), offset, layout);
          if (allocation == list || base != list || (offset != 8 && offset != 16)) return false;
          continue;
        }
        int64_t offset = 0;
        auto *base = GetPointerBaseWithConstantOffset(store->getPointerOperand(), offset, layout);
        if (base != allocation || !out.emplace(offset, store).second) return false;
      }
    }
    return true;
  };
  std::map<int64_t, StoreInst *> state;
  if (!stores(list, state) || state.size() != 4 || !state.count(0) ||
      !state.count(4) || !state.count(8) || !state.count(16))
    return refuse("escaped or multiply written GP list");
  auto *gp = dyn_cast<ConstantInt>(state[0]->getValueOperand());
  auto *fp = dyn_cast<ConstantInt>(state[4]->getValueOperand());
  if (!gp || !fp || !gp->equalsInt(result.fixed * 8) || !fp->equalsInt(48))
    return refuse("unknown GP offsets");
  auto *overflow = dyn_cast<AllocaInst>(state[8]->getValueOperand()->stripPointerCasts());
  auto *saved = dyn_cast<AllocaInst>(state[16]->getValueOperand()->stripPointerCasts());
  std::map<int64_t, StoreInst *> registers, tail;
  if (!stores(saved, registers) || !stores(overflow, tail))
    return refuse("escaped or multiply written GP save area");
  if (registers.size() < result.fixed || registers.size() > 6 ||
      (!tail.empty() && registers.size() != 6)) return refuse("incomplete GP save area");
  SmallVector<Value *> values;
  for (unsigned i = 0; i < registers.size(); ++i) {
    if (!registers.count(i * 8)) return refuse("noncontiguous GP save area");
    Value *value = registers[i * 8]->getValueOperand();
    if (i < result.fixed) {
      // These slots are skipped by va_start; actual fixed arguments come
      // from the source call, and remain subject to the native prototype.
      values.push_back(call.getArgOperand(i));
    } else values.push_back(value);
  }
  for (unsigned i = 0; i < tail.size(); ++i) {
    if (!tail.count(i * 8)) return refuse("noncontiguous GP overflow area");
    values.push_back(tail[i * 8]->getValueOperand());
  }
  for (unsigned i = 0; i < result.fixed; ++i) {
    auto *base = getUnderlyingObject(values[i]);
    if (base == list || base == saved || base == overflow) return refuse("fixed argument aliases GP frame");
  }
  return describeVariadicWords(std::move(result), std::move(values), maximum);
}
// A source select between two complete immutable literals is a finite call
// choice. The noundef format promise makes observing its condition safe; an
// unknown arm, interior pointer or mismatched argument profile stays refused.
inline llvm::SmallVector<VariadicWords,2> finiteVariadicWords(const VariadicWords &words) {
  using namespace llvm;
  if(words.reason!="format is not a literal C string" || !words.fixed || words.arguments.empty() ||
      !words.call->paramHasAttr(words.fixed-1,Attribute::NoUndef))return {};
  auto *choice=dyn_cast<SelectInst>(words.arguments[words.fixed-1]);
  if(!choice || isa<UndefValue>(choice->getCondition()))return {};
  SmallVector<VariadicWords,2> result;
  for(Value *value:{choice->getTrueValue(),choice->getFalseValue()}) {
    int64_t offset=0;
    auto *global=dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(
        value,offset,words.call->getModule()->getDataLayout()));
    auto *data=global && global->hasInitializer()?dyn_cast<ConstantDataArray>(global->getInitializer()):nullptr;
    StringRef format;
    if(!global || !global->isConstant() || !global->hasDefinitiveInitializer() ||
        !global->hasGlobalUnnamedAddr() || offset || !data || !data->isCString() ||
        !getConstantStringInfo(value,format) || !variadicFormatMatches(format,words.profile))return {};
    auto arm=words;arm.arguments[words.fixed-1]=value;arm.format=format.str();arm.reason.clear();
    result.push_back(std::move(arm));
  }
  return result;
}
} // namespace ebpfos::native_set
