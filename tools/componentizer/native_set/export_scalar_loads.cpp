// SPDX-License-Identifier: GPL-2.0-only
// Give an optimized scalar-load projection its own checked C prototype.
// Original native functions are retained without changing their instructions.
#include "declarations.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/Local.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <fstream>
using namespace llvm;
static bool primitive(Type *t, bool result=false) {
  return (result && t->isVoidTy()) || t->isPointerTy() ||
      (t->isIntegerTy() && t->getIntegerBitWidth()<=64);
}
static bool annotated(DIType *type) {
  std::set<DIType *> seen;
  while(type && seen.insert(type).second) {
    if(auto *d=dyn_cast<DIDerivedType>(type)) {
      if(!d->getAnnotations().empty())return true;
      type=d->getBaseType();
    } else {
      auto *c=dyn_cast<DICompositeType>(type);
      return c && !c->getAnnotations().empty();
    }
  }
  return false;
}
static bool ordinary(AttributeList attrs) {
  for(unsigned index:attrs.indexes())for(Attribute attr:attrs.getAttributes(index))
    if(attr.hasAttribute(Attribute::ByVal) || attr.hasAttribute(Attribute::ByRef) ||
       attr.hasAttribute(Attribute::StructRet) || attr.hasAttribute(Attribute::InAlloca) ||
       attr.hasAttribute(Attribute::Preallocated) || attr.hasAttribute(Attribute::InReg) ||
       attr.hasAttribute(Attribute::Nest) || attr.hasAttribute(Attribute::SwiftSelf) ||
       attr.hasAttribute(Attribute::SwiftError))return false;
  return true;
}
struct Projection { Argument *argument; SmallVector<LoadInst *,4> loads; int64_t offset=0; };
// The complete use graph must be loads of one scalar cell. No escape, store,
// integer/pointer conversion, volatile/atomic observation or dynamic address.
static bool project(Argument &argument, Type *scalar, const DataLayout &layout, Projection &p) {
  if(!argument.getType()->isPointerTy() || !scalar->isIntegerTy() ||
      scalar->getIntegerBitWidth()>64 || !scalar->getIntegerBitWidth())return false;
  SmallVector<Value *,8> pending{&argument}; SmallPtrSet<Value *,8> seen;
  p.argument=&argument;
  while(!pending.empty()) {
    Value *value=pending.pop_back_val(); if(!seen.insert(value).second)continue;
    for(User *user:value->users()) {
      if(isa<DbgInfoIntrinsic>(user))continue;
      if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        if(gep->getPointerOperand()!=value || !gep->hasAllConstantIndices())return false;
        pending.push_back(gep); continue;
      }
      auto *load=dyn_cast<LoadInst>(user);
      if(!load || load->getPointerOperand()!=value || load->isVolatile() ||
          load->isAtomic() || load->getType()!=scalar)return false;
      int64_t offset=0;
      if(GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,layout)!=&argument ||
          offset<0 || (!p.loads.empty() && offset!=p.offset))return false;
      p.offset=offset; p.loads.push_back(load);
    }
  }
  if(p.loads.empty())return false;
  // Moving the scalar observation to a call argument must not move it
  // across an aliased store/call or out of a conditional/loop. Readonly
  // through this argument alone does not exclude writes through an alias.
  for(LoadInst *load:p.loads) {
    if(load->getParent()!=&argument.getParent()->getEntryBlock())return false;
    for(Instruction &before:argument.getParent()->getEntryBlock()) {
      if(&before==load)break;
      if(!isa<DbgInfoIntrinsic>(before) && before.mayHaveSideEffects())return false;
    }
  }
  return true;
}
int main(int argc,char **argv) {
  if(argc!=7){errs()<<"usage: export-scalar-loads MEMBER SOURCE_IR BASE_DEF NAMES OUTPUT_BC FRAGMENT\n";return 2;}
  LLVMContext context; SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context),source=parseIRFile(argv[2],error,context);
  if(!module || !source){error.print(argv[0],errs());return 1;}
  auto list=ebpfos::native_set::read(argv[3]); std::ifstream names(argv[4]); std::ofstream fragment(argv[6]);
  if(!names || !fragment)return 1;
  DIBuilder debug(*module,true); json::Array rows; std::string name; unsigned count=0;
  while(std::getline(names,name)) {
    if(name.empty())continue;
    json::Object row{{"function",name}};
    auto refuse=[&](StringRef reason){row["status"]="refused";row["reason"]=reason.str();rows.push_back(std::move(row));};
    auto binding=list.sources.find(name); auto *original=source->getFunction(name);
    auto *body=binding==list.sources.end()?nullptr:module->getFunction(binding->second);
    if(!body || body->isDeclaration() || !original){refuse("missing declared native/source body");continue;}
    auto *scope=body->getSubprogram();
    if(!scope || !scope->getType() || body->isVarArg() || original->isVarArg() ||
        body->hasFnAttribute(Attribute::Naked) || body->getAddressSpace() || !ordinary(body->getAttributes()) ||
        (body->getCallingConv()!=CallingConv::C && body->getCallingConv()!=CallingConv::Fast) ||
        (original->getCallingConv()!=CallingConv::C && original->getCallingConv()!=CallingConv::Fast) ||
        body->arg_size()!=original->arg_size() || body->arg_size()>5 ||
        body->getReturnType()!=original->getReturnType() || !primitive(body->getReturnType(),true)) {
      refuse("unsupported original/source ABI");continue;
    }
    auto signature=scope->getType()->getTypeArray();
    SmallVector<DILocalVariable *,5> variables(body->arg_size(),nullptr); bool valid=signature.size()==body->arg_size()+1;
    for(Instruction &i:instructions(*body))if(auto *d=dyn_cast<DbgValueInst>(&i)) {
      if(d->getNumVariableLocationOps()!=1 || !d->getExpression()->getElements().empty())continue;
      auto *a=dyn_cast<Argument>(d->getValue()); auto *v=d->getVariable();
      if(!a || a->getParent()!=body || v->getScope()!=scope || !v->getArg())continue;
      if(v->getArg()!=a->getArgNo()+1 || (variables[a->getArgNo()] && variables[a->getArgNo()]!=v))valid=false;
      variables[a->getArgNo()]=v;
    }
    SmallVector<Projection,4> projections; SmallVector<Metadata *,6> types{signature.size()?signature[0]:nullptr};
    SmallVector<AttributeSet,5> attrs; json::Array projected;
    for(Argument &a:body->args()) {
      unsigned index=a.getArgNo(); Type *target=original->getArg(index)->getType();
      valid &= primitive(target) && variables[index];
      if(a.getType()==target) {types.push_back(index+1<signature.size()?signature[index+1]:nullptr);attrs.push_back(body->getAttributes().getParamAttrs(index));continue;}
      Projection p;
      if(!project(a,target,module->getDataLayout(),p) || !variables[index] ||
          !variables[index]->getAnnotations().empty() || annotated(variables[index]->getType())) {valid=false;break;}
      for(const auto &c:list.contracts)if(c.arguments[0]==binding->second && c.arguments[1]==std::to_string(index))valid=false;
      // No pointer-only promise may survive as an integer precondition.
      for(Attribute attribute:body->getAttributes().getParamAttrs(index))
        if(attribute.isStringAttribute() || (attribute.getKindAsEnum()!=Attribute::NoUndef &&
            attribute.getKindAsEnum()!=Attribute::NoCapture && attribute.getKindAsEnum()!=Attribute::ReadOnly))valid=false;
      types.push_back(debug.createBasicType("__ebpfos_projected_u"+std::to_string(target->getIntegerBitWidth()),target->getIntegerBitWidth(),dwarf::DW_ATE_unsigned));
      attrs.push_back(AttributeSet()); projected.push_back(json::Object{{"argument",index},{"byte_offset",p.offset},{"bits",target->getIntegerBitWidth()},{"loads",p.loads.size()}});
      projections.push_back(std::move(p));
    }
    if(!valid || projections.empty()){refuse("incomplete scalar-load projection or contracted/unsupported formal");continue;}
    std::string symbol="__ebpfos_native_loads_"+binding->second;
    if(module->getNamedValue(symbol)){errs()<<"export symbol collision\n";return 1;}
    auto *entry=Function::Create(original->getFunctionType(),GlobalValue::ExternalLinkage,symbol,module.get());
    ValueToValueMapTy map;
    for(Argument &a:body->args())map[&a]=a.getType()==entry->getArg(a.getArgNo())->getType()?static_cast<Value *>(entry->getArg(a.getArgNo())):PoisonValue::get(a.getType());
    SmallVector<ReturnInst *,4> returns;
    CloneFunctionInto(entry,body,map,CloneFunctionChangeType::LocalChangesOnly,returns);stripDebugInfo(*entry);
    for(auto &p:projections)for(auto *load:p.loads) {
      auto *copy=cast<LoadInst>(map[load]); Value *address=copy->getPointerOperand();
      copy->replaceAllUsesWith(entry->getArg(p.argument->getArgNo()));copy->eraseFromParent();
      if(auto *instruction=dyn_cast<Instruction>(address))RecursivelyDeleteTriviallyDeadInstructions(instruction);
    }
    entry->setCallingConv(CallingConv::C);
    entry->setAttributes(AttributeList::get(context,body->getAttributes().getFnAttrs(),body->getAttributes().getRetAttrs(),attrs));
    entry->removeFnAttr(Attribute::AlwaysInline);entry->addFnAttr(Attribute::NoInline);
    auto *entryScope=debug.createFunction(scope->getScope(),symbol,symbol,scope->getFile(),scope->getLine(),debug.createSubroutineType(debug.getOrCreateTypeArray(types)),scope->getScopeLine(),scope->getFlags(),DISubprogram::SPFlagDefinition|DISubprogram::SPFlagOptimized);
    entryScope->replaceUnit(scope->getUnit());entry->setSubprogram(entryScope);
    auto *location=DILocation::get(context,scope->getLine(),0,entryScope);
    for(Instruction &i:instructions(*entry))i.setDebugLoc(location);
    SmallVector<Metadata *,5> retained;
    for(Argument &a:entry->args()) {
      auto *v=variables[a.getArgNo()];a.setName(v->getName());
      auto *variable=DILocalVariable::get(context,entryScope,v->getName(),scope->getFile(),scope->getLine(),cast<DIType>(types[a.getArgNo()+1]),a.getArgNo()+1,DINode::FlagArtificial,v->getAlignInBits(),v->getAnnotations());
      retained.push_back(variable);debug.insertDbgValueIntrinsic(&a,variable,debug.createExpression(),location,&*entry->getEntryBlock().getFirstInsertionPt());
    }
    entryScope->replaceRetainedNodes(debug.getOrCreateArray(retained));appendToCompilerUsed(*module,{entry});
    fragment<<"NATIVE_FUNCTION("<<name<<", "<<symbol<<", "<<list.entries.at(binding->second).arguments.back()<<")\n";
    for(const auto &c:list.contracts)if(c.arguments[0]==binding->second) {
      fragment<<c.macro<<'('<<symbol;
      for(unsigned i=1;i<c.arguments.size();++i)fragment<<", "<<((c.macro=="NATIVE_ARG" || c.macro=="NATIVE_POINTEE_TAG") && i==2?formatv("{0}",json::Value(c.arguments[i])).str():c.arguments[i]);
      fragment<<")\n";
    }
    row["status"]="exported";row["native_symbol"]=symbol;row["projections"]=std::move(projected);rows.push_back(std::move(row));++count;
  }
  debug.finalize();if(verifyModule(*module,&errs()))return 1;
  std::error_code ec;raw_fd_ostream output(argv[5],ec,sys::fs::OF_None);if(ec)return 1;WriteBitcodeToFile(*module,output);
  outs()<<formatv("{0:2}\n",json::Value(json::Object{{"exported",count},{"entries",std::move(rows)}}));
}
