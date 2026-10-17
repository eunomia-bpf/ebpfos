// SPDX-License-Identifier: GPL-2.0-only
// Give an optimized load projection its own checked C prototype.
// Original native functions are retained without changing their instructions.
#include "declarations.h"
#include "../component_link/promoted_pointer_debug.h"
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
// A retained record pointer may become several physical inputs. Integer
// values need whole source-local bindings; pointer fields need every real
// caller's exact enclosing record and offset. Neither uses SSA spelling or
// argument position. The native pointer uses must be unconditional entry loads.
static bool wholeValue(DbgValueInst &d, Value *value) {
  if(isa<DbgAssignIntrinsic>(d) || d.getNumVariableLocationOps()!=1 || d.getValue()!=value)return false;
  if(d.getExpression()->getNumElements()==0)return true;
  const uint64_t boolean[]={dwarf::DW_OP_LLVM_convert,1,dwarf::DW_ATE_unsigned,
      dwarf::DW_OP_LLVM_convert,8,dwarf::DW_ATE_unsigned,dwarf::DW_OP_stack_value};
  return value->getType()->isIntegerTy(1) && d.getExpression()->getElements()==ArrayRef<uint64_t>(boolean);
}
static bool sameFile(DIFile *a,DIFile *b) {
  return a && b && a->getChecksum() && b->getChecksum() && a->getChecksum()==b->getChecksum();
}
static DIType *baseType(DIType *t) {
  std::set<DIType *> seen;
  while(auto *d=dyn_cast_or_null<DIDerivedType>(t)) {
    if(!seen.insert(t).second || (d->getTag()!=dwarf::DW_TAG_typedef &&
        d->getTag()!=dwarf::DW_TAG_const_type && d->getTag()!=dwarf::DW_TAG_volatile_type))break;
    t=d->getBaseType();
  }
  return t;
}
static bool sameVariable(DILocalVariable *a,DILocalVariable *b) {
  if(!a || !b || a->getName().empty() || a->getName()!=b->getName() ||
      a->getLine()!=b->getLine() || a->getArg()!=b->getArg() || !sameFile(a->getFile(),b->getFile()) ||
      !a->getAnnotations().empty() || !b->getAnnotations().empty() ||
      annotated(a->getType()) || annotated(b->getType()))return false;
  auto *x=baseType(a->getType()),*y=baseType(b->getType());
  if(!x || !y || x->getTag()!=y->getTag() || x->getName()!=y->getName() ||
      x->getSizeInBits()!=y->getSizeInBits())return false;
  if(auto *basic=dyn_cast<DIBasicType>(x))
    return isa<DIBasicType>(y) && basic->getEncoding()==cast<DIBasicType>(y)->getEncoding();
  return true;
}
static SmallVector<DILocalVariable *,4> bindings(Function &f,Value *value) {
  SmallVector<DILocalVariable *,4> result;
  for(Instruction &i:f.getEntryBlock()) {
    // An input's identity must precede its first non-debug use. A later
    // assignment to a local does not describe the input's initial value.
    if(!isa<DbgInfoIntrinsic>(i))for(Value *operand:i.operands())if(operand==value)return result;
    auto *d=dyn_cast<DbgValueInst>(&i);
    if(d && wholeValue(*d,value) && d->getVariable()->getScope()==f.getSubprogram())
      result.push_back(d->getVariable());
  }
  return result;
}
static bool entryFields(Argument &argument,SmallVectorImpl<LoadInst *> &loads) {
  if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace())return false;
  const auto &layout=argument.getParent()->getParent()->getDataLayout();
  SmallVector<Value *,8> pending{&argument};SmallPtrSet<Value *,8> seen;
  while(!pending.empty()) {
    Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(User *user:value->users()) {
      if(isa<DbgInfoIntrinsic>(user))continue;
      if(auto *g=dyn_cast<GetElementPtrInst>(user)) {
        if(g->getPointerOperand()!=value || !g->hasAllConstantIndices())return false;
        pending.push_back(g);continue;
      }
      auto *l=dyn_cast<LoadInst>(user);int64_t offset=0;
      if(!l || l->getPointerOperand()!=value ||
          !(l->getType()->isPointerTy() || (l->getType()->isIntegerTy() && l->getType()->getIntegerBitWidth()<=64)) ||
          (l->getType()->isPointerTy() && l->getType()->getPointerAddressSpace()) || l->isAtomic() || l->isVolatile() ||
          l->getParent()!=&argument.getParent()->getEntryBlock() ||
          GetPointerBaseWithConstantOffset(l->getPointerOperand(),offset,layout)!=&argument || offset<0)return false;
      for(Instruction &before:argument.getParent()->getEntryBlock()) {
        if(&before==l)break;
        if(!isa<DbgInfoIntrinsic>(before) && before.mayHaveSideEffects())return false;
      }
      loads.push_back(l);
    }
  }
  return !loads.empty();
}
static bool exportPromotedFields(Module &module,Function &body,Function &source,
    const ebpfos::native_set::List &list,StringRef sourceName,StringRef nativeName,
    DIBuilder &debug,std::ofstream &fragment,json::Object &row) {
  auto *scope=body.getSubprogram(),*sourceScope=source.getSubprogram();
  // A registered C body export has its own debug scope name. The explicit
  // source binding may identify that entry only with the complete unchanged
  // logical prototype and the same configured source location. A spelling
  // prefix, equal machine registers or a same-named record is insufficient.
  bool sourceIdentity=scope && sourceScope && scope->getName()==sourceScope->getName();
  if(!sourceIdentity && scope && sourceScope && scope->getName()==nativeName &&
      sourceScope->getName()==sourceName) {
    std::set<std::pair<DIType *,DIType *>> seen;
    sourceIdentity=component_link::sameSourceType(scope->getType(),sourceScope->getType(),seen);
  }
  if(!scope || !sourceScope || !scope->getType() || !sourceScope->getType() ||
      module.getDataLayoutStr()!=source.getParent()->getDataLayoutStr() ||
      module.getTargetTriple()!=source.getParent()->getTargetTriple() ||
      !sameFile(scope->getFile(),sourceScope->getFile()) || !sourceIdentity ||
      scope->getLine()!=sourceScope->getLine() || body.isVarArg() || source.isVarArg() ||
      body.getReturnType()!=source.getReturnType() || !primitive(body.getReturnType(),true) ||
      body.arg_size()>5 || source.arg_size()>5 || body.getAddressSpace() || source.getAddressSpace() ||
      !ordinary(body.getAttributes()) || !ordinary(source.getAttributes()) ||
      body.hasFnAttribute(Attribute::AllocSize) || source.hasFnAttribute(Attribute::AllocSize) ||
      body.hasFnAttribute(Attribute::Naked) || !scope->getAnnotations().empty() || !sourceScope->getAnnotations().empty() ||
      (body.getCallingConv()!=CallingConv::C && body.getCallingConv()!=CallingConv::Fast) ||
      (source.getCallingConv()!=CallingConv::C && source.getCallingConv()!=CallingConv::Fast))return false;
  StringRef flags=list.entries.at(nativeName.str()).arguments.back();
  if(flags.contains("KF_ACQUIRE") || flags.contains("KF_RELEASE"))return false;
  for(const auto &c:list.contracts)if(c.arguments[0]==nativeName)return false;
  for(Argument &a:source.args())if(!primitive(a.getType()) ||
      (a.getType()->isPointerTy() && a.getType()->getPointerAddressSpace()))return false;
  SmallVector<Argument *,5> direct(body.arg_size(),nullptr);
  SmallVector<std::string,5> argumentNames(source.arg_size());
  DenseMap<LoadInst *,Argument *> projected;
  std::set<unsigned> used;
  auto signature=scope->getType()->getTypeArray();
  SmallVector<Metadata *,6> types(source.arg_size()+1,nullptr);
  SmallVector<AttributeSet,5> attrs(source.arg_size());types[0]=signature.size()?signature[0]:nullptr;
  component_link::PointerSourceDescriptions pointerFields(*source.getParent());
  json::Array fields;
  for(Argument &a:body.args()) {
    auto nativeBindings=bindings(body,&a);DILocalVariable *formal=nullptr;
    for(auto *v:nativeBindings)if(v->getArg()) {
      if(formal && formal!=v)return false;formal=v;
    }
    if(!formal || formal->getArg()>=signature.size())return false;
    Argument *match=nullptr;
    for(Argument &candidate:source.args())if(candidate.getType()==a.getType())
      for(auto *v:bindings(source,&candidate))if(sameVariable(formal,v)) {
        if(match && match!=&candidate)return false;match=&candidate;
      }
    if(match) {
      if(!used.insert(match->getArgNo()).second)return false;
      direct[a.getArgNo()]=match;
      argumentNames[match->getArgNo()]=formal->getName().str();
      types[match->getArgNo()+1]=signature[formal->getArg()];
      attrs[match->getArgNo()]=body.getAttributes().getParamAttrs(a.getArgNo());
      continue;
    }
    if(annotated(formal->getType()) || !formal->getAnnotations().empty())return false;
    for(Attribute attr:body.getAttributes().getParamAttrs(a.getArgNo()))
      if(attr.isStringAttribute() || (attr.getKindAsEnum()!=Attribute::NoUndef &&
          attr.getKindAsEnum()!=Attribute::NoCapture && attr.getKindAsEnum()!=Attribute::ReadOnly))return false;
    SmallVector<LoadInst *,4> loads;if(!entryFields(a,loads))return false;
    for(LoadInst *load:loads) {
      Argument *input=nullptr;DILocalVariable *identity=nullptr;
      DIType *field=nullptr;
      int64_t offset=0;GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,module.getDataLayout());
      if(load->getType()->isPointerTy()) {
        // A load-result promise is a precondition of the projected input.
        // Until explicitly transported, refuse it rather than dropping it.
        SmallVector<std::pair<unsigned,MDNode *>,4> metadata;load->getAllMetadataOtherThanDebugLoc(metadata);
        for(auto &[kind,node]:metadata)
          if(kind!=LLVMContext::MD_tbaa && kind!=LLVMContext::MD_alias_scope && kind!=LLVMContext::MD_noalias)return false;
        auto *pointer=dyn_cast_or_null<DIDerivedType>(baseType(formal->getType()));
        if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type || pointer->getSizeInBits()!=64)return false;
        for(Argument &candidate:source.args())if(candidate.getType()==load->getType()) {
          auto *description=pointerFields.incomingField(candidate,pointer->getBaseType(),offset);
          if(!description)continue;
          if(input && input!=&candidate)return false;
          input=&candidate;field=description;identity=formal;
        }
      } else for(auto *v:bindings(body,load))if(!v->getArg())
        for(Argument &candidate:source.args())if(candidate.getType()==load->getType())
          for(auto *s:bindings(source,&candidate))if(!s->getArg() && sameVariable(v,s)) {
            if(input && input!=&candidate)return false;input=&candidate;identity=v;
          }
      if(!input || !identity)return false;
      auto *basic=field?nullptr:dyn_cast_or_null<DIBasicType>(baseType(identity->getType()));
      if(!field && (!basic || basic->getSizeInBits()!=load->getType()->getIntegerBitWidth() ||
          (basic->getEncoding()!=dwarf::DW_ATE_signed && basic->getEncoding()!=dwarf::DW_ATE_unsigned &&
           basic->getEncoding()!=dwarf::DW_ATE_signed_char && basic->getEncoding()!=dwarf::DW_ATE_unsigned_char)))return false;
      // Multiple observations may share one source input only for one exact cell.
      bool repeated=false;
      for(auto &[other,target]:projected)if(target==input) {
        repeated=true;
        int64_t oldOffset=0;auto *base=GetPointerBaseWithConstantOffset(other->getPointerOperand(),oldOffset,module.getDataLayout());
        if(base!=&a || oldOffset!=offset || other->getType()!=load->getType())return false;
      }
      if(used.count(input->getArgNo()) && !repeated)return false;
      used.insert(input->getArgNo());projected[load]=input;
      argumentNames[input->getArgNo()]=field?"__ebpfos_field_"+std::to_string(input->getArgNo()):identity->getName().str();
      unsigned bits=field?module.getDataLayout().getPointerSizeInBits(0):load->getType()->getIntegerBitWidth();
      types[input->getArgNo()+1]=field?field:debug.createBasicType("__ebpfos_projected_u"+std::to_string(bits),bits,dwarf::DW_ATE_unsigned);
      fields.push_back(json::Object{{"argument",a.getArgNo()},{"input",input->getArgNo()},{"byte_offset",offset},{"bits",bits},{"pointer",bool(field)}});
    }
  }
  if(projected.empty() || used.size()!=source.arg_size())return false;
  std::string symbol="__ebpfos_native_loads_"+nativeName.str();if(module.getNamedValue(symbol))return false;
  auto *entry=Function::Create(source.getFunctionType(),GlobalValue::ExternalLinkage,symbol,module);
  ValueToValueMapTy map;for(Argument &a:body.args())
    map[&a]=direct[a.getArgNo()]?static_cast<Value *>(entry->getArg(direct[a.getArgNo()]->getArgNo())):PoisonValue::get(a.getType());
  SmallVector<ReturnInst *,4> returns;
  CloneFunctionInto(entry,&body,map,CloneFunctionChangeType::LocalChangesOnly,returns);stripDebugInfo(*entry);
  for(auto &[load,input]:projected) {
    auto *copy=cast<LoadInst>(map[load]);Value *address=copy->getPointerOperand();
    copy->replaceAllUsesWith(entry->getArg(input->getArgNo()));copy->eraseFromParent();
    if(auto *i=dyn_cast<Instruction>(address))RecursivelyDeleteTriviallyDeadInstructions(i);
  }
  entry->setCallingConv(CallingConv::C);
  entry->setAttributes(AttributeList::get(module.getContext(),body.getAttributes().getFnAttrs(),body.getAttributes().getRetAttrs(),attrs));
  entry->removeFnAttr(Attribute::AlwaysInline);entry->addFnAttr(Attribute::NoInline);
  auto *description=debug.createFunction(scope->getScope(),symbol,symbol,scope->getFile(),scope->getLine(),debug.createSubroutineType(debug.getOrCreateTypeArray(types)),scope->getScopeLine(),scope->getFlags(),DISubprogram::SPFlagDefinition|DISubprogram::SPFlagOptimized);
  description->replaceUnit(scope->getUnit());entry->setSubprogram(description);
  auto *location=DILocation::get(module.getContext(),scope->getLine(),0,description);
  for(Instruction &i:instructions(*entry))i.setDebugLoc(location);
  for(Argument &a:entry->args()) {
    auto name=argumentNames[a.getArgNo()];a.setName(name);
    auto *parameter=debug.createParameterVariable(description,name,a.getArgNo()+1,scope->getFile(),scope->getLine(),cast<DIType>(types[a.getArgNo()+1]),true);
    debug.insertDbgValueIntrinsic(&a,parameter,debug.createExpression(),location,&*entry->getEntryBlock().getFirstInsertionPt());
  }
  appendToCompilerUsed(module,{entry});
  fragment<<"NATIVE_FUNCTION("<<sourceName.str()<<", "<<symbol<<", "<<flags.str()<<")\n";
  row["status"]="exported";row["native_symbol"]=symbol;row["projections"]=std::move(fields);return true;
}

