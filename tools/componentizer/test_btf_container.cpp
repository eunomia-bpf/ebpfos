// SPDX-License-Identifier: GPL-2.0-only
// Check address equality and exclusion cases using LLVM and libbpf APIs.
#include "btf_container_pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
  if(argc!=5)return 2;
  if(StringRef(argv[1])=="--mutate") {
    ebpfos::BTF image(argv[2]);StringRef mode=argv[4];
    auto helpers=image.find(BTF_KIND_FUNC,"bpf_rdonly_cast");
    auto parents=image.find(BTF_KIND_STRUCT,"parent");
    if(helpers.size()!=1 || parents.size()!=1)return 2;
    if(mode=="missing-helper") {
      int name=btf__add_str(image.data,"absent_cast");if(name<0)return 1;
      const_cast<btf_type *>(image.type(helpers[0]))->name_off=name;
    } else if(mode=="wrong-helper") {
      auto *proto=const_cast<btf_type *>(image.type(image.type(helpers[0])->type));
      const_cast<btf_param *>(btf_params(proto))[0].type=btf_params(proto)[1].type;
    } else if(mode=="helper-tag") {
      if(btf__add_decl_tag(image.data,"guarded",helpers[0],0)<0)return 1;
    } else if(mode=="bad-layout") {
      auto *parent=const_cast<btf_type *>(image.type(parents[0]));
      const_cast<btf_member *>(btf_members(parent))[2].offset+=8;
    } else if(mode=="ambiguous-parent" || mode=="duplicate-parent" ||
              mode=="recursive-parent" || mode=="tagged-parent") {
      auto *parent=image.type(parents[0]);unsigned size=parent->size;
      SmallVector<std::tuple<std::string,unsigned,unsigned>> fields;
      for(unsigned i=0;i<btf_vlen(parent);++i) {
        auto field=btf_members(parent)[i];fields.emplace_back(
            btf__name_by_offset(image.data,field.name_off),field.type,field.offset);
      }
      if(mode=="ambiguous-parent" || mode=="recursive-parent") {
        auto opaque=image.find(BTF_KIND_STRUCT,"opaque"),children=image.find(BTF_KIND_STRUCT,"child");
        if(opaque.size()!=1 || children.size()!=1)return 1;
        auto snapshot=[&](unsigned original) {
          SmallVector<std::tuple<std::string,unsigned,unsigned>> result;
          auto *record=image.type(original);
          for(unsigned i=0;i<btf_vlen(record);++i) {
            auto field=btf_members(record)[i];result.emplace_back(
                btf__name_by_offset(image.data,field.name_off),field.type,field.offset);
          }
          return result;
        };
        auto original=snapshot(opaque[0]);unsigned bytes=image.type(opaque[0])->size;
        int target=btf__add_struct(image.data,"opaque",bytes+(mode=="ambiguous-parent"?8:0));
        if(target<0)return 1;
        for(auto &field:original)if(btf__add_field(image.data,std::get<0>(field).c_str(),
            std::get<1>(field),std::get<2>(field),0)<0)return 1;
        if(mode=="ambiguous-parent" && btf__add_field(image.data,"changed",
            std::get<1>(original[0]),bytes*8,0)<0)return 1;
        int pointer=btf__add_ptr(image.data,target);if(pointer<0)return 1;
        // Complete the native recursive graph without changing its shape.
        auto *record=const_cast<btf_type *>(image.type(target));
        for(unsigned i=0;i<original.size();++i) {
          auto *field=image.type(std::get<1>(original[i]));
          if(btf_is_ptr(field) && field->type==opaque[0])
            const_cast<btf_member *>(btf_members(record))[i].type=pointer;
        }
        auto child=snapshot(children[0]);bytes=image.type(children[0])->size;
        int clone=btf__add_struct(image.data,"child",bytes);if(clone<0)return 1;
        for(auto &field:child) {
          unsigned type=std::get<1>(field);auto *node=image.type(type);
          if(btf_is_ptr(node) && node->type==opaque[0])type=pointer;
          if(btf__add_field(image.data,std::get<0>(field).c_str(),type,std::get<2>(field),0)<0)return 1;
        }
        for(auto &field:fields)if(std::get<1>(field)==children[0])std::get<1>(field)=clone;
      }
      int id=btf__add_struct(image.data,"parent",size);if(id<0)return 1;
      for(auto &field:fields)if(btf__add_field(image.data,std::get<0>(field).c_str(),
          std::get<1>(field),std::get<2>(field),0)<0)return 1;
      if(btf__add_ptr(image.data,id)<0)return 1;
      if(mode=="tagged-parent" && btf__add_decl_tag(image.data,"owned",id,-1)<0)return 1;
    } else return 2;
    __u32 size;const void *data=btf__raw_data(image.data,&size);
    std::error_code code;raw_fd_ostream output(argv[3],code);
    if(code || !data)return 1;output.write(static_cast<const char *>(data),size);return 0;
  }
  LLVMContext leftContext,rightContext;SMDiagnostic error;
  auto before=parseIRFile(argv[1],error,leftContext),after=parseIRFile(argv[2],error,rightContext);
  if(!before || !after)return 2;
  if(StringRef(argv[4])=="codegen") {
    if(auto *atomic=after->getFunction("atomic_read"))atomic->eraseFromParent();
    std::error_code code;raw_fd_ostream output(argv[1],code);
    if(code)return 2;WriteBitcodeToFile(*after,output);return 0;
  }
  ImageTypes left(argv[3],before->getDataLayout()),right(argv[3],after->getDataLayout());
  unsigned calls=0,comparisons=0;
  for(Function &function:*before) {
    if(function.isDeclaration())continue;
    auto *next=after->getFunction(function.getName());if(!next)return 1;
    SmallVector<LoadInst *> loads,lowered;SmallVector<StoreInst *> stores,nextStores;
    unsigned branches=0,nextBranches=0;
    for(Instruction &i:instructions(function)) {
      if(auto *l=dyn_cast<LoadInst>(&i))loads.push_back(l);
      if(auto *s=dyn_cast<StoreInst>(&i))stores.push_back(s);
      branches+=isa<ICmpInst>(i);
    }
    for(Instruction &i:instructions(next)) {
      if(auto *l=dyn_cast<LoadInst>(&i))lowered.push_back(l);
      if(auto *s=dyn_cast<StoreInst>(&i))nextStores.push_back(s);
      nextBranches+=isa<ICmpInst>(i);
      if(auto *cmp=dyn_cast<ICmpInst>(&i)) {
        auto *address=dyn_cast<Instruction>(cmp->getOperand(0));
        if(address && address->getName().starts_with("container."))return 1;
      }
    }
    if(loads.size()!=lowered.size() || stores.size()!=nextStores.size() || branches!=nextBranches)return 1;
    for(unsigned index=0;index<stores.size();++index) {
      auto a=rawAddress(left,stores[index]->getPointerOperand());
      auto b=rawAddress(right,nextStores[index]->getPointerOperand());
      if(!a || !b || a->offset!=b->offset ||
          cast<Argument>(a->root)->getArgNo()!=cast<Argument>(b->root)->getArgNo() ||
          stores[index]->isVolatile()!=nextStores[index]->isVolatile() ||
          stores[index]->getOrdering()!=nextStores[index]->getOrdering())return 1;
    }
    comparisons+=branches;
    for(unsigned index=0;index<loads.size();++index) {
      auto *a=loads[index],*b=lowered[index];
      if(a->isVolatile()!=b->isVolatile() || a->getOrdering()!=b->getOrdering() ||
          a->getAlign()!=b->getAlign() || a->getSyncScopeID()!=b->getSyncScopeID())return 1;
      auto *gep=dyn_cast<GetElementPtrInst>(b->getPointerOperand());
      auto *cast=gep?dyn_cast<CallInst>(gep->getPointerOperand()):nullptr;
      if(!cast || !cast->getCalledFunction() || cast->getCalledFunction()->getName()!="bpf_rdonly_cast")continue;
      ++calls;
      if(a->isAtomic() || (function.getName()!="nonzero" && function.getName()!="zero" &&
          function.getName()!="guarded" && function.getName()!="integer" &&
          function.getName()!="volatile_read" && function.getName()!="via_inline" &&
          function.getName()!="inline_guarded"))return 1;
      auto original=rawAddress(left,a->getPointerOperand()),base=rawAddress(right,cast->getArgOperand(0));
      APInt offset(64,0);
      if(!original || !base || !gep->accumulateConstantOffset(right.layout,offset))return 1;
      auto *oldArgument=dyn_cast<Argument>(original->root),*argument=dyn_cast<Argument>(base->root);
      if(!oldArgument || !argument || oldArgument->getArgNo()!=argument->getArgNo() ||
          original->offset!=base->offset+offset.getSExtValue())return 1;
      auto *id=dyn_cast<ConstantInt>(cast->getArgOperand(1));
      if(!id || right.image.name(id->getZExtValue())!=
          (function.getName()=="zero"?"front":"parent"))return 1;
    }
  }
  return comparisons && calls==unsigned(std::atoi(argv[4])) ? 0 : 1;
}
