// SPDX-License-Identifier: GPL-2.0-only
#include "finite_symbol_results.h"
#include "../component_link/import_abi.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
static std::string text(Module &m){std::string s;raw_string_ostream out(s);m.print(out,nullptr);return s;}
int main(){outs()<<"case,lowered,unchanged_on_refusal,source_abi,effects\n";
 for(unsigned mode=0;mode<36;++mode){LLVMContext c;SMDiagnostic error;
  std::string data="@data = global [32 x i8] zeroinitializer\n",table="",head="%index = and i64 %input, 3\n",body="%result = getelementptr [32 x i8], ptr @data, i64 0, i64 %index\n",end="ret ptr %result\n";
  bool expected=true;
  if(mode==1||mode==2||mode==3||mode==4||mode==13||mode==19||mode==20||mode==21||mode==22){
   table="@table = "+std::string(mode==2?"global":"constant")+" [4 x ptr] [ptr @data, ptr null, ptr getelementptr ([32 x i8], ptr @data, i64 0, i64 7), ptr getelementptr ([32 x i8], ptr @data, i64 0, i64 32)]\n";
   body="%slot = getelementptr [4 x ptr], ptr @table, i64 0, i64 %index\n%result = load "+std::string(mode==3?"volatile ":mode==4?"atomic ":"")+"ptr, ptr %slot"+(mode==4?" monotonic":"")+", align 8\n";
   expected=mode==1;
  }
  if(mode==5){head="%index = and i64 %input, 63\n";expected=false;}
  if(mode==6){head="%index = add i64 %input, 0\n";expected=false;}
  if(mode==7){head="%ok = icmp ult i64 %input, 4\nbr i1 %ok, label %yes, label %no\nno:\nret ptr null\nyes:\n%index = add i64 %input, 0\n";}
  if(mode==8||mode==9){head="%low = and i64 %input, 3\n%index = add i64 %low, -2\n";body="%base = getelementptr [32 x i8], ptr @data, i64 0, i64 "+std::string(mode==8?"16":"0")+"\n%result = getelementptr i8, ptr %base, i64 %index\n";expected=mode==8;}
  if(mode==10){head+="%other = and i64 %second, 3\n";body="%base = getelementptr [32 x i8], ptr @data, i64 0, i64 %other\n%result = getelementptr i8, ptr %base, i64 %index\n";expected=false;}
  if(mode==11){body="%result = getelementptr [2305843009213693951 x i8], ptr @data, i64 %index\n";expected=false;}
  if(mode==12){data="@data = global [3 x i8] zeroinitializer\n";body="%result = getelementptr [3 x i8], ptr @data, i64 0, i64 %index\n";}
  if(mode==13){head="%index = and i64 %input, 7\n";expected=false;}
  if(mode==14){data="@data = weak global [32 x i8] zeroinitializer\n";expected=false;}
  if(mode==15){data="@data = externally_initialized global [32 x i8] zeroinitializer\n";expected=false;}
  if(mode==16){data="@data = thread_local global [32 x i8] zeroinitializer\n";expected=false;}
  if(mode==17){data="@data = global [32 x i8] zeroinitializer, section \".data..percpu\"\n";expected=false;}
  if(mode==18){data="@data = addrspace(1) global [32 x i8] zeroinitializer\n";body="%p = getelementptr [32 x i8], ptr addrspace(1) @data, i64 0, i64 %index\n%result = addrspacecast ptr addrspace(1) %p to ptr\n";expected=false;}
  if(mode==19){table="@table = constant [4 x ptr] [ptr inttoptr (i64 5 to ptr), ptr null, ptr null, ptr null]\n";}
  if(mode==20){table="declare void @callback()\n@table = constant [4 x ptr] [ptr @callback, ptr null, ptr null, ptr null]\n";}
  if(mode==21)table="@table = constant [4 x ptr] poison\n";
  if(mode==22)table="@table = constant [4 x ptr] undef\n";
  if(mode==23){table="@table = constant [4 x {ptr,i64}] [{ptr,i64} {ptr @data,i64 1},{ptr,i64} {ptr null,i64 2},{ptr,i64} {ptr @data,i64 3},{ptr,i64} {ptr @data,i64 4}]\n";body="%slot = getelementptr [4 x {ptr,i64}], ptr @table, i64 0, i64 %index, i32 0\n%result = load ptr, ptr %slot, align 8\n";}
  if(mode==24){head="%n = load volatile i64, ptr @effects\n%index = and i64 %n, 3\n";}
  if(mode==25){head="%yes = icmp eq i64 %input, 0\n";body="%result = select i1 %yes, ptr getelementptr inbounds ([32 x i8], ptr @data, i64 0, i64 4), ptr getelementptr inbounds (i8, ptr @data, i64 4)\n";}
  if(mode==26||mode==27){unsigned count=mode==26?257:256;data="@data = global ["+std::to_string(count)+" x i8] zeroinitializer\n";head="%index = urem i64 %input, "+std::to_string(count)+"\n";body="%result = getelementptr ["+std::to_string(count)+" x i8], ptr @data, i64 0, i64 %index\n";expected=mode==27;}
  if(mode==28)expected=false;
  if(mode==29){table="@callbacks = global ptr @selected\n";expected=false;}
  if(mode==30){data="@data = external global [32 x i8]\n";expected=false;}
  if(mode==31){table="@table = constant [4 x ptr] [ptr @data, ptr null, ptr @data, ptr @data]\n";body="%slot = getelementptr [4 x ptr], ptr @table, i64 0, i64 %index\n%result = load ptr, ptr %slot, align 1\n";}
  if(mode>=32){table="@table = constant [4 x ptr] [ptr @data, ptr null, ptr @data, ptr null]\n";head+="%choose = icmp eq i64 %second, 0\nbr i1 %choose, label %left, label %right\nleft:\n%a = getelementptr [4 x ptr], ptr @table, i64 0, i64 %index\nbr label %join\nright:\n%b = getelementptr [4 x ptr], ptr @table, i64 0, i64 %index\nbr label %join\njoin:\n%cell = phi ptr [%a,%left], [%b,%right]\n%item = load ptr, ptr %cell, align 8\n%exists = icmp ne ptr %item, null\n";body="%result = select i1 %exists, ptr %cell, ptr null\n";}
  if(mode==33)table.replace(table.find("constant"),8,"global");
  if(mode==34)head.replace(head.find("load ptr"),8,"load volatile ptr");
  if(mode==35)head.replace(head.find("load ptr, ptr %cell, align 8"),std::string("load ptr, ptr %cell, align 8").size(),"load atomic ptr, ptr %cell monotonic, align 8");
  std::string ir="target triple = \""+std::string(mode==28?"x86_64":"bpf")+"\"\ntarget datalayout = \"e-m:e-p:64:64-i64:64-i128:128-n32:64-S128\"\n"+data+table+"@effects = global i64 0\ndefine ptr @selected(i64 %input,i64 %second) {\nstore volatile i64 %second, ptr @effects\n"+head+body+end+"}\n";
  auto m=parseAssemblyString(ir,error,c);if(!m){error.print("finite-data-controls",errs());return 1;}DIBuilder debug(*m);auto *file=debug.createFile("control.c",".");debug.createCompileUnit(dwarf::DW_LANG_C11,file,"test",false,"",0);m->addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  auto *byte=debug.createBasicType("char",8,dwarf::DW_ATE_unsigned_char),*word=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);auto *pointer=debug.createPointerType(byte,64);auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({pointer,word,word}));auto *fn=m->getFunction("selected");fn->setSubprogram(debug.createFunction(file,"selected","selected",file,1,signature,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition));debug.finalize();assert(!verifyModule(*m,&errs()));auto before=text(*m);
  unsigned changed=ebpfos::lowerFiniteSymbolResults(*m,true);errs()<<"case "<<mode<<" changed="<<changed<<" expected="<<expected<<'\n';assert(changed==unsigned(expected));assert(!verifyModule(*m,&errs()));auto *after=m->getFunction("selected");unsigned stores=0;for(Instruction&i:instructions(after))stores+=isa<StoreInst>(i);assert(stores==1);if(!expected)assert(before==text(*m));else {assert(after->getReturnType()->isIntegerTy(32));assert(after->getMetadata("ebpfos.source.value-abi"));assert(!ebpfos::lowerFiniteSymbolResults(*m,true));if(mode==25)assert(after->getFnAttribute("ebpfos.symbol.results").getValueAsString()=="4:data:4;");}
  if(mode>=32) {unsigned pointerLoads=0;for(Instruction&i:instructions(after))if(auto *read=dyn_cast<LoadInst>(&i))pointerLoads+=read->getType()->isPointerTy();assert(pointerLoads==unsigned(mode!=32));}
  if(mode==27) {
   auto consumer=parseAssemblyString(before,error,c);assert(consumer);
   auto *declaration=consumer->getFunction("selected");auto *scope=declaration->getSubprogram();declaration->deleteBody();declaration->setSubprogram(scope);
   auto *wrapper=Function::Create(declaration->getFunctionType(),GlobalValue::ExternalLinkage,"caller",consumer.get());
   IRBuilder<> b(BasicBlock::Create(c,"entry",wrapper));b.CreateRet(b.CreateCall(declaration,{wrapper->getArg(0),wrapper->getArg(1)}));
   auto *bound=component_link::compiled_import::bindArgumentResult(*declaration,*after);assert(bound);assert(bound->getReturnType()->isIntegerTy(32));assert(bound->getFnAttribute("ebpfos.symbol.results")==after->getFnAttribute("ebpfos.symbol.results"));assert(!verifyModule(*consumer,&errs()));
  }
  outs()<<mode<<','<<changed<<",1,1,1\n";
 }
}
