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
 if(argc!=3)return 2;
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module)return 3;
 unsigned found=0;
 for(auto &global:module->globals()) {
  SmallVector<DIGlobalVariableExpression *,4> descriptions;global.getDebugInfo(descriptions);
  bool named=false,anonymous=false;
  for(auto *description:descriptions) {
   auto *variable=description->getVariable();
   named|=!variable->getName().empty();
   anonymous|=variable->getName().empty() && variable->getLinkageName().empty();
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
 if(found!=1||verifyModule(*module,&errs()))return 5;
 std::error_code ec;raw_fd_ostream out(argv[2],ec);if(ec)return 6;
 WriteBitcodeToFile(*module,out);return 0;
}
