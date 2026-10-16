// SPDX-License-Identifier: GPL-2.0-only
// Refresh native substrate functions from their actual owning compilation unit.
// Preserve existing callers, storage identities and module assembly/initcall glue.
#include "../component_link/unit_types.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <set>
using namespace llvm;
static bool owner(const DICompileUnit *cu,StringRef unit) {
 if(!cu || !cu->getFile())return false;
 auto file=cu->getFile()->getFilename();
 return file==unit || (file.ends_with(unit) && file.size()>unit.size() && file[file.size()-unit.size()-1]=='/');
}
static bool owned(const Function &f,StringRef unit) {
 return f.getSubprogram() && owner(f.getSubprogram()->getUnit(),unit);
}
static bool owned(const GlobalVariable &g,StringRef unit) {
 SmallVector<DIGlobalVariableExpression *> vars;g.getDebugInfo(vars);
 for(auto *v:vars)if(owner(dyn_cast_or_null<DICompileUnit>(v->getVariable()->getScope()),unit))return true;
 return false;
}
static bool sameABI(AttributeSet a,AttributeSet b) {
 auto select=[](AttributeSet attrs){std::set<Attribute> result;for(auto x:attrs)
  if(x.isTypeAttribute() || x.hasAttribute(Attribute::SExt) || x.hasAttribute(Attribute::ZExt) || x.hasAttribute(Attribute::InReg) || x.hasAttribute(Attribute::Nest) || x.hasAttribute(Attribute::SwiftSelf) || x.hasAttribute(Attribute::SwiftError) || x.hasAttribute(Attribute::SwiftAsync))result.insert(x);return result;};
 return select(a)==select(b);
}
int main(int argc,char **argv) {
 if(argc<6){errs()<<"usage: refresh-functions NATIVE_IR UNIT_IR UNIT_PATH OUTPUT_IR ROOT...\n";return 2;}
 LLVMContext c;SMDiagnostic error;auto out=parseIRFile(argv[1],error,c),source=parseIRFile(argv[2],error,c);
 if(!out || !source){error.print(argv[0],errs());return 1;}
 if(out->getDataLayoutStr()!=source->getDataLayoutStr() || out->getTargetTriple()!=source->getTargetTriple())report_fatal_error("native unit target differs");
 StringRef unit=argv[3];SmallVector<GlobalValue *> pending;std::set<GlobalValue *> needed;std::set<Function *> definitions;
 auto add=[&](GlobalValue *v){if(needed.insert(v).second)pending.push_back(v);};
 for(int i=5;i<argc;i++) {
  auto *f=source->getFunction(argv[i]);if(!f || f->isDeclaration() || !owned(*f,unit))report_fatal_error("root has no owning-unit definition");add(f);
 }
 std::function<void(Value *)> visit=[&](Value *v){
  if(auto *g=dyn_cast<GlobalValue>(v)){add(g);return;}
  if(auto *constant=dyn_cast<Constant>(v))for(auto &operand:constant->operands())visit(operand);
 };
 for(unsigned i=0;i<pending.size();i++) {
  auto *v=pending[i];
  if(auto *f=dyn_cast<Function>(v)) {
   if(f->isDeclaration())continue;
   if(!owned(*f,unit))report_fatal_error("definition dependency belongs to another compilation unit");
   definitions.insert(f);for(auto &bb:*f)for(auto &inst:bb)for(auto &operand:inst.operands())visit(operand);
  } else if(auto *g=dyn_cast<GlobalVariable>(v)) {
   if(g->hasInitializer() && !g->isWeakForLinker())visit(g->getInitializer());
  } else report_fatal_error("native refresh does not accept aliases or ifuncs");
 }
 ValueToValueMapTy map;SmallVector<std::pair<Function *,GlobalValue::LinkageTypes>> refreshed;
 unsigned variables=0;
 for(auto *value:needed) {
  if(auto *f=dyn_cast<Function>(value)) {
   auto *existing=out->getNamedValue(f->getName());auto *target=dyn_cast_or_null<Function>(existing);
   if(existing && (!target || target->getFunctionType()!=f->getFunctionType() || target->getCallingConv()!=f->getCallingConv() || target->getAddressSpace()!=f->getAddressSpace()))report_fatal_error("native refresh changes a function ABI");
   if(target && definitions.count(f) && !target->isDeclaration() && !owned(*target,unit))report_fatal_error("native refresh would overwrite another unit");
   if(target && definitions.count(f) && !target->isDeclaration()) {
    auto *a=target->getSubprogram(),*b=f->getSubprogram();
    std::set<std::pair<DIType *,DIType *>> seen;
    if(!a || !b || !a->getType() || !b->getType() ||
       !component_link::sameUnitSourceTypes(*target,*f) ||
       !component_link::sameSourceType(a->getType(),b->getType(),seen,
         component_link::zeroBasedSourceArrays(*target) && component_link::zeroBasedSourceArrays(*f),true))
      report_fatal_error(Twine("native refresh changes a source prototype: ")+f->getName());
   }
   if(target && (definitions.count(f) ? target->getAttributes().getRetAttrs()!=f->getAttributes().getRetAttrs() : !sameABI(target->getAttributes().getRetAttrs(),f->getAttributes().getRetAttrs())))report_fatal_error(Twine("native refresh changes return attributes: ")+f->getName());
   if(target)for(unsigned i=0;i<f->arg_size();i++)
    if(definitions.count(f) ? target->getAttributes().getParamAttrs(i)!=f->getAttributes().getParamAttrs(i) : !sameABI(target->getAttributes().getParamAttrs(i),f->getAttributes().getParamAttrs(i)))report_fatal_error(Twine("native refresh changes argument attributes: ")+f->getName());
   if(!target)target=Function::Create(f->getFunctionType(),f->getLinkage(),f->getAddressSpace(),f->getName(),out.get());
   map[f]=target;
   if(definitions.count(f))refreshed.push_back({f,target->getLinkage()});
   else if(target->isDeclaration())target->copyAttributesFrom(f);
  } else {
   auto *g=cast<GlobalVariable>(value);auto *existing=out->getNamedValue(g->getName());auto *target=dyn_cast_or_null<GlobalVariable>(existing);
   // Compiler-local constants have no cross-unit symbol identity. Reuse only
   // an identical constant; otherwise let LLVM give the fresh one a new name.
   if(g->hasLocalLinkage() && g->isConstant() && target && !owned(*target,unit) &&
       (!target->hasInitializer() || target->getValueType()!=g->getValueType() || target->getInitializer()!=g->getInitializer())){existing=nullptr;target=nullptr;}
   if(existing && (!target || target->getValueType()!=g->getValueType() || target->getAddressSpace()!=g->getAddressSpace() || target->isConstant()!=g->isConstant() || target->getThreadLocalMode()!=g->getThreadLocalMode()))report_fatal_error("native refresh changes storage ABI");
   if(!target) {
    target=new GlobalVariable(*out,g->getValueType(),g->isConstant(),g->getLinkage(),nullptr,g->getName(),nullptr,g->getThreadLocalMode(),g->getAddressSpace());target->copyAttributesFrom(g);
   } else if(g->hasInitializer() && !g->isWeakForLinker() && !g->isConstant() && !owned(*target,unit))report_fatal_error("native refresh would overwrite foreign storage");
   map[g]=target;
  }
 }
 std::set<Function *> replaced;
 for(auto [f,linkage]:refreshed)replaced.insert(cast<Function>(map[f]));
 for(auto *value:needed)if(auto *g=dyn_cast<GlobalVariable>(value)) {
  auto *target=cast<GlobalVariable>(map[g]);
  if(!g->isConstant() && g->hasInitializer() && !g->isWeakForLinker() && target->hasInitializer()) {
   std::set<User *> seen;
   std::function<void(User *)> check=[&](User *u){if(!seen.insert(u).second)return;
    if(auto *i=dyn_cast<Instruction>(u)){if(!replaced.count(i->getFunction()))report_fatal_error("mutable native state has an unrefreshed reader/writer");return;}
    if(auto *v=dyn_cast<GlobalVariable>(u))if(v->getName()=="llvm.used" || v->getName()=="llvm.compiler.used")return;
    if(!isa<Constant>(u) || isa<GlobalValue>(u))report_fatal_error("mutable native state escapes its refreshed functions");
    for(auto *next:u->users())check(next);
   };
   for(auto *u:target->users())check(u);
  }
 }
 for(auto *value:needed)if(auto *g=dyn_cast<GlobalVariable>(value)) {
  if(!g->hasInitializer() || g->isWeakForLinker())continue;
  auto *target=cast<GlobalVariable>(map[g]);auto *init=MapValue(g->getInitializer(),map,RF_None);
  if(target->hasInitializer() && target->getInitializer()!=init)report_fatal_error("native refresh changes an existing initializer");
  target->setInitializer(init);
  if(owned(*g,unit)) {
   target->eraseMetadata(LLVMContext::MD_dbg);SmallVector<DIGlobalVariableExpression *> info;g->getDebugInfo(info);
   for(auto *debug:info)target->addDebugInfo(cast<DIGlobalVariableExpression>(MapMetadata(debug,map,RF_None)));
   ++variables;
  }
 }
 for(auto [f,linkage]:refreshed) {
  auto *target=cast<Function>(map[f]);target->deleteBody();target->copyAttributesFrom(f);
  auto arg=target->arg_begin();for(auto &a:f->args())map[&a]=&*arg++;
  SmallVector<ReturnInst *> returns;CloneFunctionInto(target,f,map,CloneFunctionChangeType::DifferentModule,returns);target->setLinkage(linkage);
 }
 if(verifyModule(*out,&errs()))return 1;
 std::error_code ec;raw_fd_ostream file(argv[4],ec,sys::fs::OF_None);if(ec)return 1;WriteBitcodeToFile(*out,file);
 outs()<<"refreshed_functions="<<refreshed.size()<<" owned_variables="<<variables<<" module_assembly_unchanged=1\n";
}
