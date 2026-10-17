// SPDX-License-Identifier: GPL-2.0-only
// Compose two real bodies and route one TGID to the candidate. This adds an
// explicit helper call and branch; it does not promise zero-cost routing.
#include "../btf_object_layout.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <cerrno>
#include <cstdlib>
using namespace llvm;
int main(int argc, char **argv) {
 if (argc != 7) return 2;
 char *end=nullptr; errno=0; auto tgid=strtoul(argv[4],&end,10);
 if(errno||!tgid||*end||tgid>UINT32_MAX)return 2;
 auto *native=btf__parse(argv[5],nullptr);if(libbpf_get_error(native))return 1;
 int task=btf__find_by_name_kind(native,"task_struct",BTF_KIND_STRUCT);
 const auto *record=task>0?btf__type_by_id(native,task):nullptr;
 unsigned offset=0;bool found=false;
 if(record)for(unsigned i=0;i<btf_vlen(record);++i){
  const auto &member=btf_members(record)[i];
  if(std::string(btf__name_by_offset(native,member.name_off))!="tgid")continue;
  unsigned bits=btf_member_bit_offset(record,i);
  if(bits%8||btf_member_bitfield_size(record,i)||btf__resolve_size(native,member.type)!=4){btf__free(native);return 1;}
  offset=bits/8;found=true;break;
 }
 btf__free(native);if(!found)return 1;
 LLVMContext context; SMDiagnostic error;
 auto original=parseIRFile(argv[1],error,context);
 auto candidate=parseIRFile(argv[2],error,context);
 if(!original||!candidate){error.print(argv[0],errs());return 1;}
 auto *before=original->getFunction(argv[3]);auto *after=candidate->getFunction(argv[3]);
 if(!before||!after||before->isDeclaration()||after->isDeclaration()||
    before->getFunctionType()!=after->getFunctionType()||
    original->getDataLayoutStr()!=candidate->getDataLayoutStr())return 1;
 // Both source interfaces must describe the actual unchanged native layout.
 // Inlining must not hide a changed candidate type behind the old prototype.
 ebpfos::ImageTypes types(argv[5],original->getDataLayout());
 int nativeId=btf__find_by_name_kind(types.image.data,argv[3],BTF_KIND_FUNC);
 auto *nativeFunction=nativeId>0?types.image.type(nativeId):nullptr;
 auto *prototype=nativeFunction?types.image.type(nativeFunction->type):nullptr;
 if(!prototype||!btf_is_func_proto(prototype))return 1;
 for(auto *source:{before,after}){
  auto *scope=source->getSubprogram();auto *signature=scope?scope->getType():nullptr;
  if(!signature||signature->getTypeArray().size()!=btf_vlen(prototype)+1)return 1;
  auto logical=signature->getTypeArray();
  if(!ebpfos::objectParameterLayout(types,prototype->type,dyn_cast_or_null<DIType>(logical[0])))return 1;
  for(unsigned i=0;i<btf_vlen(prototype);++i)
   if(!ebpfos::objectParameterLayout(types,btf_params(prototype)[i].type,dyn_cast_or_null<DIType>(logical[i+1])))return 1;
 }
 if(before->getAttributes().getRetAttrs()!=after->getAttributes().getRetAttrs())return 1;
 for(unsigned i=0;i<before->arg_size();++i)
  if(before->getAttributes().getParamAttrs(i)!=after->getAttributes().getParamAttrs(i))return 1;
 std::string name=argv[3],incoming=name+".agent.candidate";
 before->setName(name+".agent.original");
 auto *router=Function::Create(before->getFunctionType(),before->getLinkage(),name,*original);
 router->copyAttributesFrom(before);router->setSubprogram(before->getSubprogram());
 // The original may read argument memory only. Selection also reads the
 // current task; never retain the original's narrower memory-effects claim.
 router->setMemoryEffects(MemoryEffects::unknown());
 before->replaceAllUsesWith(router);
 before->setLinkage(GlobalValue::InternalLinkage);
 after->setName(incoming);after->setLinkage(GlobalValue::ExternalLinkage);
 auto *replacement=Function::Create(router->getFunctionType(),GlobalValue::ExternalLinkage,incoming,*original);
 auto *entry=BasicBlock::Create(context,"select",router),*newPath=BasicBlock::Create(context,"candidate",router),*oldPath=BasicBlock::Create(context,"original",router);
 IRBuilder<> builder(entry);
 if(auto *scope=router->getSubprogram())
  builder.SetCurrentDebugLocation(DILocation::get(context,scope->getLine(),0,scope));
 auto *helperType=FunctionType::get(PointerType::getUnqual(context),false);
 auto *helper=ConstantExpr::getIntToPtr(builder.getInt64(158),PointerType::getUnqual(context));
 auto *taskPointer=builder.CreateCall(helperType,helper);
 auto *address=builder.CreateGEP(builder.getInt8Ty(),taskPointer,builder.getInt64(offset));
 auto *process=builder.CreateZExt(builder.CreateLoad(builder.getInt32Ty(),address),builder.getInt64Ty());
 builder.CreateCondBr(builder.CreateICmpEQ(process,builder.getInt64(tgid)),newPath,oldPath);
 SmallVector<Value*,8> arguments;for(auto &arg:router->args())arguments.push_back(&arg);
 SmallVector<CallInst*,2> bodies;
 for(auto pair:{std::make_pair(newPath,replacement),std::make_pair(oldPath,before)}){
  builder.SetInsertPoint(pair.first);auto *call=builder.CreateCall(pair.second,arguments);
  call->setCallingConv(before->getCallingConv());bodies.push_back(call);
  if(router->getReturnType()->isVoidTy())builder.CreateRetVoid();else builder.CreateRet(call);
 }
 Linker link(*original);
 if(link.linkInModule(std::move(candidate),Linker::Flags::LinkOnlyNeeded))return 1;
 for(auto *call:bodies){InlineFunctionInfo info;if(!InlineFunction(*call,info).isSuccess())return 1;}
 for(auto *function:{before,original->getFunction(incoming)})if(function&&function->use_empty())function->eraseFromParent();
 if(verifyModule(*original,&errs()))return 1;
 std::error_code ec;raw_fd_ostream out(argv[6],ec,sys::fs::OF_None);if(ec)return 1;
 WriteBitcodeToFile(*original,out);
 outs()<<"process-router: original="<<name<<" selected_tgid="<<tgid<<" helper=158 task_tgid_offset="<<offset<<" added_selection=true\n";
}
