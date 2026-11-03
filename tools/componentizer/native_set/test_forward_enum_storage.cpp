// SPDX-License-Identifier: GPL-2.0-only
// A stored callback's nominal enum is not an enum value or a call ABI.
#include "../btf/btf_object_layout.h"
#include "compiler_imports.h"
#include "llvm/IR/DIBuilder.h"
#include <cstdio>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  auto *btf=btf__new_empty();btf__add_int(btf,"unsigned long",8,0);
  unsigned e=btf__add_enum(btf,"choice",4);btf__add_enum_value(btf,"FIRST",1);
  unsigned wide=btf__add_enum64(btf,"choice",8,false);btf__add_enum64_value(btf,"FIRST",1);
  unsigned ptr=btf__add_ptr(btf,e),cptr=btf__add_ptr(btf,btf__add_const(btf,e));
  unsigned ret=btf__add_func_proto(btf,e),arg=btf__add_func_proto(btf,0);btf__add_func_param(btf,"value",e);
  unsigned wideRet=btf__add_func_proto(btf,wide),wideArg=btf__add_func_proto(btf,0);btf__add_func_param(btf,"value",wide);
  unsigned retptr=btf__add_ptr(btf,ret),argptr=btf__add_ptr(btf,arg);
  unsigned record=btf__add_struct(btf,"callbacks",16);btf__add_field(btf,"result",retptr,0,0);btf__add_field(btf,"argument",argptr,64,0);
  unsigned bytes;auto *data=btf__raw_data(btf,&bytes);auto *file=fopen(argv[1],"wb");
  if(!file || fwrite(data,1,bytes,file)!=bytes || fclose(file))return 3;
  LLVMContext context;Module module("controls",context);module.setDataLayout("e-p:64:64");
  ebpfos::ImageTypes types(argv[1],module.getDataLayout());DIBuilder debug(module);
  auto *f=debug.createFile("fixture.c","/");debug.createCompileUnit(dwarf::DW_LANG_C11,f,"clang",false,"",0);
  auto forward=[&](StringRef name,unsigned bits=0) {return debug.createForwardDecl(dwarf::DW_TAG_enumeration_type,name,f,f,1,0,bits);};
  auto *nominal=forward("choice"),*wrong=forward("other"),*anonymous=forward("");
  auto complete=[&](unsigned bits,int value) {return debug.createEnumerationType(f,"choice",f,1,bits,bits,debug.getOrCreateArray({debug.createEnumerator("FIRST",value)}),nullptr);};
  auto signature=[&](DIType *result,DIType *argument=nullptr) {SmallVector<Metadata*,2> params{result};if(argument)params.push_back(argument);return debug.createSubroutineType(debug.getOrCreateTypeArray(params));};
  auto callback=[&](DIType *result,DIType *argument=nullptr) {return debug.createPointerType(signature(result,argument),64);};
  auto structure=[&](uint64_t offset=64,uint64_t bits=128) {return debug.createStructType(f,"callbacks",f,1,bits,64,DINode::FlagZero,nullptr,debug.getOrCreateArray({debug.createMemberType(f,"result",f,1,64,64,0,DINode::FlagZero,callback(nominal)),debug.createMemberType(f,"argument",f,1,64,64,offset,DINode::FlagZero,callback(nullptr,nominal))}));};
  unsigned failures=0;outs()<<"case,actual,expected\n";
  auto check=[&](StringRef name,bool actual,bool expected) {outs()<<name<<','<<actual<<','<<expected<<'\n';failures+=actual!=expected;};
  auto layout=[&](unsigned id,DIType *source,bool stored=false) {return ebpfos::objectParameterLayout(types,id,source,stored,!stored);};
  check("callback-result",layout(retptr,callback(nominal),true),true);
  check("callback-argument",layout(argptr,callback(nullptr,nominal),true),true);
  check("complete-containing-record",layout(record,structure()),true);
  check("stored-enum-pointer",layout(ptr,debug.createPointerType(nominal,64),true),true);
  check("direct-enum-value",layout(e,nominal),false);
  check("incoming-enum-object",layout(ptr,debug.createPointerType(nominal,64)),false);
  check("wrong-enum-name",layout(retptr,callback(wrong),true),false);
  check("anonymous-forward-enum",layout(retptr,callback(anonymous),true),false);
  check("sized-forward-enum",layout(retptr,callback(forward("choice",32)),true),false);
  auto *nonempty=DICompositeType::get(context,dwarf::DW_TAG_enumeration_type,"choice",f,1,f,nullptr,0,0,0,DINode::FlagFwdDecl,debug.getOrCreateArray({debug.createEnumerator("FIRST",1)}),0,nullptr);
  auto *annotated=DICompositeType::get(context,dwarf::DW_TAG_enumeration_type,"choice",f,1,f,nullptr,0,0,0,DINode::FlagFwdDecl,debug.getOrCreateArray({}),0,nullptr,nullptr,"",nullptr,nullptr,nullptr,nullptr,nullptr,debug.getOrCreateArray({MDNode::get(context,{MDString::get(context,"contract"),MDString::get(context,"nonnull")})}));
  check("nonempty-forward-enum",layout(retptr,callback(nonempty),true),false);
  check("annotated-forward-enum",layout(retptr,callback(annotated),true),false);
  check("wrong-source-kind",layout(retptr,callback(debug.createForwardDecl(dwarf::DW_TAG_structure_type,"choice",f,f,1)),true),false);
  check("complete-enum",layout(e,complete(32,1)),true);
  check("changed-enum-value",layout(retptr,callback(complete(32,2)),true),false);
  check("changed-enum-width",layout(retptr,callback(complete(64,1)),true),false);
  check("changed-member-offset",layout(record,structure(32)),false);
  check("changed-record-size",layout(record,structure(64,192)),false);
  check("lost-const-qualifier",layout(cptr,debug.createPointerType(nominal,64),true),false);
  check("extra-callback-parameter",layout(retptr,callback(nominal,nominal),true),false);
  check("strict-logical-call-enum",types.describesParameter(e,nominal),false);
  check("physical-return-32",ebpfos::native_set::compilerImportABI(types,FunctionType::get(Type::getInt32Ty(context),false),ret),true);
  check("physical-return-64-refused",ebpfos::native_set::compilerImportABI(types,FunctionType::get(Type::getInt32Ty(context),false),wideRet),false);
  check("physical-argument-32",ebpfos::native_set::compilerImportABI(types,FunctionType::get(Type::getVoidTy(context),{Type::getInt32Ty(context)},false),arg),true);
  check("physical-argument-64-refused",ebpfos::native_set::compilerImportABI(types,FunctionType::get(Type::getVoidTy(context),{Type::getInt32Ty(context)},false),wideArg),false);
  debug.finalize();btf__free(btf);return failures?1:0;
}
