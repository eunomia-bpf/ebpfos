// SPDX-License-Identifier: GPL-2.0-only
// Test the actual ConstantMerge result after compiler-local symbol renaming.
#include "../idioms/source_initializer_witnesses.h"
#include "source_static_variables.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv)
{
 if(argc!=3 && argc!=4)return 2;
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module)return 3;
 unsigned found=0,anonymousFound=0,pooledFound=0;
 ebpfos::native_set::StaticDataIdentities allocations(argc==4?argv[3]:nullptr);
 ebpfos::native_set::SourceStaticVariables bindings(argc==4?argv[3]:nullptr,allocations);
 for(auto &global:module->globals()) {
  SmallVector<DIGlobalVariableExpression *,4> descriptions;global.getDebugInfo(descriptions);
  bool named=false,anonymous=false;
  for(auto *description:descriptions) {
   auto *variable=description->getVariable();
   named|=!variable->getName().empty();
   anonymous|=variable->getName().empty() && variable->getLinkageName().empty();
  }
  if(!named && anonymous) {
   global.setName("__compiler_anonymous_"+std::to_string(anonymousFound++));
   global.setLinkage(GlobalValue::WeakODRLinkage);
   if(argc==4) {
    auto original=bindings.find(global,false);if(!original)return 10;
    pooledFound+=descriptions.size()>1;
    if(descriptions.size()>1) {
     unsigned unique=0,ambiguous=0;
     for(auto *description:descriptions) {
      global.eraseMetadata(LLVMContext::MD_dbg);global.addDebugInfo(description);
      bool binds=bool(bindings.find(global,false));unique+=binds;ambiguous+=!binds;
      global.eraseMetadata(LLVMContext::MD_dbg);
      for(auto *item:descriptions)global.addDebugInfo(item);
      if(!binds) {
       auto *partial=new GlobalVariable(*module,global.getValueType(),true,
           GlobalValue::InternalLinkage,global.getInitializer(),"partial_source_origins");
       partial->setUnnamedAddr(GlobalValue::UnnamedAddr::Global);partial->addDebugInfo(description);
       if(bindings.find(global,false)!=original || bindings.find(*partial,false))return 18;
       partial->eraseFromParent();
      }
     }
     if(!unique || !ambiguous || bindings.find(global,false)!=original)return 19;
    }
    // Every origin must resolve, including one added to a valid pooled object.
    for(auto &other:module->globals())if(&other!=&global) {
     SmallVector<DIGlobalVariableExpression *,4> info;other.getDebugInfo(info);
     if(info.empty() || llvm::any_of(info,[](auto *d) {
       return !d->getVariable()->getName().empty();
     }))continue;
     global.addDebugInfo(info.front());
     if(bindings.find(global,false))return 17;
     global.eraseMetadata(LLVMContext::MD_dbg);
     for(auto *description:descriptions)global.addDebugInfo(description);
     break;
    }
    auto *initializer=global.getInitializer();
    auto *data=dyn_cast<ConstantDataSequential>(initializer);if(!data)return 11;
    SmallVector<Constant *,16> values;
    for(unsigned i=0;i<data->getNumElements();++i) {
     auto *value=data->getElementAsConstant(i);
     values.push_back(i?value:ConstantExpr::getXor(value,ConstantInt::get(value->getType(),1)));
    }
    global.setInitializer(ConstantArray::get(cast<ArrayType>(global.getValueType()),values));
    if(!isa<ConstantDataSequential>(global.getInitializer()) || bindings.find(global,false))return 12;
    global.setInitializer(initializer);
    global.setConstant(false);if(bindings.find(global,false))return 13;global.setConstant(true);
    auto *duplicate=new GlobalVariable(*module,global.getValueType(),true,
        GlobalValue::InternalLinkage,initializer,"duplicate_source_location");
    duplicate->setUnnamedAddr(GlobalValue::UnnamedAddr::Global);
    for(auto *description:descriptions)duplicate->addDebugInfo(description);
    if(bindings.find(global,false))return 14;
    duplicate->eraseMetadata(LLVMContext::MD_dbg);
    for(auto *description:descriptions) {
     auto *v=description->getVariable();
     auto *unknown=DIBasicType::get(context,dwarf::DW_TAG_unspecified_type,"opaque storage type");
     auto *opaque=DIGlobalVariable::getDistinct(context,v->getScope(),v->getName(),v->getLinkageName(),
         v->getFile(),v->getLine(),unknown,true,true,v->getStaticDataMemberDeclaration(),
         v->getTemplateParams(),v->getAlignInBits(),v->getAnnotations());
     duplicate->addDebugInfo(DIGlobalVariableExpression::get(context,opaque,description->getExpression()));
    }
    if(bindings.find(global,false))return 20;duplicate->eraseFromParent();
    // Equal bytes at a different recorded location cannot recover identity.
    auto *v=descriptions.front()->getVariable();
    auto *wrong=DIGlobalVariable::getDistinct(context,v->getScope(),v->getName(),v->getLinkageName(),
        v->getFile(),v->getLine()+1000000,v->getType(),true,true,
        v->getStaticDataMemberDeclaration(),v->getTemplateParams(),v->getAlignInBits(),v->getAnnotations());
    global.eraseMetadata(LLVMContext::MD_dbg);
    global.addDebugInfo(DIGlobalVariableExpression::get(context,wrong,DIExpression::get(context,{})));
    if(bindings.find(global,false))return 15;
    global.eraseMetadata(LLVMContext::MD_dbg);for(auto *description:descriptions)global.addDebugInfo(description);
    if(bindings.find(global,false)!=original)return 16;
   }
   continue;
  }
  if(!named||!anonymous)continue;
  using Lookup=ebpfos::native_set::SourceStaticVariables;
  auto key=Lookup::sourceKey(global);if(!key)return 4;
  SmallVector<DIGlobalVariableExpression *,4> declarations,literals;
  for(auto *description:descriptions)
   (description->getVariable()->getName().empty()?literals:declarations).push_back(description);
  if(Lookup::sourceKey(declarations)!=key||Lookup::sourceKey(literals))return 4;
  auto filtered=descriptions;Lookup::sourceDeclarations(global,filtered);
  if(filtered!=declarations)return 4;
  auto anonymousOnly=literals;Lookup::sourceDeclarations(global,anonymousOnly);
  if(anonymousOnly!=literals)return 4;
  global.setConstant(false);auto mutableInfo=descriptions;
  Lookup::sourceDeclarations(global,mutableInfo);global.setConstant(true);
  if(mutableInfo!=descriptions)return 4;
  auto *literal=literals.front();
  auto *expression=DIGlobalVariableExpression::get(context,literal->getVariable(),
      DIExpression::get(context,{dwarf::DW_OP_plus_uconst,0}));
  auto expressionInfo=declarations;expressionInfo.push_back(expression);
  auto savedExpression=expressionInfo;Lookup::sourceDeclarations(global,expressionInfo);
  if(expressionInfo!=savedExpression)return 4;

  bool checkedConflict=false;
  for(auto &other:module->globals())if(&other!=&global) {
   SmallVector<DIGlobalVariableExpression *,2> info;other.getDebugInfo(info);
   if(!Lookup::sourceKey(info)||Lookup::sourceKey(info)==key)continue;
   auto conflict=descriptions;conflict.append(info.begin(),info.end());
   if(Lookup::sourceKey(conflict))return 4;
   checkedConflict=true;break;
  }
  if(!checkedConflict)return 4;
  // Match extraction: original C-local identity survives LLVM promotion.
  global.setLinkage(GlobalValue::WeakODRLinkage);
  global.setName("__compiler_merged_"+std::to_string(found++));
 }
 if(found!=1 || (argc==4 && (anonymousFound!=3 || pooledFound!=1)) || verifyModule(*module,&errs()))return 5;
 std::error_code ec;raw_fd_ostream out(argv[2],ec);if(ec)return 6;
 WriteBitcodeToFile(*module,out);return 0;
}
