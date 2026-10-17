// SPDX-License-Identifier: GPL-2.0-only
// Isolate the CPU-offset address recipe on the real per-CPU cpu_number field.
#include "tools/componentizer/idioms/percpu_area_types.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Transforms/Utils/Local.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=6)return 2;LLVMContext c;SMDiagnostic error;
 auto m=parseIRFile(argv[2],error,c);if(!m)return 3;
 if(StringRef(argv[1])=="--recipe") {
  auto source=parseIRFile(argv[3],error,c);if(!source)return 4;
  ebpfos::BTF image(argv[4]);auto area=ebpfos::cpuAreaView(image);if(!area)return 5;
  auto *record=image.type(area->type);unsigned offset=0,found=0;
  for(unsigned n=0;n<btf_vlen(record);++n)if(StringRef(btf__name_by_offset(image.data,btf_members(record)[n].name_off))=="cpu_number"){
   if(btf_member_bitfield_size(record,n)||btf_member_bit_offset(record,n)%8||btf__resolve_size(image.data,btf_members(record)[n].type)!=4)return 6;
   offset=btf_member_bit_offset(record,n)/8;++found;
  }
  if(found!=1)return 7;
  GlobalVariable *root=nullptr,*table=nullptr;
  for(auto name:{"__percpu_area","__per_cpu_offset"}) {
   auto *old=source->getGlobalVariable(name);if(!old)return 8;
   auto *copy=new GlobalVariable(*m,old->getValueType(),false,GlobalValue::ExternalLinkage,nullptr,name);
   copy->copyAttributesFrom(old);copy->copyMetadata(old,0);
   if(StringRef(name)=="__percpu_area")root=copy;else table=copy;
  }
  auto *units=m->getOrInsertNamedMetadata("llvm.dbg.cu");for(auto *u:source->getNamedMetadata("llvm.dbg.cu")->operands())units->addOperand(u);
  for(StringRef name:{"cpu_before","cpu_after","cpu_before_twin"}) {
   auto *f=m->getFunction(name);if(!f)return 9;auto *scope=f->getSubprogram();f->deleteBody();f->setSubprogram(scope);f->setMemoryEffects(MemoryEffects::unknown());
   IRBuilder<> b(BasicBlock::Create(c,"entry",f));b.SetCurrentDebugLocation(DILocation::get(c,1,0,scope));
   auto *index=b.CreateSExt(f->getArg(0),b.getInt64Ty());
   auto *slot=b.CreateGEP(ArrayType::get(b.getInt64Ty(),8),table,{b.getInt64(0),index});
   auto *nativeOffset=b.CreateLoad(b.getInt64Ty(),slot);nativeOffset->setAlignment(Align(8));
   auto *field=ConstantExpr::getGetElementPtr(b.getInt8Ty(),root,b.getInt64(offset));
   auto *sum=b.CreateAdd(nativeOffset,ConstantExpr::getPtrToInt(field,b.getInt64Ty()));
   auto *pointer=b.CreateIntToPtr(sum,b.getPtrTy());auto *value=b.CreateLoad(b.getInt32Ty(),pointer);value->setVolatile(true);value->setAlignment(Align(4));b.CreateRet(b.CreateZExt(value,b.getInt64Ty()));
  }
  outs()<<json::Value(json::Object{{"field","cpu_number"},{"offset",int64_t(offset)},{"bytes",4},{"volatile",true},{"source_recipe","CPU offset table plus real section template"}})<<'\n';
 }else if(StringRef(argv[1])=="--bound") {
  for(StringRef name:{"cpu_before","cpu_before_twin"}) {
   auto *f=m->getFunction(name);ICmpInst *check=nullptr;
   for(auto &i:instructions(f))if(auto *test=dyn_cast<ICmpInst>(&i);test&&test->getName()=="cpu.outside")check=test;
   if(!check||!check->hasOneUse())return 10;auto *branch=dyn_cast<BranchInst>(*check->user_begin());if(!branch||!branch->isConditional())return 11;
   BranchInst::Create(branch->getSuccessor(1),branch);branch->eraseFromParent();check->eraseFromParent();removeUnreachableBlocks(*f);
  }
  auto roots=parseIRFile(argv[3],error,c);if(!roots||Linker::linkModules(*m,std::move(roots)))return 12;
 }else return 13;
 if(verifyModule(*m,&errs()))return 14;
 std::error_code ec;raw_fd_ostream file(argv[5],ec);if(ec)return 15;WriteBitcodeToFile(*m,file);return 0;
}