int main(int argc,char **argv) {
  if(argc!=7){errs()<<"usage: export-scalar-loads MEMBER SOURCE_IR BASE_DEF NAMES|--all OUTPUT_BC FRAGMENT\n";return 2;}
  LLVMContext context; SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context),source=parseIRFile(argv[2],error,context);
  if(!module || !source){error.print(argv[0],errs());return 1;}
  auto list=ebpfos::native_set::read(argv[3]); std::ofstream fragment(argv[6]);
  if(!fragment)return 1;
  SmallVector<std::string,32> requests;
  if(StringRef(argv[4])=="--all") {
    // Inspect the registered physical ABI class once, retaining every refusal.
    // Matching ABIs keep their existing plain direct call.
    for(auto &[name,target]:list.sources) {
      auto *body=module->getFunction(target),*caller=source->getFunction(name);
      if(body && !body->isDeclaration() && caller &&
          body->getFunctionType()!=caller->getFunctionType())requests.push_back(name);
    }
  } else {
    std::ifstream names(argv[4]);if(!names)return 1;std::string name;
    while(std::getline(names,name))if(!name.empty())requests.push_back(name);
  }
  DIBuilder debug(*module,true); json::Array rows; unsigned count=0;
  for(auto &name:requests) {
    json::Object row{{"function",name}};
    auto refuse=[&](StringRef reason){row["status"]="refused";row["reason"]=reason.str();rows.push_back(std::move(row));};
    auto binding=list.sources.find(name); auto *original=source->getFunction(name);
    auto *body=binding==list.sources.end()?nullptr:module->getFunction(binding->second);
    if(!body || body->isDeclaration() || !original){refuse("missing declared native/source body");continue;}
    std::set<std::string> callers;
    for(User *user:original->users())if(auto *call=dyn_cast<CallBase>(user))
      if(call->getCalledFunction()==original)callers.insert(call->getFunction()->getName().str());
    json::Array sites;for(auto &caller:callers)sites.push_back(caller);
    row["source_callers"]=std::move(sites);
    if(body->arg_size()!=original->arg_size() && exportPromotedFields(*module,*body,*original,list,name,binding->second,debug,fragment,row)) { rows.push_back(std::move(row));++count;continue; }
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
      auto *a=dyn_cast_or_null<Argument>(d->getValue()); auto *v=d->getVariable();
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
