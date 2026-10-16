// SPDX-License-Identifier: GPL-2.0-only
// Retain an init/exit body only when none of its executable dependencies expire.
#include "declarations.h"
#include "debug_scalar_arguments.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <fstream>
using namespace llvm;

static bool expires(StringRef section) {
  return section.starts_with(".init") || section.starts_with(".exit") ||
      section.starts_with(".meminit") || section.starts_with(".memexit") ||
      section.starts_with(".discard");
}
static bool primitive(Type *type, bool result=false) {
  return (result && type->isVoidTy()) ||
      (type->isPointerTy() && !type->getPointerAddressSpace()) ||
      (type->isIntegerTy() && type->getIntegerBitWidth()<=64);
}
static bool description(Type *physical, DIType *source) {
  SmallPtrSet<DIType *,8> seen;
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(source)) {
    unsigned tag=derived->getTag();
    if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
        tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
    if(!seen.insert(source).second)return false;
    source=derived->getBaseType();
  }
  if(physical->isVoidTy())return !source;
  if(auto *pointer=dyn_cast_or_null<DIDerivedType>(source))
    return physical->isPointerTy() && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
        pointer->getSizeInBits()==64;
  if(!physical->isIntegerTy() || !source)return false;
  auto *basic=dyn_cast<DIBasicType>(source);
  auto *enumeration=dyn_cast<DICompositeType>(source);
  if((!basic || (basic->getEncoding()!=dwarf::DW_ATE_signed && basic->getEncoding()!=dwarf::DW_ATE_unsigned &&
      basic->getEncoding()!=dwarf::DW_ATE_signed_char && basic->getEncoding()!=dwarf::DW_ATE_unsigned_char &&
      basic->getEncoding()!=dwarf::DW_ATE_boolean)) &&
      (!enumeration || enumeration->getTag()!=dwarf::DW_TAG_enumeration_type))return false;
  return source->getSizeInBits()==physical->getIntegerBitWidth() ||
      (basic && basic->getEncoding()==dwarf::DW_ATE_boolean && source->getSizeInBits()==8 && physical->isIntegerTy(1));
}

// Inspect real operands, including constant expressions and live data
// initializers. An unknown definition cannot establish a dependency lifetime.
// Existing live functions retain their existing lifetime; their code is not
// copied or changed. An init/exit callee is never retained transitively.
static bool live(Value *value, SmallPtrSetImpl<Value *> &seen,
                 std::string &reason) {
  if(!seen.insert(value).second)return true;
  if(isa<InlineAsm>(value) || isa<BlockAddress>(value) || isa<GlobalAlias>(value) ||
      isa<GlobalIFunc>(value)) {
    reason="unresolved assembly, block address, alias or ifunc dependency";return false;
  }
  if(auto *object=dyn_cast<GlobalObject>(value)) {
    if(expires(object->getSection())) {
      reason="expired dependency: "+object->getName().str()+" ("+object->getSection().str()+")";
      return false;
    }
    if(auto *function=dyn_cast<Function>(object)) {
      if(function->isIntrinsic())return true;
      if(!function->isDeclaration())return true;
    } else if(auto *global=dyn_cast<GlobalVariable>(object)) {
      if(global->hasInitializer())return live(global->getInitializer(),seen,reason);
    }
    reason="unknown dependency lifetime: "+object->getName().str();return false;
  }
  if(auto *constant=dyn_cast<Constant>(value))
    for(Value *operand:constant->operands())if(!live(operand,seen,reason))return false;
  return true;
}

