// SPDX-License-Identifier: GPL-2.0-only
#include "native_entry_abi.h"
#include "native_scalar_record_registers.h"
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Verifier.h>
#include <cassert>
#include <cstdio>
#include <fstream>
using u32=uint32_t;
#define btf_type_by_id btf__type_by_id
#include "../../../kernel/kernel/ebpfos/function_scalar_record_abi.h"
#undef btf_type_by_id
using namespace llvm;
int main(int argc,char **argv) {
 assert(argc==2);unsigned checks=0;
 for(unsigned mode=0;mode<26;++mode) {
  auto *n=btf__new_empty(),*c=btf__new_empty();
  int word=btf__add_int(n,"unsigned long",8,0),small=btf__add_int(n,"unsigned int",4,0);
  int field=word;
  if(mode==2)field=btf__add_ptr(n,word);
  if(mode==3)field=btf__add_float(n,"double",8);
  if(mode==4)field=small;
  if(mode==17)field=btf__add_type_tag(n,"unknown",word);
  int rec=btf__add_struct(n,"record",mode==5?24:mode==1?8:16);
  assert(btf__add_field(n,"lo",field,0,mode==18?64:0)==0);
  if(mode!=1)assert(btf__add_field(n,"hi",word,mode==6?72:64,0)==0);
  int input=rec;
  if(mode==12 || mode==13)input=btf__add_typedef(n,"alias",rec);
  if(mode==14)input=btf__add_const(n,rec);
  if(mode==11 || mode==13)assert(btf__add_decl_tag(n,"field:protected",rec,0)>0);
  int pointer=btf__add_ptr(n,word);
  int result=mode==16?btf__add_ptr(n,rec):word;
  int np=btf__add_func_proto(n,result);
  assert(btf__add_func_param(n,"a",mode==19?word:input)==0);
  assert(btf__add_func_param(n,"b",mode==15?pointer:mode==19?word:input)==0);
  if(mode==7)assert(btf__add_func_param(n,"c",input)==0);
  int nf=btf__add_func(n,"entry",BTF_FUNC_GLOBAL,np);
  int cw=btf__add_int(c,"unsigned long",8,0),cs=btf__add_int(c,"unsigned int",4,0);
  int cp=btf__add_func_proto(c,cw);unsigned count=mode==1||mode==19?2:mode==8?3:4;
  for(unsigned i=0;i<count;++i)assert(btf__add_func_param(c,"word",mode==9&&i==1?cs:cw)==0);
  int cf=btf__add_func(c,"entry",BTF_FUNC_GLOBAL,cp);
  if(mode==10)assert(btf__add_decl_tag(c,"arg:range:3",cf,0)>0);
  if(mode==20)assert(btf__add_decl_tag(n,"arg:range:3",nf,0)>0);
  bool expected=mode==0 || mode==1 || mode==12 || mode>=21;
  assert(ebpfos::component_link::scalarRecordInputs(n,nf,c,cf)==expected);
  assert(cell_scalar_record_inputs(n,btf__type_by_id(n,nf),btf__type_by_id(n,btf__type_by_id(n,nf)->type),c,btf__type_by_id(c,cf),false)==expected);
  if(expected)assert(ebpfos::component_link::entryTypeRefusal(n,nf,c,cf).empty());
  if(mode==19)assert(ebpfos::component_link::entryTypeRefusal(n,nf,c,cf).empty());
  ++checks;
  if(mode==0 || mode>=21) {
   __u32 length;auto *bytes=btf__raw_data(n,&length);std::string path=std::string(argv[1])+"/record.btf";
   {std::ofstream file(path,std::ios::binary);file.write((const char *)bytes,length);}
   LLVMContext context;Module module("record-register-ABI",context);module.setDataLayout("e-p:64:64");
   module.setTargetTriple("bpf");DIBuilder debug(module);auto *file=debug.createFile("input.c","/");
   debug.createCompileUnit(dwarf::DW_LANG_C11,file,"ABI controls",false,"",0);
   auto *integer=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
   auto *record=debug.createStructType(file,"record",file,1,128,64,DINode::FlagZero,nullptr,debug.getOrCreateArray({}));
   record=MDNode::replaceWithDistinct(record->clone());
   debug.replaceArrays(record,debug.getOrCreateArray({debug.createMemberType(record,"lo",file,1,64,0,0,DINode::FlagZero,integer),debug.createMemberType(record,"hi",file,1,64,0,64,DINode::FlagZero,integer)}));
   auto *fn=Function::Create(FunctionType::get(Type::getInt64Ty(context),
       {Type::getInt64Ty(context),Type::getInt64Ty(context),Type::getInt64Ty(context),Type::getInt64Ty(context)},false),GlobalValue::ExternalLinkage,"entry",module);
   auto *physical=debug.createSubroutineType(debug.getOrCreateTypeArray({integer,integer,integer,integer,integer}));
   auto *scope=debug.createFunction(file,"entry","entry",file,1,physical,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);fn->setSubprogram(scope);
   auto *logical=debug.createSubroutineType(debug.getOrCreateTypeArray({integer,record,record}));
   if(mode!=24)fn->setMetadata("ebpfos.source.value-abi",MDNode::get(context,{logical}));
   IRBuilder<> builder(BasicBlock::Create(context,"entry",fn));
   if(mode==25)builder.CreateAdd(fn->getArg(0),fn->getArg(1),"before.argument.descriptions");
   auto *ret=builder.CreateRet(builder.getInt64(0));
   auto *a=debug.createAutoVariable(scope,"a",file,1,record,true),*b=debug.createAutoVariable(scope,"b",file,1,record,true);
   for(unsigned i=0;i<4;++i) {
    auto *expression=debug.createExpression({dwarf::DW_OP_LLVM_fragment,
        (mode==21?1-i%2:i%2)*64,mode==23?32u:64u});
    debug.insertDbgValueIntrinsic(fn->getArg(i),mode==22?(i<2?b:a):(i<2?a:b),expression,DILocation::get(context,1,0,scope),ret);
   }
   debug.finalize();assert(!verifyModule(module,&errs()));
   std::string before,after;raw_string_ostream first(before);module.print(first,nullptr);first.flush();
   ebpfos::ImageTypes types(path.c_str(),module.getDataLayout());
   assert(component_link::nativeScalarRecordRegisters(*fn,types,nf)==(mode==0));
   raw_string_ostream second(after);module.print(second,nullptr);second.flush();assert(before==after);++checks;
  }
  btf__free(n);btf__free(c);
 }
 for(unsigned mode=0;mode<12;++mode) {
  auto *n=btf__new_empty(),*c=btf__new_empty();
  int word=btf__add_int(n,"unsigned long",8,0);
  int field=mode==2?btf__add_ptr(n,word):mode==3?btf__add_const(n,word):word;
  int rec=btf__add_struct(n,"result",mode==4?8:16);
  btf__add_field(n,"first",field,0,mode==5?64:0);
  btf__add_field(n,"second",word,mode==6?72:64,0);
  if(mode==7)btf__add_decl_tag(n,"field:protected",rec,1);
  int result=mode==1?btf__add_typedef(n,"result_t",rec):rec;
  int np=btf__add_func_proto(n,result);btf__add_func_param(n,"input",word);
  int nf=btf__add_func(n,"entry",BTF_FUNC_GLOBAL,np);
  int cw=btf__add_int(c,"unsigned long",mode==8?4:8,0);
  int cp=btf__add_func_proto(c,cw);btf__add_func_param(c,"input",cw);
  int cf=btf__add_func(c,"entry",BTF_FUNC_GLOBAL,cp);
  if(mode!=9)btf__add_decl_tag(c,"ebpfos:native-result2",cf,mode==10?0:-1);
  if(mode==11)btf__add_decl_tag(c,"field:protected",cw,-1);
  bool shape=mode==0 || mode==1 || mode>=8;
  assert(ebpfos::component_link::nativeResult2Type(n,result)==shape);
  assert(cell_native_result2_type(n,result)==shape);
  bool expected=mode==0 || mode==1;
  assert(ebpfos::component_link::nativeResult2Register(n,result,c,cw,cf)==expected);
  assert(ebpfos::component_link::entryTypeRefusal(n,nf,c,cf).empty()==expected);
  checks+=4;btf__free(n);btf__free(c);
 }
 // Mixed-width result fields still fill exactly two INTEGER eightbytes.
 // Each complete native field must keep its width, alignment and contracts.
 for(const auto &layout:std::vector<std::vector<unsigned>>{{8,4,4},{4,4,8},{4,4,4,4},
     {2,2,4,8},{1,1,2,4,8},{8,2,2,1,1,2},std::vector<unsigned>(16,1)})
 for(unsigned mode=0;mode<12;++mode) {
  auto *n=btf__new_empty(),*c=btf__new_empty();
  int word=btf__add_int(n,"word",8,0),cw=btf__add_int(c,"word",8,0);
  std::vector<int> fields;
  for(unsigned i=0;i<layout.size();++i) {
   int field=btf__add_int(n,("field"+std::to_string(i)).c_str(),layout[i],BTF_INT_SIGNED);
   if(!i && mode==2)field=btf__add_ptr(n,word);
   if(!i && mode==3)field=btf__add_float(n,"floating",layout[i]);
   if(!i && mode==4)field=btf__add_const(n,field);
   if(!i && mode==10)field=btf__add_int(n,"boolean",1,BTF_INT_BOOL);
   fields.push_back(field);
  }
  int record=btf__add_struct(n,"mixed_result",16);unsigned offset=0;
  for(unsigned i=0;i<fields.size();++i) {
   unsigned actual=offset;
   if(mode==7 && !i)actual+=8;
   if(mode==8 && i+1==fields.size())actual+=8;
   if(mode==9 && !i)actual=layout[0]*8;
   btf__add_field(n,("member"+std::to_string(i)).c_str(),fields[i],actual,mode==1&&!i?1:0);
   offset+=layout[i]*8;
  }
  if(mode==5 || mode==6)btf__add_decl_tag(n,"field:protected",record,mode==5?-1:0);
  unsigned result=mode==11?btf__add_typedef(n,"result_alias",record):record;
  int np=btf__add_func_proto(n,result);btf__add_func_param(n,"input",word);
  int nf=btf__add_func(n,"entry",BTF_FUNC_GLOBAL,np);
  int cp=btf__add_func_proto(c,cw);btf__add_func_param(c,"input",cw);
  int cf=btf__add_func(c,"entry",BTF_FUNC_GLOBAL,cp);
  btf__add_decl_tag(c,"ebpfos:native-result2",cf,-1);
  bool expected=mode==0 || mode==11;
  assert(ebpfos::component_link::nativeResult2Type(n,result)==expected);
  assert(cell_native_result2_type(n,result)==expected);
  assert(ebpfos::component_link::nativeResult2Register(n,result,c,cw,cf)==expected);
  assert(ebpfos::component_link::entryTypeRefusal(n,nf,c,cf).empty()==expected);
  checks+=4;btf__free(n);btf__free(c);
 }
 // Mixed record/scalar inputs retain each scalar's C width, including its
 // normal x86 32-bit narrow-argument extension. Record words stay 64-bit.
 for(unsigned bytes:{1u,2u,4u,8u})for(bool sign:{false,true})for(unsigned mode=0;mode<13;++mode) {
  auto *n=btf__new_empty(),*c=btf__new_empty();
  int nw=btf__add_int(n,"word",8,0),cw=btf__add_int(c,"word",8,0);
  auto enumeration=[&](btf *types,const char *name,unsigned size) {
   int id=size==8?btf__add_enum64(types,name,size,sign):btf__add_enum(types,name,size);
   assert(id>0);
   assert((size==8?btf__add_enum64_value(types,"zero",0):btf__add_enum_value(types,"zero",0))==0);
   return id;
  };
  int narrow=mode==11?enumeration(n,"scalar_enum",bytes):btf__add_int(n,"scalar",bytes,sign?BTF_INT_SIGNED:0);
  if(mode==1)narrow=btf__add_const(n,narrow);
  if(mode==2)narrow=btf__add_type_tag(n,"unsupported",narrow);
  if(mode==6)narrow=btf__add_int(n,"boolean",1,BTF_INT_BOOL);
  if(mode==7)narrow=btf__add_float(n,"floating",8);
  if(mode==8)narrow=btf__add_ptr(n,nw);
  int record=btf__add_struct(n,"record",16);btf__add_field(n,"lo",nw,0,0);btf__add_field(n,"hi",nw,64,0);
  int np=btf__add_func_proto(n,nw);btf__add_func_param(n,"a",record);btf__add_func_param(n,"b",narrow);
  int nf=btf__add_func(n,"entry",BTF_FUNC_GLOBAL,np);
  if(mode==3)btf__add_decl_tag(n,"arg:range:3",nf,1);
  unsigned actual=mode==4?(bytes==4?8:4):bytes;
  int cs=mode==12?enumeration(c,"compiled_enum",actual):btf__add_int(c,"scalar",actual,sign?BTF_INT_SIGNED:0);
  if(mode==10)cs=btf__add_const(c,cs);
  int cp=btf__add_func_proto(c,cw);btf__add_func_param(c,"lo",mode==5?cs:cw);btf__add_func_param(c,"hi",cw);btf__add_func_param(c,"b",cs);
  int cf=btf__add_func(c,"entry",BTF_FUNC_GLOBAL,cp);
  if(mode==9)btf__add_decl_tag(c,"arg:range:3",cf,2);
  bool expected=mode==0 || mode==11 || mode==12 || (mode==5 && bytes==8);
  assert(ebpfos::component_link::scalarRecordInputs(n,nf,c,cf)==expected);
  assert(cell_scalar_record_inputs(n,btf__type_by_id(n,nf),btf__type_by_id(n,btf__type_by_id(n,nf)->type),c,btf__type_by_id(c,cf),false)==expected);
  assert(ebpfos::component_link::entryTypeRefusal(n,nf,c,cf).empty()==expected);
  checks+=3;btf__free(n);btf__free(c);
 }
 std::printf("scalar-record ABI: %u host checks;host/kernel parity and unchanged IR;reordered projections refuse\n",checks);
}
