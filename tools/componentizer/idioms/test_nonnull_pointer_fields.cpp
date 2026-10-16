// SPDX-License-Identifier: GPL-2.0-only
#include "nonnull_pointer_fields.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include <cassert>
#include <fstream>
#include <cstdio>
int main(int argc,char **argv) {
  using namespace llvm;
  assert(argc==2 || argc==3);
  auto *data=btf__new_empty();assert(!libbpf_get_error(data));
  assert(!btf__set_pointer_size(data,8));
  unsigned word=btf__add_int(data,"long unsigned int",8,0);
  unsigned item=btf__add_struct(data,"item",8);
  assert(!btf__add_field(data,"value",word,0,0));
  unsigned other=btf__add_struct(data,"other",8);
  unsigned pointer=btf__add_ptr(data,item),otherPointer=btf__add_ptr(data,other);
  unsigned tagged=btf__add_ptr(data,btf__add_type_tag(data,"nonnull",item));
  unsigned holder=btf__add_struct(data,"holder",40);
  for(auto [name,type,offset]:{std::tuple{"tagged",tagged,0u},
      std::tuple{"rcu",pointer,64u},std::tuple{"nullable",pointer,128u},
      std::tuple{"trusted",pointer,192u},std::tuple{"wrong",pointer,256u}})
    assert(!btf__add_field(data,name,type,offset,0));
  assert(btf__add_struct(data,"holder__safe_rcu",16)>0);
  assert(!btf__add_field(data,"rcu",pointer,0,0));
  assert(!btf__add_field(data,"wrong",otherPointer,64,0));
  assert(btf__add_struct(data,"holder__safe_trusted",8)>0);
  assert(!btf__add_field(data,"trusted",pointer,0,0));
  assert(btf__add_struct(data,"holder__safe_rcu_or_null",8)>0);
  assert(!btf__add_field(data,"nullable",pointer,0,0));
  unsigned array=btf__add_array(data,word,holder,2);
  unsigned nested=btf__add_struct(data,"nested",88);
  assert(!btf__add_field(data,"array",array,64,0));
  unsigned mixed=btf__add_union(data,"mixed",8);
  assert(!btf__add_field(data,"pointer",tagged,0,0));
  assert(!btf__add_field(data,"word",word,0,0));
  unsigned bits=btf__add_struct(data,"bits",8);
  assert(!btf__add_field(data,"pointer",tagged,0,32));
  unsigned trapPrototype=btf__add_func_proto(data,0);
  unsigned trap=btf__add_func(data,"bpf_ebpfos_kop_ud2_terminal",BTF_FUNC_GLOBAL,trapPrototype);
  __u32 length=0;auto *raw=btf__raw_data(data,&length);assert(raw);
  std::ofstream(argv[1],std::ios::binary).write(static_cast<const char *>(raw),length);
  btf__free(data);
  LLVMContext context;Module module("store-contract-controls",context);
  module.setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
  module.getOrInsertNamedMetadata("ebpfos.koperation.bindings")->addOperand(MDNode::get(context,{
      MDString::get(context,"ud2_terminal"),ConstantAsMetadata::get(
          ConstantInt::get(Type::getInt64Ty(context),trap))}));
  ebpfos::ImageTypes types(argv[1],module.getDataLayout());
  unsigned controls=0;
  auto check=[&](const char *name,unsigned root,uint64_t offset,unsigned field,
                 bool expected,int changedAddress=0,bool metadata=true,bool argument=true,
                 bool atomic=false,bool scalar=false,unsigned valueMode=0) {
    auto *ptr=PointerType::get(context,0);
    auto *function=Function::Create(FunctionType::get(Type::getVoidTy(context),{ptr,ptr},false),
        GlobalValue::ExternalLinkage,name,module);
    auto *object=function->getArg(0),*value=function->getArg(1);
    if(argument)object->addAttr(Attribute::get(context,"ebpfos.btf.pointee",std::to_string(root)));
    IRBuilder<> ir(BasicBlock::Create(context,"entry",function));
    // Source checks keep destination obligations separate from stored-value
    // checks. Optional output exercises the full NULL pass, not just lookup.
    auto *body=BasicBlock::Create(context,"body",function);
    auto *done=BasicBlock::Create(context,"done",function);
    ir.CreateCondBr(ir.CreateIsNotNull(object),body,done);
    ir.SetInsertPoint(done);ir.CreateRetVoid();ir.SetInsertPoint(body);
    if(valueMode==2) {
      auto *checked=BasicBlock::Create(context,"value.checked",function);
      ir.CreateCondBr(ir.CreateIsNotNull(value),checked,done);ir.SetInsertPoint(checked);
    }
    if(valueMode==3)value->addAttr(Attribute::NonNull);
    auto *address=ir.CreateGEP(ir.getInt8Ty(),object,ir.getInt64(offset+changedAddress));
    Value *stored=valueMode==1 ? ConstantPointerNull::get(ptr) : static_cast<Value *>(value);
    auto *store=ir.CreateStore(scalar ? static_cast<Value *>(ir.getInt64(1)):stored,address);
    if(atomic) {store->setAtomic(AtomicOrdering::Release);store->setAlignment(Align(8));}
    if(metadata)store->setMetadata("ebpfos.btf.access",MDNode::get(context,{
        ConstantAsMetadata::get(ir.getInt64(root)),ConstantAsMetadata::get(ir.getInt64(offset)),
        ConstantAsMetadata::get(ir.getInt64(field))}));
    ir.CreateRetVoid();
    bool actual=ebpfos::requiredStoredPointer(*store,types);
    std::printf("%s,%u,%u,%u,%u\n",name,actual,expected,
        expected && valueMode!=1 && valueMode!=2,expected && valueMode==1);
    assert(actual==expected);++controls;
  };
  std::puts("case,required,expected,expected_checks,expected_conflicts");
  check("tagged_nonnull",holder,0,tagged,true);
  check("stock_rcu",holder,8,pointer,true);
  check("stock_trusted",holder,24,pointer,true);
  check("stock_nullable",holder,16,pointer,false);
  check("wrong_schema_pointee",holder,32,pointer,false);
  check("wrong_field_type",holder,0,pointer,false);
  check("past_record",holder,40,pointer,false);
  check("partial_cell",holder,1,tagged,false);
  check("stale_address",holder,8,pointer,false,8);
  check("missing_description",holder,8,pointer,false,0,false);
  check("unknown_root",holder,8,pointer,false,0,true,false);
  check("scalar_value",holder,8,pointer,false,0,true,true,false,true);
  check("atomic_pointer_store",holder,8,pointer,false,0,true,true,true);
  check("nested_fixed_array",nested,56,pointer,true);
  check("past_fixed_array",nested,96,pointer,false);
  check("mixed_union",mixed,0,tagged,false);
  check("bitfield",bits,0,tagged,false);
  check("literal_null",holder,8,pointer,true,0,true,true,false,false,1);
  check("source_guarded",holder,8,pointer,true,0,true,true,false,false,2);
  check("optimizer_only",holder,8,pointer,true,0,true,true,false,false,3);
  assert(!verifyModule(module,&errs()));
  if(argc==3) {
    std::error_code error;raw_fd_ostream output(argv[2],error,sys::fs::OF_Text);
    assert(!error);module.print(output,nullptr);
  }
  std::fprintf(stderr,"controls=%u\n",controls);
}
