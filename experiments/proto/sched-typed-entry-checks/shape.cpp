// SPDX-License-Identifier: GPL-2.0-only
// Expose a nominal typed input as a checked precondition, never a pointer cast.
#include "tools/componentizer/btf_object_layout.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/JSON.h"
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=5)return 2;LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);if(!module)return 3;
 auto *function=module->getFunction(argv[2]);if(!function||function->isDeclaration())return 4;
 auto *scope=function->getSubprogram();if(!scope||!scope->getType()||scope->getType()->getTypeArray().size()!=function->arg_size()+1)return 5;
 ebpfos::ImageTypes image(argv[3],module->getDataLayout());DIBuilder debug(*module,true);
 DenseMap<DILocalVariable *,DILocalVariable *> replaced;SmallVector<Metadata *,8> retained;json::Array arguments;
 for(auto &argument:function->args()){
  if(!argument.getType()->isPointerTy()||argument.getType()->getPointerAddressSpace()||argument.hasByValAttr()||argument.hasStructRetAttr()||argument.hasInAllocaAttr()||argument.hasPreallocatedAttr())continue;
  auto *description=dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[argument.getArgNo()+1]);
  auto *pointer=dyn_cast_or_null<DIDerivedType>(description);
  if(!pointer||pointer->getTag()!=dwarf::DW_TAG_pointer_type||!pointer->getAnnotations().empty()||pointer->getSizeInBits()!=64)continue;
  DIType *pointee=pointer->getBaseType();while(auto *alias=dyn_cast_or_null<DIDerivedType>(pointee)){
   if(!alias->getAnnotations().empty()||(alias->getTag()!=dwarf::DW_TAG_const_type&&alias->getTag()!=dwarf::DW_TAG_typedef))break;pointee=alias->getBaseType();
  }
  auto *record=dyn_cast_or_null<DICompositeType>(pointee);if(!record||record->getTag()!=dwarf::DW_TAG_structure_type||record->isForwardDecl()||!record->getAnnotations().empty())continue;
  unsigned id=0;bool conflict=false;
  for(unsigned candidate:image.image.find(BTF_KIND_STRUCT,record->getName()))if(ebpfos::objectParameterLayout(image,candidate,record)){
   if(id){conflict=true;break;}id=candidate;
  }
  if(!id||conflict)continue;
  SmallPtrSet<DILocalVariable *,4> variables;bool valid=true;
  auto inspect=[&](DILocalVariable *variable){if(variable->getScope()!=scope||variable->getArg()!=argument.getArgNo()+1)return;
   if(variable->getType()!=description||!variable->getAnnotations().empty())valid=false;variables.insert(variable);
  };
  for(auto *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))inspect(variable);
  for(auto &instruction:instructions(function)){
   if(auto *variable=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(variable->getVariable());
   for(auto &variable:instruction.getDbgValueRange())inspect(variable.getVariable());
  }
  if(!valid||variables.empty())continue;
  auto annotations=debug.getOrCreateArray({MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:trusted")}),MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:nullable")})});
  for(auto *variable:variables)replaced[variable]=debug.createParameterVariable(scope,variable->getName(),variable->getArg(),variable->getFile(),variable->getLine(),variable->getType(),false,variable->getFlags(),annotations);
  arguments.push_back(json::Object{{"index",int64_t(argument.getArgNo())},{"record",record->getName()},{"image_btf_id",int64_t(id)},{"nullable",true}});
 }
 for(auto *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node);variable&&replaced.count(variable))retained.push_back(replaced[variable]);else retained.push_back(node);
 scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
 for(auto &instruction:instructions(function)){
  if(auto *variable=dyn_cast<DbgVariableIntrinsic>(&instruction))if(replaced.count(variable->getVariable()))variable->setVariable(replaced[variable->getVariable()]);
  for(auto &variable:instruction.getDbgValueRange())if(replaced.count(variable.getVariable()))variable.setVariable(replaced[variable.getVariable()]);
 }
 debug.finalize();if(verifyModule(*module,&errs()))return 6;
 std::error_code error;raw_fd_ostream output(argv[4],error);if(error)return 7;WriteBitcodeToFile(*module,output);
 outs()<<json::Value(json::Object{{"function",function->getName()},{"arguments",std::move(arguments)},{"runtime_instructions_added",0}})<<'\n';
}
