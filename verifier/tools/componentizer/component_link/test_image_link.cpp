// SPDX-License-Identifier: GPL-2.0-only
// Relinking controls: preserve source guards and bind only named storage.
#define main image_link_main
#include "../../../../tools/componentizer/component_link/image_link.cpp"
#undef main
#define main field_relocate_main
#include "../../../../tools/componentizer/component_link/field_relocate.cpp"
#undef main
#define main library_audit_main
#include "library_audit.cpp"
#undef main
#include <llvm/AsmParser/Parser.h>
#include <filesystem>
#include <fstream>
#include <unistd.h>
namespace {
struct Shape { unsigned displacement=16, size=64, padding=0; bool renamed=false, narrow=false, tagged=false; std::string callbackArgument; };
struct Fixture { unsigned root, variable, operation, prototype, native, nativePrototype, word; };
Fixture fixture(const std::string &path, Shape shape) {
 btf *b=btf__new_empty();
 for(unsigned i=0;i<shape.padding;++i)btf__add_int(b,("padding"+std::to_string(i)).c_str(),1,0);
 unsigned word=btf__add_int(b,"u64",8,0), byte=btf__add_int(b,"u8",1,0);
 unsigned member=shape.narrow ? byte : word;
 unsigned callback=0;
 if(!shape.callbackArgument.empty()) {
  unsigned proto=btf__add_func_proto(b,word);
  btf__add_func_param(b,shape.callbackArgument.c_str(),word);
  callback=btf__add_ptr(b,proto);
 }
 unsigned root=btf__add_struct(b,"__percpu_layout",shape.size);
 btf__add_field(b,shape.renamed?"other":"allocation",member,shape.displacement*8,0);
 if(callback)btf__add_field(b,"callback",callback,32*8,0);
 unsigned variable=btf__add_var(b,"__percpu_area",BTF_VAR_GLOBAL_ALLOCATED,root);
 btf__add_datasec(b,".data..percpu",shape.size);btf__add_datasec_var_info(b,variable,0,shape.size);
 unsigned pointer=btf__add_ptr(b,root), proto=btf__add_func_proto(b,word);
 btf__add_func_param(b,"area",pointer);
 unsigned operation=btf__add_func(b,"bpf_ebpfos_kop_percpu_area_read64",BTF_FUNC_GLOBAL,proto);
 unsigned nativeProto=btf__add_func_proto(b,word);
 unsigned native=btf__add_func(b,"native_tick",BTF_FUNC_GLOBAL,nativeProto);
 if(shape.tagged)btf__add_decl_tag(b,"preserve-field-contract",root,0);
 __u32 size;auto *data=btf__raw_data(b,&size);std::ofstream out(path,std::ios::binary);out.write((const char*)data,size);out.close();btf__free(b);
 return {root,variable,operation,proto,native,nativeProto,word};
}
std::unique_ptr<Module> source(LLVMContext &context,Fixture f,const std::string &mode) {
 std::string text="target datalayout = \"e-m:e-p:64:64-i64:64-n32:64-S128\"\n"
 "@__percpu_area = external global {}, section \".ksyms\", !ebpfos.percpu.symbol !0, !ebpfos.percpu.area.root !1\n"
 "declare !ebpfos.native.entry !4 i64 @native_tick()\n"
 "define i64 @body(i64 %dynamic) {\n"
 " %base = call ptr inttoptr(i64 154 to ptr)(ptr @__percpu_area), !ebpfos.btf.pointee !2\n"
 " %null = icmp eq ptr %base, null\n br i1 %null, label %bad, label %live\nbad:\n ret i64 0\nlive:\n"
 "";
 if(StringRef(mode).starts_with("merge")) {
  text+=" %other = call ptr inttoptr(i64 153 to ptr)(ptr @__percpu_area, i32 0)\n"
        " %choose = icmp eq i64 %dynamic, 0\n";
  if(mode=="merge_select" || mode=="merge_null" || mode=="merge_unrelated" || mode=="merge_stale") {
   if(mode=="merge_unrelated")text+=" %unrelated = inttoptr i64 %dynamic to ptr\n";
   text+=" %merged = select i1 %choose, ptr %base, ptr "+
       std::string(mode=="merge_null"?"null":mode=="merge_unrelated"?"%unrelated":"%other")+
       (mode=="merge_stale"?", !ebpfos.btf.pointee !3\n":"\n");
  } else if(mode=="merge_phi") {
   text+=" br i1 %choose, label %left, label %right\nleft:\n br label %join\nright:\n br label %join\njoin:\n"
         " %merged = phi ptr [ %base, %left ], [ %other, %right ]\n";
  } else {
   // A real loop can select the old CPU address on a later iteration.
   text+=" br label %join\njoin:\n"
         " %merged = phi ptr [ %base, %live ], [ %again, %back ]\n"
         " %again = select i1 %choose, ptr %merged, ptr "+std::string(mode=="merge_cycle_null"?"null":"%other")+"\n"
         " br i1 %choose, label %back, label %done\nback:\n br label %join\ndone:\n";
  }
 }
 text+=" %field = getelementptr i8, ptr "+std::string(StringRef(mode).starts_with("merge")?"%merged":mode=="dynamic_descriptor"?"@__percpu_area":"%base")+", i64 "+std::string(StringRef(mode).starts_with("dynamic")?"%dynamic":"16")+
 (mode=="no_coordinate" || mode=="dynamic_untyped" || mode=="dynamic_descriptor"?"\n":", !ebpfos.btf.pointee !3\n")+
 " %value = load i64, ptr %field, !ebpfos.btf.access !5\n"
 " %tick = call i64 @native_tick(), !ebpfos.native.entry !4\n";
 if(mode=="escape")text+=" %integer = ptrtoint ptr %base to i64\n";
 text+=" ret i64 %value\n}\n!0 = !{i32 "+std::to_string(f.variable)+", i32 "+std::to_string(f.root)+"}\n!1 = !{i32 64}\n!2 = !{i64 "+std::to_string(f.root)+", i64 0}\n!3 = !{i64 "+std::to_string(f.root)+", i64 "+(mode=="wrong_gep"?"24":"16")+"}\n!4 = !{!\"native_tick\", !\"native_tick\", i32 "+std::to_string(f.native)+", i32 "+std::to_string(f.nativePrototype)+"}\n!5 = !{i64 "+std::to_string(f.root)+", i64 16, i64 "+std::to_string(f.word)+"}\n";
 SMDiagnostic error;auto m=parseAssemblyString(text,error,context);
 if(mode=="unknown_pointee" || mode=="invalid_pointee")
  for(auto &instruction:instructions(*m->getFunction("body")))if(isa<LoadInst>(instruction)){
   instruction.setMetadata("ebpfos.btf.pointee",MDNode::get(context,
       {constant(context,64,mode=="unknown_pointee"?0:999999),constant(context,64,0)}));break;
  }
 if(!m){error.print("control",errs());throw std::runtime_error("invalid fixture");}
 auto *body=m->getFunction("body");Instruction *where=body->getEntryBlock().getTerminator();
 auto payload=(uint64_t(f.operation)<<24)|16;
 auto *assembly=InlineAsm::get(FunctionType::get(Type::getInt64Ty(context),{PointerType::get(context,0)},false),
      prefix(f.operation,payload),"={r0},{r1},~{memory}",true);
 auto *site=CallInst::Create(assembly->getFunctionType(),assembly,{m->getGlobalVariable("__percpu_area")},"instruction",where);
 if(mode=="dynamic_descriptor")
  for(auto &i:instructions(*body))if(auto *gep=dyn_cast<GetElementPtrInst>(&i)) {
   site->moveAfter(gep);site->setArgOperand(0,gep);break;
  }
 site->addFnAttr(Attribute::get(context,"ebpfos.koperation.func",std::to_string(f.operation)));
 site->addFnAttr(Attribute::get(context,"ebpfos.koperation.payload",std::to_string(payload)));
 site->setMetadata("ebpfos.koperation.func",MDNode::get(context,constant(context,32,f.operation)));
 auto *table=m->getOrInsertNamedMetadata("ebpfos.koperation.bindings");
 table->addOperand(MDNode::get(context,{MDString::get(context,"percpu_area_read64"),constant(context,32,f.operation)}));
 if(mode=="missing_used_binding")table->clearOperands();
 if(mode=="missing_binding_table")m->eraseNamedMetadata(table);
 if(mode=="contradictory_binding") {
  table->clearOperands();
  table->addOperand(MDNode::get(context,{MDString::get(context,"other"),constant(context,32,f.operation)}));
 }
 if(mode=="ordinary_function_id") {
  table->clearOperands();
  site->addFnAttr(Attribute::get(context,"ebpfos.koperation.func",std::to_string(f.native)));
 }
 if(mode=="ordinary_function_no_table") {
  m->eraseNamedMetadata(table);
  site->addFnAttr(Attribute::get(context,"ebpfos.koperation.func",std::to_string(f.native)));
 }
 if(mode=="wrong_descriptor")site->setCalledOperand(InlineAsm::get(assembly->getFunctionType(),prefix(f.operation,payload+1),assembly->getConstraintString(),true));
 if(mode=="wrong_root")m->getGlobalVariable("__percpu_area")->setMetadata("ebpfos.percpu.area.root",MDNode::get(context,constant(context,32,63)));
 DIBuilder debug(*m);auto *file=debug.createFile("fixture.c",".");debug.createCompileUnit(dwarf::DW_LANG_C11,file,"control",false,"",0);
 auto *type=debug.createStructType(file,"__percpu_layout",file,1,64*8,64,DINode::FlagZero,nullptr,debug.getOrCreateArray({}));
 m->getGlobalVariable("__percpu_area")->addDebugInfo(debug.createGlobalVariableExpression(file,"__percpu_area","__percpu_area",file,1,type,false,false));
 debug.finalize();
 if(StringRef(mode).starts_with("constexpr")) {
  auto *root=m->getGlobalVariable("__percpu_area");
  auto *word=Type::getInt64Ty(context);auto *ptr=PointerType::get(context,0);
  unsigned offset=mode=="constexpr_padding"?8:mode=="constexpr_crossing"?20:16;
  Constant *index=ConstantInt::get(word,offset);
  Constant *address=ConstantExpr::getGetElementPtr(Type::getInt8Ty(context),root,ArrayRef<Constant *>{index});
  if(mode=="constexpr_initializer")
   new GlobalVariable(*m,ptr,false,GlobalValue::ExternalLinkage,address,"escaped_initializer");
  else {
   auto *extra=Function::Create(FunctionType::get(word,{word},false),GlobalValue::ExternalLinkage,"constant_use",*m);
   IRBuilder<> builder(BasicBlock::Create(context,"entry",extra));
   if(mode=="constexpr_phi") {
    auto *left=BasicBlock::Create(context,"left",extra),*right=BasicBlock::Create(context,"right",extra);
    auto *join=BasicBlock::Create(context,"join",extra);
    builder.CreateCondBr(builder.CreateICmpEQ(extra->getArg(0),builder.getInt64(0)),left,right);
    builder.SetInsertPoint(left);builder.CreateBr(join);
    builder.SetInsertPoint(right);builder.CreateBr(join);builder.SetInsertPoint(join);
    auto *phi=builder.CreatePHI(ptr,2);phi->addIncoming(address,left);phi->addIncoming(ConstantPointerNull::get(ptr),right);
    builder.CreateRet(builder.CreatePtrToInt(phi,word));
   } else if(mode=="constexpr_integer" || mode=="constexpr_negated" || mode=="constexpr_escape") {
    Constant *bits=ConstantExpr::getPtrToInt(mode=="constexpr_escape"?root:address,word);
    if(mode=="constexpr_negated")bits=ConstantExpr::getSub(builder.getInt64(0),bits);
    builder.CreateRet(builder.CreateAdd(extra->getArg(0),bits));
   } else builder.CreateRet(builder.CreateLoad(word,address));
  }
 }
 return m;
}
}
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 char pattern[]="/tmp/image-link-XXXXXX";auto *directory=mkdtemp(pattern);if(!directory)return 3;
 std::string a=std::string(directory)+"/before.btf",b=std::string(directory)+"/after.btf";
 std::ofstream csv(argv[1]);csv<<"control,expected_success,observed_success,source_structure_equal,passed\n";unsigned failures=0;
 auto check=[&](const char *label,Shape shape,const std::string &mode,bool expected) {
  auto f=fixture(a,{});auto target=fixture(b,shape);bool success=false,structure=false;
  try {
   LLVMContext context;auto m=source(context,f,mode);std::vector<unsigned> opcodes;
   for(auto &fn:*m)for(auto &i:instructions(fn))opcodes.push_back(i.getOpcode());
   ebpfos::BTF old(a.c_str()),next(b.c_str());int first=btf__add_btf(old.data,next.data);
   for(auto &[id,tags]:next.storageDeclTags)old.storageDeclTags[id+first-1]=tags;
   Relocations types(old,next,first-1);Link link(*m,old,next,types);
   link.addresses();link.descriptors();link.annotations();link.symbols();link.nativeEntries();link.root();
   if(verifyModule(*m,&errs()))throw std::runtime_error("invalid linked fixture");
   std::vector<unsigned> after;
   for(auto &fn:*m)for(auto &i:instructions(fn))after.push_back(i.getOpcode());
   structure=opcodes==after;success=structure;
   unsigned materialized=mode=="constexpr_pointer"?1:mode=="constexpr_integer"?2:
       mode=="constexpr_negated"?3:mode=="constexpr_phi"?1:0;
   if(materialized)success=!structure && link.materializedInstructions==materialized;
   if(mode=="missing_used_binding" || mode=="missing_binding_table") {
    auto *bindings=m->getNamedMetadata("ebpfos.koperation.bindings");
    success &= bindings && bindings->getNumOperands()==1 &&
        number(bindings->getOperand(0)->getOperand(1))==target.operation;
   }
   for(auto &i:instructions(*m->getFunction("body"))) {
    if(mode=="unknown_pointee" && isa<LoadInst>(i)){
     auto *marker=i.getMetadata("ebpfos.btf.pointee");
     success &= marker && marker->getNumOperands()==2 && number(marker->getOperand(0))==0 && number(marker->getOperand(1))==0;
    }
    if(auto *gep=dyn_cast<GetElementPtrInst>(&i)) {
     if(StringRef(mode).starts_with("dynamic"))success &= isa<Argument>(gep->getOperand(1));
     else success &= cast<ConstantInt>(gep->getOperand(1))->equalsInt(shape.displacement);
    }
    if(auto *call=dyn_cast<CallInst>(&i);call && call->isInlineAsm()) {
     success &= call->getFnAttr("ebpfos.koperation.func").getValueAsString()==std::to_string(target.operation);
     success &= call->getFnAttr("ebpfos.koperation.payload").getValueAsString()==std::to_string((uint64_t(target.operation)<<24)|shape.displacement);
    }
   }
  } catch(const std::exception &error) { errs()<<label<<": "<<error.what()<<'\n'; }
  bool pass=success==expected;failures+=!pass;csv<<label<<','<<expected<<','<<success<<','<<structure<<','<<pass<<'\n';
 };
 check("same_image",{},"",true);
 check("merged_cpu_select",{32,80,3},"merge_select",true);
 check("merged_cpu_phi",{32,80,3},"merge_phi",true);
 check("merged_cpu_loop",{32,80,3},"merge_cycle",true);
 check("merged_cpu_null_refuses",{32,80,3},"merge_null",false);
 check("merged_cpu_unrelated_refuses",{32,80,3},"merge_unrelated",false);
 check("merged_cpu_null_cycle_refuses",{32,80,3},"merge_cycle_null",false);
 check("merged_cpu_stale_coordinate_refuses",{32,80,3},"merge_stale",false);
 check("recover_used_source_descriptor",{32,80,3},"missing_used_binding",true);
 check("recover_absent_source_table",{32,80,3},"missing_binding_table",true);
 check("explicit_descriptor_disagreement",{},"contradictory_binding",false);
 check("missing_row_is_not_ordinary_native_function",{},"ordinary_function_id",false);
 check("absent_table_is_not_ordinary_native_function",{},"ordinary_function_no_table",false);
 check("unknown_pointee_stays_unknown",{},"unknown_pointee",true);
 check("invalid_nonzero_pointee",{},"invalid_pointee",false);
 check("moved_allocation_and_ids",{32,80,3},"",true);
 check("missing_gep_coordinate",{32,80,3},"no_coordinate",true);
 check("different_allocation",{32,80,3,true},"",false);
 check("changed_member_layout",{32,80,3,false,true},"",false);
 check("changed_member_contract",{32,80,3,false,false,true},"",false);
 check("cross_allocation_read",{60,64,3},"",false);
 check("dynamic_root_coordinate",{32,80,3},"dynamic",false);
 check("identical_layout_dynamic_address",{16,64,3},"dynamic_untyped",true);
 check("identical_layout_dynamic_descriptor",{16,64,3},"dynamic_descriptor",true);
 check("changed_layout_dynamic_address",{32,80,3},"dynamic_untyped",false);
 check("changed_layout_dynamic_descriptor",{32,80,3},"dynamic_descriptor",false);
 check("identical_layout_inexact_dynamic_marker",{16,64,3},"dynamic",false);
 check("identical_layout_invalid_root_extent",{16,64,3},"wrong_root",false);
 check("escaped_root",{32,80,3},"escape",false);
 check("inexact_source_gep",{32,80,3},"wrong_gep",false);
 check("descriptor_bytes_disagree",{32,80,3},"wrong_descriptor",false);
 check("root_extent_disagrees",{32,80,3},"wrong_root",false);
 check("constant_pointer_coordinate",{32,80,3},"constexpr_pointer",true);
 check("constant_integer_coordinate",{32,80,3},"constexpr_integer",true);
 check("constant_negated_coordinate",{32,80,3},"constexpr_negated",true);
 check("constant_phi_predecessor",{32,80,3},"constexpr_phi",true);
 check("constant_padding_refuses",{32,80,3},"constexpr_padding",false);
 check("constant_crossing_refuses",{32,80,3},"constexpr_crossing",false);
 check("constant_initializer_refuses",{32,80,3},"constexpr_initializer",false);
 check("constant_whole_root_escape_refuses",{32,80,3},"constexpr_escape",false);
 for(auto [first,second]:{std::pair{"value","renamed"},
                         std::pair{"value__nullable","value__nullable"},
                         std::pair{"value__nullable","value"},
                         std::pair{"value__nullable","other__nullable"}}) {
  Shape left,right;left.callbackArgument=first;right.callbackArgument=second;
  auto f=fixture(a,left);fixture(b,right);LLVMContext context;auto m=source(context,f,"dynamic_untyped");
  ebpfos::BTF old(a.c_str()),next(b.c_str());unsigned shift=btf__add_btf(old.data,next.data)-1;
  Relocations types(old,next,shift);Link link(*m,old,next,types);
  bool expected=StringRef(first)==second || (!StringRef(first).contains("__") && !StringRef(second).contains("__"));
  bool pass=link.identicalCpuLayout==expected;failures+=!pass;
  csv<<"cpu_callback_"<<first<<"_to_"<<second<<','<<expected<<','<<link.identicalCpuLayout<<",1,"<<pass<<'\n';
 }
 // Several native allocation views can have the same ordinary C record
 // name and layout. Only the corresponding VAR supplies the field owner.
 for (std::string mode : {"same_allocation", "changed_layout", "changed_contract",
                          "missing_allocation", "duplicate_variable", "conflicting_owners"}) {
  auto make=[&](const std::string &path,bool next){
   btf *types=btf__new_empty();unsigned word=btf__add_int(types,"u64",8,0);
   unsigned first=btf__add_struct(types,"native_record",16);btf__add_field(types,"value",word,0,0);
   unsigned chosen=first;
   if(next){
    chosen=btf__add_struct(types,"native_record",mode=="changed_layout"?24:16);
    btf__add_field(types,"value",word,0,0);
    if(mode=="changed_contract")btf__add_decl_tag(types,"preserve-owner-contract",chosen,0);
   }
   btf__add_var(types,next&&mode=="missing_allocation"?"unrelated":"allocation",BTF_VAR_GLOBAL_ALLOCATED,chosen);
   if(next&&mode=="duplicate_variable")btf__add_var(types,"allocation",BTF_VAR_GLOBAL_ALLOCATED,first);
   if(mode=="conflicting_owners")btf__add_var(types,"other",BTF_VAR_GLOBAL_ALLOCATED,first);
   __u32 size;auto *data=btf__raw_data(types,&size);std::ofstream out(path,std::ios::binary);out.write((const char*)data,size);out.close();btf__free(types);
   return std::pair<unsigned,unsigned>{first,chosen};
  };
  auto before=make(a,false),after=make(b,true);ebpfos::BTF old(a.c_str()),next(b.c_str());
  unsigned shift=btf__add_btf(old.data,next.data)-1;
  for(auto &[id,tags]:next.storageDeclTags)old.storageDeclTags[id+shift]=tags;
  Relocations types(old,next,shift);unsigned result=types.type(before.first);
  bool expected=mode=="same_allocation",success=result==after.second;
  bool pass=expected?success:result==0;failures+=!pass;
  csv<<"record_var_"<<mode<<','<<expected<<','<<success<<",1,"<<pass<<'\n';
 }
 for (std::string mode : {"same_interface", "pointer_interface", "changed_arity", "changed_qualifier", "changed_interface_contract",
                          "missing_interface", "conflicting_interfaces"}) {
  auto make=[&](const std::string &path,bool next){
   btf *types=btf__new_empty();unsigned word=btf__add_int(types,"u64",8,0);
   unsigned first=btf__add_struct(types,"interface_record",16);btf__add_field(types,"value",word,0,0);
   unsigned chosen=first;
   if(next){chosen=btf__add_struct(types,"interface_record",16);btf__add_field(types,"value",word,0,0);}
   auto function=[&](const char *name,unsigned record){
    if(next&&mode=="changed_qualifier")record=btf__add_const(types,record);
    unsigned pointer=btf__add_ptr(types,record),proto=btf__add_func_proto(types,word);
    btf__add_func_param(types,"object",pointer);
    if(next&&mode=="changed_arity")btf__add_func_param(types,"extra",word);
    unsigned fn=btf__add_func(types,name,BTF_FUNC_GLOBAL,proto);
    if(next&&mode=="changed_interface_contract")btf__add_decl_tag(types,"source-context-contract",fn,0);
    return pointer;
   };
   unsigned pointer=function(next&&mode=="missing_interface"?"unrelated":"native_api",chosen);
   if(next&&mode=="pointer_interface")btf__add_ptr(types,first);
   if(mode=="conflicting_interfaces")function("other_api",first);
   __u32 size;auto *data=btf__raw_data(types,&size);std::ofstream out(path,std::ios::binary);out.write((const char*)data,size);out.close();btf__free(types);
   return mode=="pointer_interface"?std::pair<unsigned,unsigned>{pointer,pointer}:std::pair<unsigned,unsigned>{first,chosen};
  };
  auto before=make(a,false),after=make(b,true);ebpfos::BTF old(a.c_str()),next(b.c_str());
  unsigned shift=btf__add_btf(old.data,next.data)-1;
  Relocations types(old,next,shift);unsigned result=types.type(before.first);
  bool expected=mode=="same_interface"||mode=="pointer_interface",success=result==after.second;
  bool pass=expected?success:result==0;failures+=!pass;
  csv<<"record_interface_"<<mode<<','<<expected<<','<<success<<",1,"<<pass<<'\n';
 }
 // Equal nominal pointer views do not identify an allocated pointee.
 // Preserve the VAR-selected endpoint through qualifiers; keep all refusals.
 for (std::string mode : {"allocated_pointer", "qualified_pointer", "typedef_pointer",
                          "changed_layout", "changed_qualifier", "changed_contract",
                          "missing_allocation", "duplicate_variable", "conflicting_owners",
                          "duplicate_pointer", "changed_pointer_contract"}) {
  auto make=[&](const std::string &path,bool target){
   btf *types=btf__new_empty();unsigned word=btf__add_int(types,"u64",8,0);
   auto record=[&](unsigned size){unsigned id=btf__add_struct(types,"allocated_object",size);btf__add_field(types,"value",word,0,0);return id;};
   unsigned first=record(16),chosen=target?record(mode=="changed_layout"?24:16):first;
   if(target&&mode=="changed_contract")btf__add_decl_tag(types,"source-owner",chosen,0);
   btf__add_var(types,target&&mode=="missing_allocation"?"unrelated":"object",BTF_VAR_GLOBAL_ALLOCATED,chosen);
   if(target&&mode=="duplicate_variable")btf__add_var(types,"object",BTF_VAR_GLOBAL_ALLOCATED,first);
   if(mode=="conflicting_owners")btf__add_var(types,"other",BTF_VAR_GLOBAL_ALLOCATED,first);
   auto pointer=[&](unsigned object){
    if(mode=="qualified_pointer" || (target&&mode=="changed_qualifier"))object=btf__add_const(types,object);
    if(mode=="typedef_pointer")object=btf__add_typedef(types,"object_t",object);
    return unsigned(btf__add_ptr(types,object));
   };
   unsigned result=pointer(chosen);
   if(target){pointer(first);if(mode=="duplicate_pointer")pointer(chosen);}
   if(target&&mode=="changed_pointer_contract")btf__add_decl_tag(types,"pointer-contract",result,-1);
   __u32 size;auto *data=btf__raw_data(types,&size);std::ofstream out(path,std::ios::binary);out.write((const char*)data,size);out.close();btf__free(types);return result;
  };
  unsigned before=make(a,false),after=make(b,true);ebpfos::BTF old(a.c_str()),next(b.c_str());
  unsigned shift=btf__add_btf(old.data,next.data)-1;
  for(auto &[id,tags]:next.storageDeclTags)old.storageDeclTags[id+shift]=tags;
  Relocations types(old,next,shift);unsigned result=types.type(before);
  bool expected=mode=="allocated_pointer"||mode=="qualified_pointer"||mode=="typedef_pointer";
  bool success=result==after,pass=expected?success:result==0;failures+=!pass;
  csv<<"allocated_pointer_"<<mode<<','<<expected<<','<<success<<",1,"<<pass<<'\n';
 }
 // A refused suffix must not leave a newly created IR or authority prefix.
 {
  auto f=fixture(a,{});fixture(b,{32,80,3});LLVMContext context;auto m=source(context,f,"escape");
  std::string input=std::string(directory)+"/source.bc",output=std::string(directory)+"/linked.bc";
  std::error_code ec;{raw_fd_ostream stream(input,ec);WriteBitcodeToFile(*m,stream);}
  std::vector<std::string> args{"image-link",input,a,b,output};std::vector<char*> argv;
  for(auto &arg:args)argv.push_back(arg.data());
  bool pass=image_link_main(argv.size(),argv.data())==7 && !std::filesystem::exists(output);
  failures+=!pass;csv<<"refused_ir_has_no_output,0,0,0,"<<pass<<'\n';
  std::string fields=std::string(directory)+"/fields.tsv",table=std::string(directory)+"/relocated.tsv",mapping=std::string(directory)+"/types.csv";
  {std::ofstream stream(fields);stream<<"function\tbtf_id\toffset\tsize\nbody\t"<<f.root<<"\t16\t8\nbody\t"<<f.root<<"\t20\t8\n";}
  args={"field-relocate",a,b,fields,table,mapping,"--percpu-symbols"};argv.clear();for(auto &arg:args)argv.push_back(arg.data());
  pass=field_relocate_main(argv.size(),argv.data())==6 && !std::filesystem::exists(table) && !std::filesystem::exists(mapping);
  failures+=!pass;csv<<"refused_table_suffix_has_no_outputs,0,0,0,"<<pass<<'\n';
 }
 // An ordinary BPF asm statement has no native ID. A marked malformed
 // descriptor must still fail the same native binding audit.
 for(unsigned mode:{1u,2u,3u}){
  fixture(a,{});LLVMContext context;SMDiagnostic error;
  auto module=parseAssemblyString("define void @candidate() { entry: br label %latch\n latch: br label %done\n done: ret void }",error,context);
  auto *fn=module->getFunction("candidate");auto *entry=&fn->getEntryBlock(),*latch=entry->getSingleSuccessor();
  auto *done=latch->getSingleSuccessor();entry->getTerminator()->eraseFromParent();IRBuilder<> builder(entry);
  CallBase *call;
  if(mode==3){
   auto *missing=Function::Create(FunctionType::get(builder.getVoidTy(),false),GlobalValue::ExternalLinkage,"missing",*module);
   call=builder.CreateCall(missing);
  }
  else if(mode==2)call=builder.CreateCall(InlineAsm::get(FunctionType::get(builder.getVoidTy(),false),"r0 = r0","~{memory}",true));
  else call=builder.CreateCall(InlineAsm::get(FunctionType::get(builder.getVoidTy(),false),"r0 = r0","~{memory}",true));
  builder.CreateBr(latch);
  if(mode==1)call->setMetadata("ebpfos.koperation.func",MDNode::get(context,constant(context,32,0)));
  std::string input=std::string(directory)+"/audit.bc";std::error_code ec;
  {raw_fd_ostream stream(input,ec);WriteBitcodeToFile(*module,stream);}
  std::vector<std::string> args{"library-audit",input,a};std::vector<char*> argv;for(auto &arg:args)argv.push_back(arg.data());
  int rc=library_audit_main(argv.size(),argv.data());bool pass=rc==(mode?5:0);failures+=!pass;
  csv<<(mode==3?"missing_compiled_body_refuses":mode==2?"unknown_assembly_refuses":mode==1?"marked_invalid_descriptor_refuses":"stock_loop_branch_has_no_native_binding")<<','<<(mode==0)<<','<<(rc==0)<<",1,"<<pass<<'\n';
 }
 csv.close();std::filesystem::remove_all(directory);return failures?1:0;
}
