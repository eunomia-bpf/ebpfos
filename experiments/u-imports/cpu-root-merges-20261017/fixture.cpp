// SPDX-License-Identifier: GPL-2.0-only
// Emit one shared pointer-selection body for separate native/BPF KVM controls.
#include "../../../tools/ownership/btf_model.h"
#include "../../../tools/componentizer/idioms/percpu_area_types.h"
#include <llvm/AsmParser/Parser.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=5)return 2;
 ebpfos::BTF image(argv[1]);auto area=ebpfos::cpuAreaView(image);if(!area)return 3;
 unsigned offset=0;bool found=false;auto *root=image.type(area->type);
 for(unsigned i=0;i<btf_vlen(root);++i)
  if(StringRef(btf__name_by_offset(image.data,btf_members(root)[i].name_off))=="cpu_number") {
   if(found || btf_member_bitfield_size(root,i) || btf_member_bit_offset(root,i)%8 ||
      btf__resolve_size(image.data,btf_members(root)[i].type)!=4)return 4;
   offset=btf_member_bit_offset(root,i)/8;found=true;
  }
 if(!found)return 5;
 LLVMContext context;SMDiagnostic error;
 std::string shared="define i64 @merge_read(ptr %a,ptr %b,i64 %choice) {\n"
  "entry:\n %low = and i64 %choice,1\n %choose = icmp ne i64 %low,0\n"
  " br i1 %choose,label %left,label %right\nleft:\n br label %join\nright:\n br label %join\njoin:\n"
  " %selected = phi ptr [ %a,%left ],[ %b,%right ]\n"
  " %high = and i64 %choice,2\n %flip = icmp ne i64 %high,0\n"
  " %merged = select i1 %flip,ptr %b,ptr %selected\n"
  " %null = icmp eq ptr %merged,null\n br i1 %null,label %bad,label %live\nbad:\n ret i64 4294967295\nlive:\n"
  " %field = getelementptr i8,ptr %merged,i64 "+std::to_string(offset)+"\n"
  " %word = load volatile i32,ptr %field,align 4\n %result = zext i32 %word to i64\n ret i64 %result\n}\n";
 auto make=[&](StringRef text){auto m=parseAssemblyString(text,error,context);if(!m)error.print("fixture",errs());return m;};
 auto native=make("target triple = \"x86_64-unknown-linux-gnu\"\n"+shared);if(!native)return 6;
 auto save=[](Module &m,const char *path){std::error_code ec;raw_fd_ostream out(path,ec);if(ec)return false;WriteBitcodeToFile(m,out);return true;};
 if(verifyModule(*native,&errs()) || !save(*native,argv[2]))return 7;
 std::string text="target triple = \"bpf\"\ntarget datalayout = \"e-m:e-p:64:64-i64:64-i128:128-n32:64-S128\"\n"
  "@__percpu_area = external global ["+std::to_string(area->size)+" x i8], section \".ksyms\"\n"
  "@fixture_license = global [4 x i8] c\"GPL\\00\",section \"license\"\n"+shared+
  "define i32 @cpu_entry(ptr %frame) section \"syscall\" {\n"
  " %first64 = load i64,ptr %frame\n %p1 = getelementptr i64,ptr %frame,i64 1\n %second64 = load i64,ptr %p1\n"
  " %p2 = getelementptr i64,ptr %frame,i64 2\n %choice = load i64,ptr %p2\n"
  " %first = trunc i64 %first64 to i32\n %second = trunc i64 %second64 to i32\n"
  " %a = call ptr inttoptr(i64 153 to ptr)(ptr @__percpu_area,i32 %first)\n"
  " %b = call ptr inttoptr(i64 153 to ptr)(ptr @__percpu_area,i32 %second)\n"
  " %value = call i64 @merge_read(ptr %a,ptr %b,i64 %choice)\n"
  " %output = getelementptr i64,ptr %frame,i64 22\n store i64 %value,ptr %output\n"
  " %result = trunc i64 %value to i32\n ret i32 %result\n}\n";
 auto m=make(text);if(!m)return 8;
 DIBuilder debug(*m);auto *file=debug.createFile("cpu_merge.c",".");debug.createCompileUnit(dwarf::DW_LANG_C11,file,"CPU merge control",false,"",0);
 auto *type=debug.createStructType(file,"__percpu_layout",file,1,uint64_t(area->size)*8,64,DINode::FlagZero,nullptr,debug.getOrCreateArray({}));
 auto *global=m->getGlobalVariable("__percpu_area");global->addDebugInfo(debug.createGlobalVariableExpression(file,"__percpu_area","__percpu_area",file,1,type,false,false));
 auto *word=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
 auto *resultType=debug.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);
 auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({resultType,debug.createPointerType(word,64)}));
 auto *scope=debug.createFunction(file,"cpu_entry","cpu_entry",file,1,signature,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
 m->getFunction("cpu_entry")->setSubprogram(scope);
 auto *parameter=debug.createParameterVariable(scope,"frame",1,file,1,debug.createPointerType(word,64),true);
 debug.insertDbgValueIntrinsic(m->getFunction("cpu_entry")->getArg(0),parameter,debug.createExpression(),DILocation::get(context,1,1,scope),&*m->getFunction("cpu_entry")->getEntryBlock().begin());
 auto number=[&](uint64_t n){return ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),n));};
 global->setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{number(area->variable),number(area->type)}));
 global->setMetadata("ebpfos.percpu.area.root",MDNode::get(context,number(area->size)));
 m->addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
 debug.finalize();
 CallInst *site=nullptr;for(auto &block:*m->getFunction("cpu_entry"))for(auto &i:block)
  if(auto *call=dyn_cast<CallInst>(&i);call && call->getCalledFunction()==m->getFunction("merge_read"))site=call;
 if(!site)return 9;InlineFunctionInfo info;if(!InlineFunction(*site,info).isSuccess())return 10;
 m->getFunction("merge_read")->eraseFromParent();
 for(auto &block:*m->getFunction("cpu_entry"))for(auto &i:block)i.setDebugLoc(DILocation::get(context,1,1,scope));
 if(verifyModule(*m,&errs()) || !save(*m,argv[3]))return 11;
 std::ofstream(argv[4])<<"{\"size\":"<<area->size<<",\"offset\":"<<offset<<",\"type\":"<<area->type<<"}\n";
 return 0;
}
