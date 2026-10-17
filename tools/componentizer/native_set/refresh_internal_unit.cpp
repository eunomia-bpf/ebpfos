// SPDX-License-Identifier: GPL-2.0-only
// Apply a rebuilt internal native unit before final native optimization.
// Existing initializers, callers, initcall assembly and public ABIs stay intact.
#include "../component_link/import_abi.h"
#include "../plan/asm_module_symbols.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <fstream>
using namespace llvm;
namespace {
using Functions=std::set<Function *>;
using Globals=std::set<GlobalVariable *>;
void operands(Constant *value,Functions &functions,Globals &globals,std::set<Constant *> &seen) {
 if(!seen.insert(value).second)return;
 if(auto *f=dyn_cast<Function>(value)){functions.insert(f);return;}
 if(auto *g=dyn_cast<GlobalVariable>(value)){globals.insert(g);return;}
 if(isa<GlobalValue>(value) || isa<BlockAddress>(value))report_fatal_error("native update has unsupported alias/block address");
 for(auto &operand:value->operands())if(auto *constant=dyn_cast<Constant>(operand))operands(constant,functions,globals,seen);
}
std::pair<Functions,Globals> closure(const Functions &roots) {
 Functions defined=roots,pending=roots;Globals globals;std::set<Constant *> seen;
 while(!pending.empty()) {
  auto *f=*pending.begin();pending.erase(pending.begin());Functions referenced;
  for(auto &instruction:instructions(f))for(auto &operand:instruction.operands())
   if(auto *constant=dyn_cast<Constant>(operand))operands(constant,referenced,globals,seen);
  for(auto *callee:referenced)if(!callee->isDeclaration() && callee->hasLocalLinkage() && defined.insert(callee).second)pending.insert(callee);
 }
 return {defined,globals};
}
bool confined(Value *value,const Functions &functions,std::set<Value *> &seen) {
 if(!seen.insert(value).second)return true;
 for(auto *user:value->users()) {
  if(auto *i=dyn_cast<Instruction>(user)){if(!functions.count(i->getFunction()))return false;}
  else if(auto *g=dyn_cast<GlobalVariable>(user)){
   if(g->getName()!="llvm.used" && g->getName()!="llvm.compiler.used")return false;
  } else if(!isa<Constant>(user) || !confined(user,functions,seen))return false;
 }
 return true;
}
bool abi(const Function &a,const Function &b) {
 if(a.getFunctionType()!=b.getFunctionType() || a.getCallingConv()!=b.getCallingConv() ||
    a.getAddressSpace()!=b.getAddressSpace() || a.hasFnAttribute(Attribute::Naked) || b.hasFnAttribute(Attribute::Naked) ||
    a.isWeakForLinker() || b.isWeakForLinker() || a.hasAvailableExternallyLinkage() || b.hasAvailableExternallyLinkage())return false;
 return component_link::compiled_import::sameRegisterABI(a,b);
}
// Native C units may share an opaque declaration without either unit knowing
// its layout. Match only the same file, line, tag and global declaration; a
// name in another header, a complete/opaque pair or a local tag is insufficient.
// This is private native-image preparation, not a compiled pointer contract.
// All complete records, pointer qualifiers and physical ABIs still match below.
bool sameOpaqueDeclaration(DICompositeType &a,DICompositeType &b) {
 auto *x=a.getFile(),*y=b.getFile();
 auto global=[](DIScope *scope){return !scope || isa<DIFile>(scope);};
 return a.isForwardDecl() && b.isForwardDecl() && a.getElements().empty() &&
   b.getElements().empty() && !a.getName().empty() && a.getName()==b.getName() &&
   a.getTag()==b.getTag() && a.getSizeInBits()==0 && b.getSizeInBits()==0 &&
   a.getLine() && a.getLine()==b.getLine() && x && y &&
   x->getFilename()==y->getFilename() && x->getDirectory()==y->getDirectory() &&
   x->getChecksum()==y->getChecksum() && global(a.getScope()) && global(b.getScope()) &&
   component_link::sameSourceAnnotations(a.getAnnotations(),b.getAnnotations());
}
void opaqueDeclarations(DIType *a,DIType *b,
                        std::set<std::pair<DIType *,DIType *>> &visited,
                        std::set<std::pair<DIType *,DIType *>> &allowed) {
 if(!a || !b || a->getTag()!=b->getTag() || !visited.emplace(a,b).second)return;
 if(auto *x=dyn_cast<DIDerivedType>(a)) {
  if(auto *y=dyn_cast<DIDerivedType>(b))opaqueDeclarations(x->getBaseType(),y->getBaseType(),visited,allowed);
 } else if(auto *x=dyn_cast<DISubroutineType>(a)) {
  auto *y=dyn_cast<DISubroutineType>(b);if(!y)return;
  auto xs=x->getTypeArray(),ys=y->getTypeArray();if(xs.size()!=ys.size())return;
  for(unsigned i=0;i<xs.size();++i)opaqueDeclarations(dyn_cast_or_null<DIType>(xs[i]),dyn_cast_or_null<DIType>(ys[i]),visited,allowed);
 } else if(auto *x=dyn_cast<DICompositeType>(a)) {
  auto *y=dyn_cast<DICompositeType>(b);if(!y)return;
  if(sameOpaqueDeclaration(*x,*y)){allowed.emplace(x,y);return;}
  opaqueDeclarations(x->getBaseType(),y->getBaseType(),visited,allowed);
  auto xs=x->getElements(),ys=y->getElements();if(xs.size()!=ys.size())return;
  for(unsigned i=0;i<xs.size();++i)opaqueDeclarations(dyn_cast<DIType>(xs[i]),dyn_cast<DIType>(ys[i]),visited,allowed);
 }
}
void filterGlobals(DICompileUnit &unit,const std::set<DIGlobalVariableExpression *> &remove) {
 SmallVector<Metadata *> keep;
 for(auto *value:unit.getGlobalVariables())if(!remove.count(value))keep.push_back(value);
 unit.replaceGlobalVariables(DIGlobalVariableExpressionArray(MDTuple::get(unit.getContext(),keep)));
}
}
int main(int argc,char **argv) {
 if(argc!=5){errs()<<"usage: refresh-internal-unit CURRENT_IR UPDATED_UNIT ROOTS_FILE OUTPUT_IR\n";return 2;}
 LLVMContext context;SMDiagnostic error;
 auto base=parseIRFile(argv[1],error,context),update=parseIRFile(argv[2],error,context);
 if(!base || !update){error.print(argv[0],errs());return 1;}
 if(base->getTargetTriple()!=update->getTargetTriple() || base->getDataLayout()!=update->getDataLayout())return 1;
 std::map<GlobalVariable *,Constant *> initializers;
 for(auto &g:base->globals())if(g.hasInitializer())initializers[&g]=g.getInitializer();
 Functions roots,oldRoots;std::ifstream input(argv[3]);std::string name;
 if(!input)return 2;
 while(std::getline(input,name))if(!name.empty()) {
  auto *f=update->getFunction(name);if(!f || f->isDeclaration())return 1;
  roots.insert(f);if(auto *old=base->getFunction(name);old && !old->isDeclaration())oldRoots.insert(old);
 }
 if(roots.empty() || oldRoots.empty())return 1;
 auto [selected,sourceGlobals]=closure(roots);auto [previous,oldGlobals]=closure(oldRoots);
 auto assemblySymbols=asm_lifter::readModuleSymbols(base->getModuleInlineAsm());
 if(assemblySymbols.parseFailed)report_fatal_error("cannot establish native assembly state references");
 ValueToValueMapTy values;std::map<Function *,Function *> functions;
 std::map<GlobalVariable *,GlobalVariable *> globals;
 std::set<DIGlobalVariableExpression *> replacedDebug;
 std::set<DICompileUnit *> previousUnits;
 for(auto *f:previous)if(auto *sp=f->getSubprogram())if(sp->getUnit())previousUnits.insert(sp->getUnit());
 unsigned refreshed=0,added=0,shared=0;Functions replaced;
 auto sourceEqual=[](Function &a,Function &b) {
  auto *x=a.getSubprogram(),*y=b.getSubprogram();
  if(!x || !y || !x->getType() || !y->getType())return false;
  std::set<std::pair<DIType *,DIType *>> seen,visited;
  opaqueDeclarations(x->getType(),y->getType(),visited,seen);
  return component_link::sameSourceType(x->getType(),y->getType(),seen,false,true);
 };
 for(auto *f:selected) {
  Function *old=nullptr;
  if(roots.count(f))old=base->getFunction(f->getName());
  else for(auto *candidate:previous)
   if(candidate->getName()==f->getName() || (candidate->getSubprogram() && f->getSubprogram() &&
       candidate->getSubprogram()->getName()==f->getSubprogram()->getName())) {
    if(old)report_fatal_error("native update has ambiguous private helper");old=candidate;
   }
  if(old) {
   if(!abi(*old,*f) || (!old->isDeclaration() && (!previous.count(old) || !sourceEqual(*old,*f))))
    report_fatal_error("native update changes an existing function ABI or unrelated body: "+f->getName());
   ++refreshed;replaced.insert(old);
  } else {
   std::string name=f->getName().str();
   if(f->hasLocalLinkage())name="__ebpfos_native_update_"+name;
   if(base->getNamedValue(name))report_fatal_error("native update symbol collision");
   old=Function::Create(f->getFunctionType(),f->getLinkage(),name,*base);++added;
  }
  functions[f]=old;values[f]=old;
 }
 // Existing external callees remain exact native declarations/definitions.
 for(auto *f:selected)for(auto &i:instructions(f))for(auto &operand:i.operands()) {
  Functions references;Globals storage;std::set<Constant *> seen;
  if(auto *constant=dyn_cast<Constant>(operand))operands(constant,references,storage,seen);
  for(auto *callee:references)if(!selected.count(callee)) {
   auto *old=base->getFunction(callee->getName());
   if(!old) {
    // New scalar-only C substrate calls remain unresolved until the native
    // Linux link supplies their definitions. This cannot import a pointer
    // contract from an absent opaque-pointer prototype.
    auto scalar=[](Type *t){return t->isVoidTy() || (t->isIntegerTy() && t->getIntegerBitWidth()<=64);};
    bool supported=callee->isIntrinsic() || (callee->isDeclaration() && callee->hasExternalLinkage() &&
      callee->getCallingConv()==CallingConv::C && !callee->isVarArg() && scalar(callee->getReturnType()));
    if(!callee->isIntrinsic())for(auto &arg:callee->args())supported &= scalar(arg.getType());
    if(!supported)report_fatal_error("native update lacks a checked external ABI: "+callee->getName());
    old=Function::Create(callee->getFunctionType(),GlobalValue::ExternalLinkage,callee->getName(),*base);
    old->copyAttributesFrom(callee);
   }
   if(!abi(*old,*callee))report_fatal_error("native update external ABI differs: "+callee->getName());
   values[callee]=old;
  }
 }
 for(auto *g:sourceGlobals) {
  auto *old=base->getGlobalVariable(g->getName(),true);
  // Compiler-local literal ordinals shift when a unit adds a diagnostic.
  // Global unnamed_addr explicitly makes their addresses insignificant.
  // Copy their actual immutable bytes instead of treating a spelling clash
  // as an existing allocation. Address-significant or mutable state retains
  // all of the allocation, initializer and confinement checks below.
  if(g->hasLocalLinkage() && g->isConstant() && g->hasGlobalUnnamedAddr() &&
     g->hasInitializer() && isa<ConstantDataArray>(g->getInitializer()))old=nullptr;
  if(g->hasLocalLinkage() && !oldGlobals.count(old))old=nullptr;
  if(old) {
   if(old->getValueType()!=g->getValueType() || old->isConstant()!=g->isConstant() ||
      old->getAddressSpace()!=g->getAddressSpace() || old->getThreadLocalMode()!=g->getThreadLocalMode())
    report_fatal_error("native update allocation ABI differs: "+g->getName());
   if(g->hasLocalLinkage()) {
    std::set<Value *> seen;
    if(!old->hasLocalLinkage() || !confined(old,replaced,seen) || assemblySymbols.references.count(old->getName().str()) ||
       assemblySymbols.bindings.count(old->getName().str()) || !old->hasInitializer() ||
       !g->hasInitializer() || old->getInitializer()!=g->getInitializer() || old->getSection()!=g->getSection())
     report_fatal_error("native update private state is shared or its initializer differs: "+g->getName());
   } else if(g->hasInitializer() && !g->isWeakForLinker())
    report_fatal_error("native update cannot replace public initialized storage: "+g->getName());
   ++shared;
  } else {
   if(!g->hasLocalLinkage() || !g->isConstant() || !g->hasGlobalUnnamedAddr() || !g->hasInitializer() ||
      !isa<ConstantDataArray>(g->getInitializer()))report_fatal_error("native update cannot add mutable/unproved storage: "+g->getName());
   old=new GlobalVariable(*base,g->getValueType(),true,GlobalValue::PrivateLinkage,g->getInitializer(),"__ebpfos_native_update_literal");
   old->copyAttributesFrom(g);
  }
  globals[g]=old;values[g]=old;
 }
 std::map<Function *,std::vector<Instruction *>> untouched;
 for(auto &f:*base)if(!replaced.count(&f))for(auto &i:instructions(f))untouched[&f].push_back(&i);
 auto assembly=base->getModuleInlineAsm();
 // Drop unimported synthetic initcall declarations from the rebuilt CU. The
 // original initcall stub/assembly still calls the same refreshed root value.
 std::set<DIGlobalVariableExpression *> importedDebug;
 for(auto &[g,old]:globals) {SmallVector<DIGlobalVariableExpression *,2> list;g->getDebugInfo(list);importedDebug.insert(list.begin(),list.end());}
 if(auto *units=update->getNamedMetadata("llvm.dbg.cu"))for(auto *node:units->operands()) {
  auto *unit=dyn_cast<DICompileUnit>(node);if(!unit)continue;
  std::set<DIGlobalVariableExpression *> remove;
  for(auto *value:unit->getGlobalVariables())if(!importedDebug.count(value))remove.insert(value);
  filterGlobals(*unit,remove);
 }
 for(auto &[source,target]:functions) {
  target->deleteBody();target->copyAttributesFrom(source);target->setLinkage(previous.count(target)?target->getLinkage():source->getLinkage());
  auto targetArg=target->arg_begin();for(auto &arg:source->args())values[&arg]=&*targetArg++;
  SmallVector<ReturnInst *,4> returns;
  CloneFunctionInto(target,source,values,CloneFunctionChangeType::DifferentModule,returns);
 }
 for(auto &[g,old]:globals) {
  SmallVector<DIGlobalVariableExpression *,2> fresh,prior;g->getDebugInfo(fresh);old->getDebugInfo(prior);
  if(fresh.empty())continue;
  replacedDebug.insert(prior.begin(),prior.end());old->setMetadata(LLVMContext::MD_dbg,nullptr);
  for(auto *value:fresh)old->addDebugInfo(cast<DIGlobalVariableExpression>(MapMetadata(value,values,RF_None)));
 }
 for(auto *unit:previousUnits)filterGlobals(*unit,replacedDebug);
 for(auto &[f,body]:untouched) {
  std::vector<Instruction *> after;for(auto &i:instructions(f))after.push_back(&i);
  if(body!=after)report_fatal_error("native update changed an unrelated body");
 }
 for(auto &[g,value]:initializers)if(g->getInitializer()!=value)report_fatal_error("native update replaced an initializer");
 if(base->getModuleInlineAsm()!=assembly)report_fatal_error("native update changed initcall assembly");
 if(verifyModule(*base,&errs()))return 1;
 std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 1;WriteBitcodeToFile(*base,output);
 outs()<<json::Value(json::Object{{"refreshed",refreshed},{"added",added},{"shared_globals",shared},
   {"untouched_bodies",untouched.size()},{"preserved_initializers",initializers.size()},
   {"added_immutable_literals",globals.size()-shared},
   {"module_assembly_preserved",true}})<<'\n';
}
