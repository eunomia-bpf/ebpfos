// SPDX-License-Identifier: GPL-2.0-only
// The selector supplies checked interfaces, never a pointer read or cast.
#include "cpu_storage_calls.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
  assert(argc==2 || (argc==3 && StringRef(argv[2])=="--before"));
  bool previous=argc==3;std::string directory=argv[1];
  std::ofstream(directory+"/native.def")<<"NATIVE_FUNCTION(native_probe, native_probe, 0)\n";
  setenv("EBPFOS_NATIVE_SET",(directory+"/native.def").c_str(),1);
  struct Case {const char *name;bool accepted;};
  Case cases[]={{"record",true},{"embedded",true},{"array-element",true},
      {"nested-array",true},{"typedef",true},{"loaded",false},{"map",false},
      {"initializer",false},{"constant",false},{"variable-offset",false},
      {"negative-offset",false},{"overflow-offset",false},{"interior",false},
      {"one-past",false},{"missing-var",false},{"ambiguous-var",false},
      {"extern-var",false},{"missing-allocation",false},{"init-section",false},
      {"exit-section",false},{"readonly-section",false},{"cpu-template",false},
      {"qualified-record",false},{"pointer-cell",false},{"union",false},
      {"null",false},{"scalar",false},{"collision",false},{"special-native",false},
      {"readonly-literal",true},{"same-literal",true},{"different-literals",true},
      {"odr-literal",true},{"interposable-literal",false},{"external-literal",false},
      {"literal-first",true},{"memory-effects-literal",true},{"different-attributes-literal",true},
      {"duplicate-record",true},{"different-record-name",false},{"different-record-size",false},
      {"different-record-field",false},{"different-record-tag",false},
      {"missing-source",false},{"wrong-extent",false},{"source-expression",false},
      {"external-initialization",false},
      {"writable-literal",false},{"qualified-literal",false},{"literal-only",false},
      {"checked-formal",true},{"nullable-formal",true},{"unmarked-formal",false},
      {"untrusted-formal",false},{"readonly-formal",false},{"offset-formal",false},
      {"wrong-type-formal",false},{"missing-source-formal",false},{"local-formal",false},
      {"loaded-formal",false},{"interior-formal",false},{"null-formal",true},
      {"inconsistent-formal",false},{"signature-formal",false},{"only-formal",false},
      {"selected-array",true},{"selected-array-gep",true},{"selected-array-phi",true},
      {"selected-array-nested",true},{"selected-array-null",false},
      {"selected-array-loaded",false},{"selected-array-integer",false},
      {"selected-array-one-past",false},{"selected-array-unaligned",false},
      {"selected-array-cycle",false}};
  std::puts("case,expected,outlined");
  for(auto test:cases) {
    StringRef mode=test.name;if(previous && (mode.starts_with("selected-array") || mode=="null-formal"))test.accepted=false;
    bool literal=mode.contains("literal"),formal=mode.contains("formal");
    bool firstLiteral=mode=="literal-first";
    bool paired=mode=="same-literal" || mode=="different-literals" || mode=="different-attributes-literal";
    btf *image=btf__new_empty();assert(image);
    unsigned i32=btf__add_int(image,"int",4,BTF_INT_SIGNED);
    unsigned i64=btf__add_int(image,"long",8,BTF_INT_SIGNED);
    unsigned record=btf__add_struct(image,"record",8);assert(!btf__add_field(image,"value",i64,0,0));
    unsigned pointer=btf__add_ptr(image,record),object=record,offset=0;
    if(mode=="embedded") {object=btf__add_struct(image,"outer",16);assert(!btf__add_field(image,"prefix",i64,0,0));assert(!btf__add_field(image,"record",record,64,0));offset=8;}
    if(mode=="array-element" || mode=="nested-array" || mode.starts_with("selected-array")) {object=btf__add_array(image,i32,record,3);offset=8;}
    if(mode=="nested-array") {unsigned array=object;object=btf__add_struct(image,"outer",32);assert(!btf__add_field(image,"prefix",i64,0,0));assert(!btf__add_field(image,"records",array,64,0));offset=16;}
    if(mode=="typedef")object=btf__add_typedef(image,"record_alias",record);
    if(mode=="qualified-record")object=btf__add_const(image,record);
    if(mode=="pointer-cell")object=pointer;
    if(mode=="union") {object=btf__add_union(image,"overlay",8);assert(!btf__add_field(image,"record",record,0,0));}
    if(mode=="array-element" || mode=="nested-array" || mode.starts_with("selected-array")) {
      unsigned array=object;auto bytes=btf__resolve_size(image,array);
      object=btf__add_struct(image,"__btf_global_storage_fixture",bytes);
      assert(!btf__add_field(image,"__value",array,0,0));
    }
    unsigned var=btf__add_var(image,"kernel_storage",mode=="extern-var" ? BTF_VAR_GLOBAL_EXTERN:BTF_VAR_GLOBAL_ALLOCATED,object);
    if(mode=="ambiguous-var")assert(btf__add_var(image,"kernel_storage",BTF_VAR_STATIC,object)>0);
    if(mode!="missing-allocation") {
      const char *section=mode=="init-section" ? ".init.data":mode=="exit-section" ? ".exit.data":
          mode=="readonly-section" ? ".rodata":mode=="cpu-template" ? ".data..percpu":".bss";
      auto bytes=btf__resolve_size(image,object);assert(bytes>0);
      assert(btf__add_datasec(image,section,bytes)>0);assert(!btf__add_datasec_var_info(image,var,0,bytes));
    }
    unsigned byte=btf__add_int(image,"char",1,BTF_INT_CHAR),constant=btf__add_const(image,byte);
    unsigned literalPointer=btf__add_ptr(image,mode=="qualified-literal" ? byte:constant);
    if(mode.contains("record") && mode!="record" && mode!="qualified-record") {
      unsigned duplicate=btf__add_struct(image,mode=="different-record-name" ? "other":"record",
          mode=="different-record-size" ? 16:8);
      assert(!btf__add_field(image,"value",mode=="different-record-field" ? i32:i64,0,0));
      if(mode=="different-record-tag")assert(btf__add_decl_tag(image,"other_contract",duplicate,-1)>0);
      pointer=btf__add_ptr(image,duplicate);
    }
    unsigned proto=btf__add_func_proto(image,i32);
    if(firstLiteral)assert(!btf__add_func_param(image,"text",literalPointer));
    assert(!btf__add_func_param(image,"input",pointer));
    if(literal && !firstLiteral)assert(!btf__add_func_param(image,"text",literalPointer));
    if(formal)assert(!btf__add_func_param(image,"companion",pointer));
    unsigned native=btf__add_func(image,"native_probe",BTF_FUNC_EXTERN,proto);
    unsigned cpuNative=btf__add_func(image,"mlock_folio_batch",BTF_FUNC_EXTERN,proto);
    if(mode=="special-native")assert(btf__add_decl_tag(image,"arg:nullable",native,0)>0);
    unsigned size=0;auto *data=btf__raw_data(image,&size);assert(data);
    {std::ofstream out(directory+"/types.btf",std::ios::binary);out.write(static_cast<const char *>(data),size);}
    if(mode=="record") {
      {std::ofstream out(directory+"/cpu.btf",std::ios::binary);out.write(static_cast<const char *>(data),size);}
      std::ofstream(directory+"/cpu.def")<<"NATIVE_FUNCTION(mlock_folio_batch, mlock_folio_batch, 0)\n";
      std::ofstream(directory+"/cpu.ll")<<"target datalayout=\"e-p:64:64-i64:64-n8:16:32:64\"\n"
          "@__percpu_area=external global [64 x i8],section \".ksyms\",!ebpfos.percpu.area.root !0\n"
          "declare !ebpfos.native.entry !1 i32 @mlock_folio_batch(ptr) section \".ksyms\"\n"
          "define i32 @root(){\n%cpu=call ptr inttoptr(i64 154 to ptr)(ptr @__percpu_area)\n"
          "%v=call i32 @mlock_folio_batch(ptr %cpu),!ebpfos.native.entry !1\nret i32 %v\n}\n"
          "!0=!{}\n!1=!{!\"mlock_folio_batch\",!\"mlock_folio_batch\",i32 "<<cpuNative<<",i32 "<<proto<<"}\n";
    }
    setenv("EBPFOS_TYPE_BTF",(directory+"/types.btf").c_str(),1);
    LLVMContext context;SMDiagnostic error;
    auto bytes=btf__resolve_size(image,object);assert(bytes>0);
    std::string shape="["+std::to_string(bytes+(mode=="wrong-extent" ? 8:0))+" x i8]";
    std::string storage="@kernel_storage=external global "+shape+",section \".ksyms\"\n";
    if(mode=="initializer")storage="@kernel_storage=global "+shape+" zeroinitializer,section \".ksyms\"\n";
    if(mode=="constant")storage="@kernel_storage=external constant "+shape+",section \".ksyms\"\n";
    if(mode=="map")storage="@kernel_storage=external global "+shape+"\n";
    if(literal)storage+="@literal=private "+std::string(mode=="writable-literal" ? "global":"constant")+
        " [4 x i8] c\"abc\\00\"\n@second=private constant [4 x i8] c\"def\\00\"\n";
    std::string address="%address=getelementptr i8,ptr @kernel_storage,i64 "+std::to_string(offset)+"\n";
    if(mode=="negative-offset")address="%address=getelementptr i8,ptr @kernel_storage,i64 -1\n";
    if(mode=="overflow-offset")address="%base=getelementptr i8,ptr @kernel_storage,i64 9223372036854775807\n%address=getelementptr i8,ptr %base,i64 1\n";
    if(mode=="interior")address="%address=getelementptr i8,ptr @kernel_storage,i64 1\n";
    if(mode=="one-past")address="%address=getelementptr i8,ptr @kernel_storage,i64 8\n";
    if(mode=="variable-offset")address="%address=getelementptr i8,ptr @kernel_storage,i64 %n\n";
    if(mode=="loaded")address="%address=load ptr,ptr @kernel_storage\n";
    if(mode.starts_with("selected-array")) {
      std::string first="getelementptr (i8,ptr @kernel_storage,i64 0)";
      std::string second="getelementptr (i8,ptr @kernel_storage,i64 8)";
      std::string prefix="%condition=icmp ne i64 %n,0\n";
      if(mode=="selected-array-null")second="null";
      if(mode=="selected-array-integer")second="inttoptr (i64 7 to ptr)";
      if(mode=="selected-array-one-past")second="getelementptr (i8,ptr @kernel_storage,i64 24)";
      if(mode=="selected-array-unaligned")second="getelementptr (i8,ptr @kernel_storage,i64 1)";
      if(mode=="selected-array-loaded") {prefix+="%loaded=load ptr,ptr @kernel_storage\n";second="%loaded";}
      address=prefix+"%address=select i1 %condition,ptr "+first+",ptr "+second+"\n";
      if(mode=="selected-array-gep")address=prefix+
          "%base=select i1 %condition,ptr "+first+",ptr "+second+"\n%address=getelementptr i8,ptr %base,i64 8\n";
      if(mode=="selected-array-nested")address=prefix+
          "%more=icmp ult i64 %n,3\n%base=select i1 %more,ptr "+first+",ptr "+second+
          "\n%address=select i1 %condition,ptr %base,ptr "+second+"\n";
      if(mode=="selected-array-phi")address=prefix+
          "br i1 %condition,label %first,label %second\nfirst: br label %join\nsecond: br label %join\njoin:\n"
          "%address=phi ptr ["+first+",%first],["+second+",%second]\n";
      if(mode=="selected-array-cycle")address="entry:\n"+prefix+
          "br label %loop\nloop:\n%address=phi ptr [@kernel_storage,%entry],[%address,%loop]\n"
          "br i1 %condition,label %loop,label %use\nuse:\n";
    }

    if(mode=="null")address="%address=inttoptr i64 0 to ptr\n";
    if(mode=="scalar")address="%address=inttoptr i64 17 to ptr\n";
    std::string companion="%companion";
    if(mode=="loaded-formal") {address+="%loaded=load ptr,ptr %companion\n";companion="%loaded";}
    if(mode=="interior-formal") {address+="%interior=getelementptr i8,ptr %companion,i64 1\n";companion="%interior";}
    if(mode=="null-formal")companion="null";
    auto module=parseAssemblyString("target datalayout=\"e-p:64:64-i64:64-n8:16:32:64\"\n"+storage+
        "declare i32 @native_probe(ptr"+std::string(literal || formal ? ",ptr":"")+
        ") section \".ksyms\"\ndefine i32 @root(i64 %n"+std::string(formal ? ",ptr %companion":"")+"){\n"+address+
        "%v=call i32 @native_probe(ptr "+(firstLiteral ? std::string("@literal,ptr %address"):
        std::string(mode=="literal-only" ? "@literal":mode=="only-formal" ? "%companion":"%address")+(literal ? ",ptr @literal":formal ? ",ptr "+companion:""))+
        ")\nret i32 %v\n}\n",error,context);assert(module);
    module->addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    if(mode!="missing-source") {
      DIBuilder debug(*module,true);auto *file=debug.createFile("storage-controls.c","/");
      auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"storage controls",true,"",0);
      ebpfos::ImageTypes types((directory+"/types.btf").c_str(),module->getDataLayout());
      ebpfos::DebugTypes descriptions(types,debug,file,true);
      auto *expression=mode=="source-expression" ? debug.createExpression({dwarf::DW_OP_plus_uconst,1}):debug.createExpression();
      module->getNamedGlobal("kernel_storage")->addDebugInfo(debug.createGlobalVariableExpression(
          unit,"kernel_storage","kernel_storage",file,1,descriptions.get(object),false,false,expression));
      if(formal && mode!="missing-source-formal") {
        auto *root=module->getFunction("root");
        auto *source=descriptions.get(pointer);
        auto *declared=mode=="wrong-type-formal" ? descriptions.get(literalPointer):source;
        auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({
            descriptions.get(i32),descriptions.get(i64),mode=="signature-formal" ? descriptions.get(literalPointer):declared}));
        auto *scope=debug.createFunction(file,"root","root",file,1,signature,1,
            DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
        scope->replaceUnit(unit);root->setSubprogram(scope);
        for(auto &instruction:instructions(root))instruction.setDebugLoc(DILocation::get(context,1,1,scope));
        if(mode=="local-formal")root->setLinkage(GlobalValue::InternalLinkage);
        SmallVector<Metadata *,3> tags;
        auto tag=[&](StringRef name){return MDTuple::get(context,{
            MDString::get(context,"btf_decl_tag"),MDString::get(context,name)});};
        if(mode!="unmarked-formal")tags.push_back(tag(mode=="untrusted-formal" ? "arg:untrusted":"arg:trusted"));
        if(mode=="nullable-formal")tags.push_back(tag("arg:nullable"));
        if(mode=="readonly-formal")tags.push_back(tag("arg:read-only"));
        if(mode=="offset-formal")tags.push_back(tag("arg:offset:8"));
        debug.createParameterVariable(scope,"companion",2,file,1,declared,true,
            DINode::FlagZero,debug.getOrCreateArray(tags));
        if(mode=="inconsistent-formal")debug.createParameterVariable(scope,"conflict",2,file,1,
            declared,true,DINode::FlagZero,debug.getOrCreateArray({tag("arg:untrusted")}));
      }
      debug.finalize();
    }
    if(mode=="external-initialization")module->getNamedGlobal("kernel_storage")->setExternallyInitialized(true);
    if(mode=="missing-var")module->getGlobalVariable("kernel_storage")->setName("absent");
    if(mode=="collision")Function::Create(module->getFunction("native_probe")->getFunctionType(),GlobalValue::ExternalLinkage,"__ebpfos_storage_native_native_probe",*module);
    auto *declaration=module->getFunction("native_probe");
    if(mode=="odr-literal")module->getNamedGlobal("literal")->setLinkage(GlobalValue::LinkOnceODRLinkage);
    if(mode=="interposable-literal")module->getNamedGlobal("literal")->setLinkage(GlobalValue::WeakAnyLinkage);
    if(mode=="external-literal")module->getNamedGlobal("literal")->setExternallyInitialized(true);
    auto *tag=MDNode::get(context,{MDString::get(context,"native_probe"),MDString::get(context,"native_probe"),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),native)),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),proto))});
    declaration->setMetadata("ebpfos.native.entry",tag);CallInst *site=nullptr;
    for(auto &instruction:instructions(module->getFunction("root")))if(auto *call=dyn_cast<CallInst>(&instruction))site=call;
    assert(site);ebpfos::native_set::markNativeCall(*site,tag);
    if(mode=="memory-effects-literal") {
      site->setMemoryEffects(MemoryEffects::argMemOnly());
      site->addParamAttr(0,Attribute::getWithAlignment(context,Align(8)));
      site->addParamAttr(1,Attribute::getWithAlignment(context,Align(1)));
    }
    if(paired) {auto *other=cast<CallInst>(site->clone());other->insertBefore(site);
      if(mode=="different-literals")other->setArgOperand(1,module->getNamedGlobal("second"));
      if(mode=="different-attributes-literal")other->addParamAttr(0,Attribute::getWithAlignment(context,Align(16)));}
    std::string before;raw_string_ostream beforeStream(before);module->print(beforeStream,nullptr);
    unsigned outlined=ebpfos::native_set::outlineStorageCalls(*module);assert(outlined==(paired ? 2u:unsigned(test.accepted)));
    assert(!verifyModule(*module,&errs()));
    if(test.accepted) {
      site=nullptr;
      for(auto &instruction:instructions(module->getFunction("root")))if(auto *call=dyn_cast<CallInst>(&instruction))site=call;
      assert(site);
      auto *forward=site->getCalledFunction();assert(forward->hasFnAttribute(Attribute::NoInline));
      auto &inner=cast<CallInst>(forward->getEntryBlock().front());
      assert(inner.getCalledFunction()==declaration && inner.getArgOperand(firstLiteral ? 1:0)==forward->getArg(0));
      assert(!site->getMetadata("ebpfos.native.entry") && inner.getMetadata("ebpfos.native.entry")==tag);
      assert(forward->getSubprogram()->getRetainedNodes().size()==(formal && mode!="null-formal" ? 2u:1u));
      if(formal && mode!="null-formal")assert(inner.getArgOperand(1)==forward->getArg(1) && site->getArgOperand(1)==module->getFunction("root")->getArg(1));
      if(mode=="null-formal")assert(isa<ConstantPointerNull>(inner.getArgOperand(1)) &&
          inner.arg_size()==2 && forward->arg_size()==1 && site->arg_size()==1);
      if(literal)assert(inner.getArgOperand(firstLiteral ? 0:1)==module->getNamedGlobal("literal") && forward->arg_size()==1);
      if(mode=="memory-effects-literal") {
        assert(!site->getFnAttr(Attribute::Memory).isValid());
        assert(site->getParamAlign(0)==Align(8) && inner.getParamAlign(0)==Align(8));
        assert(inner.getParamAlign(1)==Align(1) && inner.getFnAttr(Attribute::Memory).isValid());
      }
      if(paired) {
        CallInst *first=nullptr;
        for(auto &instruction:instructions(module->getFunction("root")))
          if(auto *call=dyn_cast<CallInst>(&instruction)){first=call;break;}
        assert(first);
        assert((first->getCalledFunction()==forward)==(mode=="same-literal"));
      }
      assert(ebpfos::native_set::outlineStorageCalls(*module)==0);
    } else {std::string after;raw_string_ostream stream(after);module->print(stream,nullptr);assert(before==after);}
    std::printf("%s,%d,%u\n",test.name,test.accepted,outlined);std::fflush(stdout);btf__free(image);
  }
}
