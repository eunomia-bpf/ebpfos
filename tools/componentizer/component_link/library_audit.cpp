// SPDX-License-Identifier: GPL-2.0-only
// Audit ordinary component calls and the image-local instruction relocations
// retained in compiled IR. No bytecode, bodies or contracts are rewritten.
#include "../btf_image.h"
#include "../plan/koperation_result.h"
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/Module.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <map>
#include <set>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=3){errs()<<"usage: library-audit COMPONENT.bc IMAGE_BTF\n";return 2;}
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module){error.print(argv[0],errs());return 3;}
 ebpfos::BTF image(argv[2]);if(!image.data)return 4;
 std::map<unsigned,std::set<std::string>> operations;
 if(auto *table=module->getNamedMetadata("ebpfos.koperation.bindings"))
  for(auto *row:table->operands()) {
   if(row->getNumOperands()!=2)continue;
   auto *name=dyn_cast<MDString>(row->getOperand(0));auto *id=mdconst::dyn_extract<ConstantInt>(row->getOperand(1));
   if(name&&id&&id->getZExtValue())operations[id->getZExtValue()].insert(name->getString().str());
  }
 json::Array functions,failures;unsigned descriptors=0;
 for(auto &function:*module) {
  if(function.isDeclaration())continue;
  unsigned internal=0,native=0,unresolved=0,machine=0,helpers=0;
  for(auto &instruction:instructions(function)) {
   auto *call=dyn_cast<CallBase>(&instruction);if(!call)continue;
   if(call->isInlineAsm()) {
    auto *assembly=cast<InlineAsm>(call->getCalledOperand());if(assembly->getAsmString().empty())continue;
    ++machine;unsigned id=ebpfos::koperationFunction(instruction);
    if(ebpfos::protectedCallTarget(*call)) {
     auto *binding=ebpfos::existingKoperationMetadata(instruction,"ebpfos.asm.protected-call");
     id=mdconst::extract<ConstantInt>(binding->getOperand(1))->getZExtValue();
    }
    auto found=operations.find(id);std::string name;
    if(found!=operations.end()&&found->second.size()==1)name="bpf_ebpfos_kop_"+*found->second.begin();
    auto matches=image.find(BTF_KIND_FUNC,name);
    if(!id||name.empty()||matches.size()!=1||matches[0]!=id)
     failures.push_back(json::Object{{"function",function.getName().str()},{"compiled_id",int64_t(id)},
         {"symbol",name},{"image_id",matches.size()==1?int64_t(matches[0]):0}});
    ++descriptors;continue;
   }
   auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
   if(callee) {
    if(callee->isIntrinsic())continue;
    if(!callee->isDeclaration())++internal;
    else if(callee->getSection()==".ksyms")++native;
    else ++unresolved;
   } else if(auto *cast=dyn_cast<ConstantExpr>(call->getCalledOperand());cast&&cast->getOpcode()==Instruction::IntToPtr&&isa<ConstantInt>(cast->getOperand(0)))++helpers;
   else ++unresolved;
  }
  functions.push_back(json::Object{{"function",function.getName().str()},{"arguments",int(function.arg_size())},
      {"internal_direct_calls",internal},{"native_direct_calls",native},{"machine_calls",machine},
      {"helper_calls",helpers},{"unresolved_calls",unresolved}});
 }
 bool failed=!failures.empty();
 outs()<<json::Value(json::Object{{"functions",std::move(functions)},{"descriptor_calls",descriptors},
     {"binding_failures",std::move(failures)},{"source_modified",false}})<<'\n';
 return failed?5:0;
}
