// SPDX-License-Identifier: GPL-2.0-only
#define main image_link_main
#include "image_link.cpp"
#undef main
#include "../native_set/compiler_imports.h"
#include "../native_set/call_witness.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/Passes/PassBuilder.h"
#include <cassert>
#include <fstream>
using namespace ebpfos::native_set;
static void optimizeCalls(Module &module) {
 LoopAnalysisManager loops;FunctionAnalysisManager functions;CGSCCAnalysisManager graph;ModuleAnalysisManager modules;
 PassBuilder builder;builder.registerModuleAnalyses(modules);builder.registerCGSCCAnalyses(graph);
 builder.registerFunctionAnalyses(functions);builder.registerLoopAnalyses(loops);
 builder.crossRegisterProxies(loops,functions,graph,modules);
 auto pipeline=builder.buildPerModuleDefaultPipeline(OptimizationLevel::O2);pipeline.run(module,modules);
}
static void save(Module &module,const std::string &path) {
 assert(!verifyModule(module,&errs()));std::error_code error;raw_fd_ostream output(path,error);assert(!error);WriteBitcodeToFile(module,output);
}
static MDNode *record(LLVMContext &context,unsigned function,unsigned prototype) {
 return MDNode::get(context,{MDString::get(context,"native_tick"),MDString::get(context,"native_tick"),constant(context,32,function),constant(context,32,prototype)});
}
static std::pair<unsigned,unsigned> fixture(const std::string &path,unsigned padding,StringRef mode="same") {
 auto *btf=btf__new_empty();btf__set_pointer_size(btf,8);
 for(unsigned i=0;i<padding;++i)btf__add_int(btf,("padding"+std::to_string(i)).c_str(),1,0);
 unsigned word=btf__add_int(btf,"u64",8,0);
 unsigned result=mode=="changed"?btf__add_int(btf,"u8",1,0):word;
 unsigned prototype=btf__add_func_proto(btf,result);
 unsigned function=btf__add_func(btf,mode=="missing"?"other_tick":"native_tick",BTF_FUNC_GLOBAL,prototype),size=0;
 if(mode=="ambiguous")btf__add_func(btf,"native_tick",BTF_FUNC_GLOBAL,prototype);
 auto *data=btf__raw_data(btf,&size);std::ofstream(path,std::ios::binary).write(static_cast<const char *>(data),size);btf__free(btf);
 return {function,prototype};
}
static void remap(Module &module,const char *before,const char *after) {
 ebpfos::BTF old(before),next(after);assert(old.data && next.data);
 unsigned shift=btf__add_btf(old.data,next.data)-1;Relocations types(old,next,shift);
 Link link(module,old,next,types);link.nativeEntries();
}
int main(int argc,char **argv) {
 if(argc==6 && StringRef(argv[1])=="--actual") {
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);assert(module);
  setenv("EBPFOS_TYPE_BTF",argv[3],1);unsigned bound=bindCompilerImports(*module);
  save(*module,std::string(argv[5])+".bound.bc");remap(*module,argv[3],argv[4]);
  json::Array calls;unsigned moved=0;
  ebpfos::BTF old(argv[3]);
  for(Function &function:*module)for(Instruction &instruction:llvm::instructions(function))
   if(auto *call=dyn_cast<CallBase>(&instruction))if(auto *entry=checkedNativeCall(*call)) {
    auto *native=cast<MDString>(entry->getOperand(1));auto prior=old.find(BTF_KIND_FUNC,native->getString());assert(prior.size()==1);
    unsigned current=number(entry->getOperand(2)),previous=prior[0];moved+=current!=previous;
    calls.push_back(json::Object{{"caller",function.getName().str()},{"native",native->getString().str()},
       {"before_id",previous},{"after_id",current},{"witness",call->getFnAttr("ebpfos.native.call").getValueAsString().str()}});
   }
  save(*module,std::string(argv[5])+".remapped.bc");
  optimizeCalls(*module);unsigned checked=0;
  for(Function &function:*module)for(Instruction &instruction:llvm::instructions(function))
   if(auto *call=dyn_cast<CallBase>(&instruction);call && checkedNativeCall(*call))++checked;
  save(*module,std::string(argv[5])+".optimized.bc");
  outs()<<json::Value(json::Object{{"bound",bound},{"moved",moved},{"checked_after_O2",checked},{"calls",std::move(calls)}})<<'\n';return 0;
 }
 if(argc!=2)return 2;
 std::string directory=argv[1];auto before=fixture(directory+"/before.btf",0),after=fixture(directory+"/after.btf",10);
 unsigned failures=0;
 for(StringRef mode:{"metadata","witness","witness-only","ordinary","future-id","conflict"}) {
  LLVMContext context;SMDiagnostic error;auto module=parseAssemblyString(R"(
   declare i64 @native_tick() section ".ksyms"
   define i64 @root(i1 %condition) {
   entry: br i1 %condition,label %left,label %right
   left: %a=call i64 @native_tick()
     ret i64 %a
   right: %b=call i64 @native_tick()
     ret i64 %b
   }
  )",error,context);assert(module);auto *native=module->getFunction("native_tick");
  auto *source=record(context,before.first,before.second);native->setMetadata("ebpfos.native.entry",source);
  for(Instruction &instruction:llvm::instructions(module->getFunction("root")))if(auto *call=dyn_cast<CallBase>(&instruction)) {
   if(mode=="metadata")call->setMetadata("ebpfos.native.entry",source);
   if(mode=="witness" || mode=="witness-only")markNativeCall(*call,source);
   if(mode=="future-id")call->addFnAttr(Attribute::get(context,"ebpfos.native.call",*nativeCallKey(record(context,after.first,after.second))));
   if(mode=="conflict")call->setMetadata("ebpfos.native.entry",record(context,before.first,before.first));
  }
  if(mode=="witness-only")optimizeCalls(*module);
  std::vector<unsigned> opcodes;for(Function &function:*module)for(Instruction &instruction:llvm::instructions(function))opcodes.push_back(instruction.getOpcode());
  bool refused=false;try {remap(*module,(directory+"/before.btf").c_str(),(directory+"/after.btf").c_str());}
  catch(const std::exception &) {refused=true;}
  bool pass=mode=="conflict" ? refused:!refused;
  if(!refused) {
   std::vector<unsigned> remapped;for(Function &function:*module)for(Instruction &instruction:llvm::instructions(function))remapped.push_back(instruction.getOpcode());
   pass &= opcodes==remapped;optimizeCalls(*module);unsigned calls=0,checked=0;
   for(Instruction &instruction:llvm::instructions(module->getFunction("root")))if(auto *call=dyn_cast<CallBase>(&instruction)) {++calls;checked+=bool(checkedNativeCall(*call));}
   bool expected=mode=="metadata" || mode=="witness" || mode=="witness-only";
   pass &= calls==1 && checked==unsigned(expected) && !verifyModule(*module,&errs());
  }
  failures+=!pass;outs()<<mode<<","<<pass<<'\n';
 }
 // Binding existence, uniqueness and prototype drift are distinct refusals.
 // Their diagnostics must identify the actual missing provider, not call it
 // a changed prototype and send the repair to a type-lowering lane.
 for(StringRef mode:{"missing","ambiguous","changed"}) {
  fixture(directory+"/refused.btf",10,mode);
  LLVMContext context;SMDiagnostic error;
  auto module=parseAssemblyString("declare i64 @native_tick()\ndefine i64 @root(){ %value=call i64 @native_tick()\nret i64 %value }",error,context);
  assert(module);module->getFunction("native_tick")->setMetadata("ebpfos.native.entry",record(context,before.first,before.second));
  std::string observed;
  try {remap(*module,(directory+"/before.btf").c_str(),(directory+"/refused.btf").c_str());}
  catch(const std::exception &error){observed=error.what();}
  std::string expected=mode=="changed"?"native entry prototype changed: native_tick":mode.str()+" native entry: native_tick";
  bool pass=observed==expected;failures+=!pass;outs()<<"native_binding_"<<mode<<","<<pass<<'\n';
 }
 outs()<<"TRANSPORT controls=9 failures="<<failures<<'\n';return failures ? 1:0;
}
