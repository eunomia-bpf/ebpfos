// SPDX-License-Identifier: GPL-2.0-only
#include "object_writes.h"
#include "llvm/IR/IRBuilder.h"
#include <cassert>
#include <fstream>

int main(int argc,char **argv) {
  assert(argc==2);
  auto *data=btf__new_empty();assert(!libbpf_get_error(data));
  int word=btf__add_int(data,"word",8,BTF_INT_SIGNED);
  int pointer=btf__add_ptr(data,word);
  int proto=btf__add_func_proto(data,word);
  assert(btf__add_func_param(data,"address",pointer)==0);
  int native=btf__add_func(data,"decoded_write",BTF_FUNC_GLOBAL,proto);
  int scalarProto=btf__add_func_proto(data,word);
  assert(btf__add_func_param(data,"value",word)==0);
  int scalarNative=btf__add_func(data,"scalar_only",BTF_FUNC_GLOBAL,scalarProto);
  unsigned bytes;auto *raw=btf__raw_data(data,&bytes);assert(raw);
  std::ofstream file(argv[1],std::ios::binary);file.write((const char *)raw,bytes);file.close();
  ebpfos::BTF image(argv[1]);assert(image.data);
  llvm::LLVMContext context;llvm::Module module("writer-roles",context);
  llvm::IRBuilder<> builder(context);unsigned cases=0;
  auto *ft=llvm::FunctionType::get(builder.getVoidTy(),{builder.getPtrTy()},false);
  auto *function=llvm::Function::Create(ft,llvm::GlobalValue::ExternalLinkage,"store",module);
  builder.SetInsertPoint(llvm::BasicBlock::Create(context,"entry",function));
  builder.CreateStore(builder.getInt64(0),function->getArg(0));builder.CreateRetVoid();
  assert(ebpfos::writesThroughObject(*function->getArg(0),image));
  for(unsigned mode=0;mode<4;mode++) {
    auto *owner=llvm::Function::Create(ft,llvm::GlobalValue::ExternalLinkage,
        "protected-store"+std::to_string(mode),module);
    auto *entry=llvm::BasicBlock::Create(context,"entry",owner);
    auto *normal=llvm::BasicBlock::Create(context,"normal",owner);
    auto *fault=llvm::BasicBlock::Create(context,"fault",owner);
    builder.SetInsertPoint(entry);
    auto *assembly=llvm::InlineAsm::get(ft,"","r,!i,~{memory}",true);
    auto *call=builder.CreateCallBr(ft,assembly,normal,{fault},{owner->getArg(0)});
    if(mode!=3)call->setMetadata("ebpfos.asm.protected-store",llvm::MDNode::get(context,{}));
    ebpfos::describeProtectedStoreMemory(*call,0,mode==2?3:8,mode!=1);
    builder.SetInsertPoint(normal);builder.CreateRetVoid();
    builder.SetInsertPoint(fault);builder.CreateRetVoid();
    assert(ebpfos::writesThroughObject(*owner->getArg(0),image)==(mode==0));
    cases++;
  }
  llvm::outs()<<"OBJECT_WRITER_CONTROLS "<<cases+1<<"\n";btf__free(data);
}