int main(int argc,char **argv) {
  if(argc!=5) {
    errs()<<"usage: export-retained-code NATIVE_BC REQUESTS_DEF OUTPUT_BC EXPORTS_DEF\n";
    return 2;
  }
  LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print("export-retained-code",errs());return 1;}
  auto requests=ebpfos::native_set::read(argv[2]);
  std::ofstream fragment(argv[4]);if(!fragment)return 1;
  DIBuilder debug(*module,true);json::Array rows;unsigned count=0;
  for(auto &[source,name]:requests.sources) {
    json::Object row{{"function",source},{"native",name}};
    auto refuse=[&](StringRef why){row["status"]="refused";row["reason"]=why.str();};
    auto *body=module->getFunction(name);auto *scope=body?body->getSubprogram():nullptr;
    SmallVector<DILocalVariable *,5> variables(body?body->arg_size():0,nullptr);
    bool valid=body && !body->isDeclaration() && scope && scope->getType() &&
        scope->getType()->getTypeArray().size()==body->arg_size()+1 &&
        body->getCallingConv()==CallingConv::C && !body->isVarArg() && body->arg_size()<=5 &&
        !body->getAddressSpace() && !body->hasFnAttribute(Attribute::Naked) &&
        !body->hasPrefixData() && !body->hasPrologueData() && !body->hasPersonalityFn() &&
        primitive(body->getReturnType(),true);
    if(valid)for(Argument &argument:body->args())valid&=primitive(argument.getType());
    if(valid)for(unsigned index:body->getAttributes().indexes())
      for(Attribute attribute:body->getAttributes().getAttributes(index))
        if(attribute.hasAttribute(Attribute::ByVal) || attribute.hasAttribute(Attribute::ByRef) ||
            attribute.hasAttribute(Attribute::StructRet) || attribute.hasAttribute(Attribute::InAlloca) ||
            attribute.hasAttribute(Attribute::Preallocated) || attribute.hasAttribute(Attribute::InReg) ||
            attribute.hasAttribute(Attribute::Nest) || attribute.hasAttribute(Attribute::SwiftSelf) ||
            attribute.hasAttribute(Attribute::SwiftError))valid=false;
    if(valid)for(Instruction &instruction:instructions(body))
      if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction)) {
        auto *variable=value->getVariable();unsigned index=variable->getArg();
        if(variable->getScope()!=scope || !index)continue;
        if(index>variables.size() || (variables[index-1] && variables[index-1]!=variable))valid=false;
        else variables[index-1]=variable;
      }
    for(auto *variable:variables)valid&=variable!=nullptr;
    if(valid) {
      auto types=scope->getType()->getTypeArray();
      valid&=description(body->getReturnType(),types[0]);
      for(Argument &argument:body->args()) {
        unsigned index=argument.getArgNo();bool witness=false;
        valid&=variables[index]->getType()==types[index+1] && description(argument.getType(),types[index+1]);
        for(Instruction &instruction:body->getEntryBlock())
          if(auto *value=dyn_cast<DbgValueInst>(&instruction))
            if(!isa<DbgAssignIntrinsic>(value) && value->getVariable()==variables[index] &&
                value->getNumVariableLocationOps()==1 && value->getValue()==&argument &&
                (value->getExpression()->getNumElements()==0 ||
                 ebpfos::native_set::booleanDescription(*value,argument)))witness=true;
        valid&=witness;
      }
    }
    if(!valid)refuse("missing ordinary complete C interface");
    else if(!expires(body->getSection()))refuse("body already has a live lifetime");
    else if(module->getNamedValue("__ebpfos_native_live_"+name))refuse("export already exists");
    else {
      SmallPtrSet<Value *,32> seen;std::string reason;
      for(Instruction &instruction:instructions(body)) {
        if(isa<DbgInfoIntrinsic>(instruction))continue;
        // Boot-only code can write storage whose permissions later change.
        // Retain only local stores and effects delegated to existing live
        // APIs; do not give a former init body new global write authority.
        if(instruction.mayWriteToMemory()) {
          if(auto *store=dyn_cast<StoreInst>(&instruction)) {
            if(!isa<AllocaInst>(getUnderlyingObject(store->getPointerOperand())))
              reason="nonlocal write in expiring body";
          } else if(auto *call=dyn_cast<CallBase>(&instruction)) {
            if(call->getCalledFunction() && call->getCalledFunction()->isIntrinsic())
              reason="memory-writing intrinsic in expiring body";
          } else reason="unsupported memory effect in expiring body";
          if(!reason.empty())break;
        }
        for(Value *operand:instruction.operands())
          if(!live(operand,seen,reason))break;
        if(!reason.empty())break;
      }
      if(!reason.empty())refuse(reason);
      else {
        std::string symbol="__ebpfos_native_live_"+name;
        auto *entry=Function::Create(body->getFunctionType(),GlobalValue::ExternalLinkage,symbol,module.get());
        ValueToValueMapTy values;
        for(Argument &argument:body->args())values[&argument]=entry->getArg(argument.getArgNo());
        SmallVector<ReturnInst *,8> returns;
        CloneFunctionInto(entry,body,values,CloneFunctionChangeType::LocalChangesOnly,returns);
        stripDebugInfo(*entry);entry->setCallingConv(body->getCallingConv());
        entry->setAttributes(body->getAttributes());entry->setAlignment(body->getAlign());
        entry->setSection(".text."+symbol);entry->setComdat(nullptr);
        entry->removeFnAttr(Attribute::AlwaysInline);entry->addFnAttr(Attribute::NoInline);
        auto *entryScope=debug.createFunction(scope->getScope(),symbol,symbol,scope->getFile(),
            scope->getLine(),scope->getType(),scope->getScopeLine(),scope->getFlags(),
            DISubprogram::SPFlagDefinition|DISubprogram::SPFlagOptimized,
            nullptr,nullptr,nullptr,scope->getAnnotations());
        entryScope->replaceUnit(scope->getUnit());entry->setSubprogram(entryScope);
        auto *location=DILocation::get(context,scope->getLine(),0,entryScope);
        for(Instruction &instruction:instructions(entry))instruction.setDebugLoc(location);
        SmallVector<Metadata *,5> parameters;
        for(Argument &argument:entry->args()) {
          auto *original=variables[argument.getArgNo()];argument.setName(original->getName());
          auto *variable=DILocalVariable::get(context,entryScope,original->getName(),scope->getFile(),
              scope->getLine(),original->getType(),argument.getArgNo()+1,DINode::FlagArtificial,
              original->getAlignInBits(),original->getAnnotations());
          parameters.push_back(variable);
          debug.insertDbgValueIntrinsic(&argument,variable,debug.createExpression(),location,
              &*entry->getEntryBlock().getFirstInsertionPt());
        }
        entryScope->replaceRetainedNodes(debug.getOrCreateArray(parameters));
        appendToCompilerUsed(*module,{entry});
        fragment<<"NATIVE_FUNCTION("<<source<<", "<<symbol<<", "
            <<requests.entries.at(name).arguments.back()<<")\n";
        for(auto contract:requests.contracts)if(contract.arguments[0]==name) {
          fragment<<contract.macro<<'('<<symbol;
          for(unsigned i=1;i<contract.arguments.size();++i) {
            fragment<<", ";
            if(i==2 && (contract.macro=="NATIVE_ARG" || contract.macro=="NATIVE_POINTEE_TAG"))
              fragment<<'"'<<contract.arguments[i]<<'"';
            else fragment<<contract.arguments[i];
          }
          fragment<<")\n";
        }
        row["status"]="exported";row["export"]=symbol;++count;
      }
    }
    rows.push_back(std::move(row));
  }
  debug.finalize();if(verifyModule(*module,&errs()))return 1;
  std::error_code ec;raw_fd_ostream output(argv[3],ec,sys::fs::OF_None);if(ec)return 1;
  WriteBitcodeToFile(*module,output);
  outs()<<formatv("{0:2}\n",json::Value(json::Object{{"exported",count},{"entries",std::move(rows)}}));
}
