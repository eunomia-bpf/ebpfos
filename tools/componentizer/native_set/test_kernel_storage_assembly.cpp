// SPDX-License-Identifier: GPL-2.0-only
#include "typed_kernel_globals.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/JSON.h"
using namespace llvm;
int main() {
  json::Array rows;
  for(StringRef mode:{"barrier","comment","register","explicit-pointer",
      "live-global","atomic-pointer","symbol","unbound-register",
      "integer-address","cpu","stack","call","unknown","file-assembly",
      "retargeted-source","unmarked-bpf","malformed-source"}) {
    LLVMContext context;Module module("storage-assembly",context);
    module.setTargetTriple("x86_64-pc-linux-gnu");
    module.setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n8:16:32:64-S128");
    auto *ptr=PointerType::getUnqual(context);auto *word=Type::getInt64Ty(context);
    auto *function=Function::Create(FunctionType::get(word,{ptr},false),
        GlobalValue::ExternalLinkage,"observe",module);
    auto *hidden=new GlobalVariable(module,word,false,GlobalValue::InternalLinkage,
        ConstantInt::get(word,7),"hidden");
    IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
    std::string text, constraints;Type *result=word;
    SmallVector<Value *,4> arguments;SmallVector<Type *,4> types;
    bool expected=false;
    if(mode=="barrier" || mode=="comment" || mode=="file-assembly") {
      text=mode=="comment"?"# source comment":"";
      constraints="~{memory}";result=builder.getVoidTy();expected=true;
      if(mode=="file-assembly")module.setModuleInlineAsm(".quad hidden\n");
    } else if(mode=="register") {
      text="xorq $0,$0";constraints="=r,~{flags}";expected=true;
    } else if(mode=="atomic-pointer") {
      text="lock cmpxchgq $2, $1";
      constraints="={ax},=*m,r,0,*m,~{memory},~{dirflag},~{fpsr},~{flags}";
      result=ptr;expected=true;
      arguments={function->getArg(0),ConstantExpr::getIntToPtr(builder.getInt64(1),ptr),
          ConstantPointerNull::get(ptr),function->getArg(0)};
    } else if(mode=="explicit-pointer" || mode=="live-global" || mode=="integer-address" || mode=="cpu" ||
        mode=="retargeted-source" || mode=="unmarked-bpf" || mode=="malformed-source") {
      text=mode=="cpu"?"movq %gs:($1),$0":"movq ($1),$0";constraints="=r,r,~{memory}";
      arguments.push_back(mode=="live-global"?static_cast<Value *>(hidden):
          mode=="integer-address"?static_cast<Value *>(builder.getInt64(123)):function->getArg(0));
      expected=mode=="explicit-pointer" || mode=="live-global" || mode=="retargeted-source";
    } else if(mode=="symbol") {text="movq hidden(%rip),$0";constraints="=r,~{memory}";}
    else if(mode=="unbound-register") {text="movq (%rdi),%rax";constraints="={ax},~{memory}";}
    else if(mode=="stack") {text="pushfq; popq $0";constraints="=r,~{memory}";}
    else {text=mode=="call"?"call hidden":"not_an_instruction";
      constraints="~{memory}";result=builder.getVoidTy();}
    for(auto *value:arguments)types.push_back(value->getType());
    auto *assembly=InlineAsm::get(FunctionType::get(result,types,false),text,constraints,true);
    auto *call=builder.CreateCall(assembly,arguments);
    if(mode=="retargeted-source" || mode=="unmarked-bpf" || mode=="malformed-source") {
      module.setTargetTriple("bpf");
      if(mode=="retargeted-source")
        call->setMetadata("u.original.asm",MDNode::get(context,{MDString::get(context,text)}));
      if(mode=="malformed-source")
        call->setMetadata("u.original.asm",MDNode::get(context,{ConstantAsMetadata::get(builder.getInt64(1))}));
    }
    if(mode=="atomic-pointer")for(unsigned index:{0U,3U})
      call->addParamAttr(index,Attribute::get(context,Attribute::ElementType,word));
    builder.CreateRet(builder.getInt64(0));
    if(verifyModule(module,&errs()))return 2;
    std::string before;raw_string_ostream(before)<<module;
    bool closed=ebpfos::native_set::kernelStorageAssemblyOperands(*call);
    auto uses=ebpfos::native_set::kernelStorageUses(module);
    bool opaque=mode=="file-assembly" || !expected;
    bool live=mode=="live-global";
    std::string after;raw_string_ostream(after)<<module;
    bool passed=closed==expected && uses.opaque==opaque && uses.live.contains(hidden)==live && before==after;
    rows.push_back(json::Object{{"case",mode.str()},{"operand_closed",closed},
        {"opaque",uses.opaque},{"global_live",uses.live.contains(hidden)},
        {"source_unchanged",before==after},{"passed",passed}});
    if(!passed){outs()<<json::Value(std::move(rows))<<'\n';return 1;}
  }
  outs()<<json::Value(std::move(rows))<<'\n';
}
