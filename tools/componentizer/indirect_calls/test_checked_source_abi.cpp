// SPDX-License-Identifier: GPL-2.0-only
// Whole record-expansion ABI class controls; no verifier or execution credit.
#include "checked_exports.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Support/FileSystem.h"
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=3)return 2;unsigned controls=0;
  auto require=[&](bool condition){++controls;if(!condition)report_fatal_error("checked source ABI control failed");};
  auto *b=btf__new_empty();require(b && !btf__set_pointer_size(b,8));
  int word=btf__add_int(b,"unsigned long",8,0),small=btf__add_int(b,"unsigned int",4,0);
  int object=btf__add_struct(b,"object",8);require(!btf__add_field(b,"value",word,0,0));
  int pointer=btf__add_ptr(b,object);
  auto record=[&](const char *name,int a,int c,unsigned size=16,unsigned offset=64,unsigned bits=0) {
    int id=btf__add_struct(b,name,size);require(id>0);
    require(!btf__add_field(b,"first",a,0,0));require(!btf__add_field(b,"second",c,offset,bits));return id;
  };
  int pw=record("pointer_word",pointer,word),wp=record("word_pointer",word,pointer),
      pp=record("pointer_pointer",pointer,pointer),ww=record("word_word",word,word);
  int padded=record("padded",pointer,small),shifted=record("shifted",pointer,word,24,128),
      bitfield=record("bitfield",pointer,word,16,64,32),tagged=record("tagged",pointer,word);
  require(btf__add_decl_tag(b,"requires_proof",tagged,0)>0);
  int alias=btf__add_typedef(b,"pair_alias",pw);
  int annotated=btf__add_typedef(b,"annotated_alias",pw);
  require(btf__add_decl_tag(b,"requires_proof",annotated,-1)>0);
  auto proto=[&](std::initializer_list<int> types,const char *name="argument") {
    int id=btf__add_func_proto(b,word);require(id>0);
    for(int type:types)require(!btf__add_func_param(b,name,type));return unsigned(id);
  };
  unsigned ids[]={proto({pw}),proto({wp}),proto({pp}),proto({ww}),proto({small,pw,pointer}),
    proto({pp,pp}),proto({alias})};
  unsigned exhausted=proto({word,word,word,word,word,pw});
  unsigned refusals[]={proto({padded}),proto({shifted}),proto({bitfield}),proto({tagged}),proto({annotated}),proto({pw},"arg__contract")};
  __u32 bytes=0;auto *data=btf__raw_data(b,&bytes);require(data && bytes);
  {std::ofstream f(argv[1],std::ios::binary);f.write(static_cast<const char *>(data),bytes);}
  LLVMContext context;Module native("source-abi",context);
  native.setTargetTriple("x86_64-pc-linux-gnu");native.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  ebpfos::ImageTypes types(argv[1],native.getDataLayout());
  auto *ptr=PointerType::getUnqual(context);auto *i64=Type::getInt64Ty(context);auto *i32=Type::getInt32Ty(context);
  SmallVector<FunctionType *,8> physical{
    FunctionType::get(i64,{ptr,i64},false),FunctionType::get(i64,{i64,ptr},false),
    FunctionType::get(i64,{ptr,ptr},false),FunctionType::get(i64,{i64,i64},false),
    FunctionType::get(i64,{i32,ptr,i64,ptr},false),FunctionType::get(i64,{ptr,ptr,ptr,ptr},false),
    FunctionType::get(i64,{ptr,i64},false)};
  {
    ebpfos::CheckedDispatch dispatch(native,types,true);
    for(unsigned i=0;i<physical.size();++i) {
      ebpfos::CheckedSourceABI abi(types.image,physical[i],ids[i],native.getTargetTriple());
      require(abi.valid && abi.expanded && abi.slots.size()==physical[i]->getNumParams());
      auto *entry=dispatch.entry(physical[i],ids[i]);require(entry && entry->arg_size()<=5);
      auto *witness=native.getFunction((entry->getName()+"_type").str());require(witness);
      std::set<std::pair<unsigned,DIType *>> seen;
      require(types.describes(ids[i],witness->getSubprogram()->getType(),seen,true,true));
      ebpfos::CheckedDispatchABI layout(physical[i],true);
      require(entry->arg_size()==layout.nativeType()->getNumParams());
      unsigned pointerArguments=0;
      for(unsigned slot:layout.pointers){require(physical[i]->getParamType(slot)->isPointerTy());++pointerArguments;}
      require(pointerArguments==layout.pointers.size());
      bool called=false;
      for(auto &instruction:instructions(entry))if(auto *call=dyn_cast<CallInst>(&instruction))
        if(!call->getCalledFunction()) {require(call->getFunctionType()==physical[i]);called=true;}
      require(called);
      require(!ebpfos::CheckedSourceABI(types.image,physical[i],ids[i],"aarch64-linux-gnu").valid);
      require(!ebpfos::CheckedSourceABI(types.image,physical[i],ids[i],"bpf").valid);
      require(!ebpfos::CheckedSourceABI(types.image,physical[i],ids[i],"x86_64-pc-windows-msvc").valid);
      auto *shortABI=FunctionType::get(i64,physical[i]->params().drop_back(),false);
      require(!ebpfos::CheckedSourceABI(types.image,shortABI,ids[i],native.getTargetTriple()).valid);
    }
    for(unsigned id:refusals)require(!dispatch.entry(physical[0],id));
    // SysV spills an entire pair when only one GPR is free; a flat register
    // sequence must never be confused with that memory ABI.
    auto *crossing=FunctionType::get(i64,{i64,i64,i64,i64,i64,ptr,i64},false);
    require(!ebpfos::CheckedSourceABI(types.image,crossing,exhausted,native.getTargetTriple()).valid);
    require(!ebpfos::CheckedSourceABI(types.image,physical[1],ids[0],native.getTargetTriple()).valid);
    // A scalar address cannot describe the record's pointer field.
    require(!ebpfos::CheckedSourceABI(types.image,physical[3],ids[0],native.getTargetTriple()).valid);
  }
  require(!verifyModule(native,&errs()));
  std::error_code error;raw_fd_ostream out(argv[2],error);require(!error);WriteBitcodeToFile(native,out);
  outs()<<json::Value(json::Object{{"controls",controls},{"record_shapes",7},{"kvm",false},{"admitted",0}})<<'\n';
  btf__free(b);
}
