// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_direction_flag.h"
#include "llvm/DebugInfo/DWARF/DWARFContext.h"
#include "llvm/BinaryFormat/Dwarf.h"

namespace asm_lifter {
inline std::string fullRegister(StringRef constraint) {
  if (!constraint.consume_front("{") || !constraint.consume_back("}")) return {};
  std::string name=constraint.upper();
  auto reg=machineRegister(name);if (!reg) return {};
  static const char *base[]={"RAX","RCX","RDX","RBX","RSP","RBP","RSI","RDI"};
  return reg->index<8?base[reg->index]:"R"+std::to_string(reg->index);
}
inline bool inlineABI(CallBase &call,FunctionRegisterABI &abi) {
  auto *assembly=dyn_cast<InlineAsm>(call.getCalledOperand());
  if (!assembly || !isa<CallInst>(call)) return false;
  for (auto &constraint:assembly->ParseConstraints()) {
    if (constraint.Type==InlineAsm::isClobber) continue;
    if (constraint.isIndirect || constraint.isMultipleAlternative || constraint.Codes.size()!=1) return false;
    StringRef code=constraint.Codes.front();std::string name=fullRegister(code);
    if (constraint.Type==InlineAsm::isOutput) {
      if (name.empty()) return false;abi.outputs.push_back(name);
    } else {
      unsigned argument=abi.inputs.size();
      if (argument>=call.arg_size()) return false;
      if (auto *constant=dyn_cast<ConstantInt>(call.getArgOperand(argument)))
        if (acceptsImmediate(code,constant->getValue())) {
          abi.encodingInputs.insert(argument);abi.inputs.emplace_back();continue;
        }
      if (name.empty()) {
        unsigned index=0;if (code.getAsInteger(10,index) || index>=abi.outputs.size()) return false;
        name=abi.outputs[index];
      }
      abi.inputs.push_back(name);
    }
  }
  return abi.inputs.size()==call.arg_size();
}
inline bool cABI(Function &function,FunctionRegisterABI &abi) {
  if (function.getCallingConv()!=CallingConv::C || function.isVarArg() || function.arg_size()>6 ||
      function.hasFnAttribute("ebpfos.asm.register-abi")) return false;
  auto scalar=[](Type *type) {
    return (type->isIntegerTy() && type->getIntegerBitWidth()<=64) ||
        (type->isPointerTy() && !type->getPointerAddressSpace());
  };
  if ((!function.getReturnType()->isVoidTy() && !scalar(function.getReturnType())) ||
      llvm::any_of(function.args(),[&](Argument &arg) {
        if (!scalar(arg.getType())) return true;
        for (auto attribute:{Attribute::ByVal,Attribute::StructRet,Attribute::InAlloca,
            Attribute::ByRef,Attribute::Preallocated,Attribute::Nest,Attribute::SwiftSelf,
            Attribute::SwiftError,Attribute::InReg})
          if (function.hasParamAttribute(arg.getArgNo(),attribute)) return true;
        return false;
      })) return false;
  static const char *arguments[]={"RDI","RSI","RDX","RCX","R8","R9"};
  for (unsigned i=0;i<function.arg_size();++i) abi.inputs.push_back(arguments[i]);
  if (!function.getReturnType()->isVoidTy()) abi.outputs.push_back("RAX");
  abi.directionFlagClear=true;
  return true;
}
inline void debugInfo(Function &function,const object::ObjectFile &object,
    std::optional<object::SymbolRef> symbol,DISubroutineType *prototype=nullptr) {
  DILineInfo line;
  if (symbol) {
    auto dwarf=DWARFContext::create(object);
    auto section=cantFail(symbol->getSection());
    line=dwarf->getLineInfoForAddress({cantFail(symbol->getAddress()),section->getIndex()},
        DILineInfoSpecifier(DILineInfoSpecifier::FileLineInfoKind::AbsoluteFilePath));
  }
  DIBuilder debug(*function.getParent());
  auto *file=debug.createFile(line.FileName,"");
  auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C,file,"eBPFOS LLVM MC assembly lifter",false,"",0);
  SmallVector<Metadata *> types;
  std::function<DIType *(Type *)> type=[&](Type *value)->DIType * {
    if (value->isVoidTy()) return nullptr;
    if (value->isIntegerTy()) return debug.createBasicType("unsigned register",value->getIntegerBitWidth(),dwarf::DW_ATE_unsigned);
    if (value->isPointerTy()) return debug.createPointerType(nullptr,64);
    if (auto *structure=dyn_cast<StructType>(value)) {
      SmallVector<Metadata *> members;
      auto *layout=function.getParent()->getDataLayout().getStructLayout(structure);
      for (unsigned i=0;i<structure->getNumElements();++i) {
        Type *element=structure->getElementType(i);
        members.push_back(debug.createMemberType(file,"register"+std::to_string(i),file,line.Line,
            function.getParent()->getDataLayout().getTypeSizeInBits(element),
            function.getParent()->getDataLayout().getABITypeAlign(element).value()*8,
            layout->getElementOffsetInBits(i),DINode::FlagZero,type(element)));
      }
      return debug.createStructType(file,"asm_register_results",file,line.Line,layout->getSizeInBits(),
          layout->getAlignment().value()*8,DINode::FlagZero,nullptr,debug.getOrCreateArray(members));
    }
    return nullptr;
  };
  // Opaque LLVM pointers cannot recover C pointee types. Keep the original
  // declaration's debug prototype, including void/incomplete pointees; never
  // manufacture a buffer type to make a global function pass admission.
  if (prototype && prototype->getTypeArray().size()==function.arg_size()+1) {
    for (auto *original:prototype->getTypeArray()) types.push_back(original);
  } else {
    types.push_back(type(function.getReturnType()));
    for (auto &arg:function.args()) types.push_back(type(arg.getType()));
  }
  auto *subroutine=debug.createSubroutineType(debug.getOrCreateTypeArray(types));
  auto *subprogram=debug.createFunction(unit,function.getName(),function.getName(),file,line.Line,
      subroutine,line.Line,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
  function.setSubprogram(subprogram);
  for (auto &arg:function.args()) {
    std::string name="arg"+std::to_string(arg.getArgNo());arg.setName(name);
    auto *parameter=debug.createParameterVariable(subprogram,name,arg.getArgNo()+1,
        file,line.Line,cast_or_null<DIType>(types[arg.getArgNo()+1]),true);
    debug.insertDbgValueIntrinsic(&arg,parameter,debug.createExpression(),
        DILocation::get(function.getContext(),line.Line,0,subprogram),
        &*function.getEntryBlock().getFirstInsertionPt());
  }
  for (auto &block:function) for (auto &instruction:block)
    instruction.setDebugLoc(DILocation::get(function.getContext(),line.Line,0,subprogram));
  debug.finalize();
}
} // namespace asm_lifter
