// SPDX-License-Identifier: GPL-2.0-only
// Relinking controls: preserve source guards and bind only named storage.
#define main image_link_main
#include "image_link.cpp"
#undef main
#define main field_relocate_main
#include "field_relocate.cpp"
#undef main
#include <llvm/AsmParser/Parser.h>
#include <filesystem>
#include <fstream>
#include <unistd.h>
namespace {
struct Shape { unsigned displacement=16, size=64, padding=0; bool renamed=false, narrow=false, tagged=false; };
struct Fixture { unsigned root, variable, operation, prototype, native, nativePrototype, word; };
Fixture fixture(const std::string &path, Shape shape) {
 btf *b=btf__new_empty();
 for(unsigned i=0;i<shape.padding;++i)btf__add_int(b,("padding"+std::to_string(i)).c_str(),1,0);
 unsigned word=btf__add_int(b,"u64",8,0), byte=btf__add_int(b,"u8",1,0);
 unsigned member=shape.narrow ? byte : word;
 unsigned root=btf__add_struct(b,"__percpu_layout",shape.size);
 btf__add_field(b,shape.renamed?"other":"allocation",member,shape.displacement*8,0);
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
 " %field = getelementptr i8, ptr %base, i64 "+std::string(mode=="dynamic"?"%dynamic":"16")+
 (mode=="no_coordinate"?"\n":", !ebpfos.btf.pointee !3\n")+
 " %value = load i64, ptr %field, !ebpfos.btf.access !5\n"
 " %tick = call i64 @native_tick(), !ebpfos.native.entry !4\n";
 if(mode=="escape")text+=" %integer = ptrtoint ptr %base to i64\n";
 text+=" ret i64 %value\n}\n!0 = !{i32 "+std::to_string(f.variable)+", i32 "+std::to_string(f.root)+"}\n!1 = !{i32 64}\n!2 = !{i64 "+std::to_string(f.root)+", i64 0}\n!3 = !{i64 "+std::to_string(f.root)+", i64 "+(mode=="wrong_gep"?"24":"16")+"}\n!4 = !{!\"native_tick\", !\"native_tick\", i32 "+std::to_string(f.native)+", i32 "+std::to_string(f.nativePrototype)+"}\n!5 = !{i64 "+std::to_string(f.root)+", i64 16, i64 "+std::to_string(f.word)+"}\n";
 SMDiagnostic error;auto m=parseAssemblyString(text,error,context);
 if(!m){error.print("control",errs());throw std::runtime_error("invalid fixture");}
 auto *body=m->getFunction("body");Instruction *where=body->getEntryBlock().getTerminator();
 auto payload=(uint64_t(f.operation)<<24)|16;
 auto *assembly=InlineAsm::get(FunctionType::get(Type::getInt64Ty(context),{PointerType::get(context,0)},false),
      prefix(f.operation,payload),"={r0},{r1},~{memory}",true);
 auto *site=CallInst::Create(assembly->getFunctionType(),assembly,{m->getGlobalVariable("__percpu_area")},"instruction",where);
 site->addFnAttr(Attribute::get(context,"ebpfos.koperation.func",std::to_string(f.operation)));
 site->addFnAttr(Attribute::get(context,"ebpfos.koperation.payload",std::to_string(payload)));
 site->setMetadata("ebpfos.koperation.func",MDNode::get(context,constant(context,32,f.operation)));
 auto *table=m->getOrInsertNamedMetadata("ebpfos.koperation.bindings");
 table->addOperand(MDNode::get(context,{MDString::get(context,"percpu_area_read64"),constant(context,32,f.operation)}));
 if(mode=="wrong_descriptor")site->setCalledOperand(InlineAsm::get(assembly->getFunctionType(),prefix(f.operation,payload+1),assembly->getConstraintString(),true));
 if(mode=="wrong_root")m->getGlobalVariable("__percpu_area")->setMetadata("ebpfos.percpu.area.root",MDNode::get(context,constant(context,32,63)));
 DIBuilder debug(*m);auto *file=debug.createFile("fixture.c",".");debug.createCompileUnit(dwarf::DW_LANG_C11,file,"control",false,"",0);
 auto *type=debug.createStructType(file,"__percpu_layout",file,1,64*8,64,DINode::FlagZero,nullptr,debug.getOrCreateArray({}));
 m->getGlobalVariable("__percpu_area")->addDebugInfo(debug.createGlobalVariableExpression(file,"__percpu_area","__percpu_area",file,1,type,false,false));
 debug.finalize();return m;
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
   for(auto &i:instructions(*m->getFunction("body"))) {
    if(auto *gep=dyn_cast<GetElementPtrInst>(&i))success &= cast<ConstantInt>(gep->getOperand(1))->equalsInt(shape.displacement);
    if(auto *call=dyn_cast<CallInst>(&i);call && call->isInlineAsm()) {
     success &= call->getFnAttr("ebpfos.koperation.func").getValueAsString()==std::to_string(target.operation);
     success &= call->getFnAttr("ebpfos.koperation.payload").getValueAsString()==std::to_string((uint64_t(target.operation)<<24)|shape.displacement);
    }
   }
  } catch(const std::exception &error) { errs()<<label<<": "<<error.what()<<'\n'; }
  bool pass=success==expected;failures+=!pass;csv<<label<<','<<expected<<','<<success<<','<<structure<<','<<pass<<'\n';
 };
 check("same_image",{},"",true);
 check("moved_allocation_and_ids",{32,80,3},"",true);
 check("missing_gep_coordinate",{32,80,3},"no_coordinate",true);
 check("different_allocation",{32,80,3,true},"",false);
 check("changed_member_layout",{32,80,3,false,true},"",false);
 check("changed_member_contract",{32,80,3,false,false,true},"",false);
 check("cross_allocation_read",{60,64,3},"",false);
 check("dynamic_root_coordinate",{32,80,3},"dynamic",false);
 check("escaped_root",{32,80,3},"escape",false);
 check("inexact_source_gep",{32,80,3},"wrong_gep",false);
 check("descriptor_bytes_disagree",{32,80,3},"wrong_descriptor",false);
 check("root_extent_disagrees",{32,80,3},"wrong_root",false);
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
 csv.close();std::filesystem::remove_all(directory);return failures?1:0;
}
