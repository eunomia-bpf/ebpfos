// SPDX-License-Identifier: GPL-2.0-only
// Replace only the diagnostic entry/storage; retain admitted loop-step bodies.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include <vector>
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic d;auto m=parseIRFile(argv[1],d,c);if(!m){d.print(argv[0],errs());return 3;}
 bool zone=StringRef(argv[2])=="zone";unsigned q=0;if(StringRef(argv[3]).getAsInteger(10,q))return 4;
 unsigned slots=zone?34:56,fixtureBytes=zone?1920:2376,fixtureWords=fixtureBytes/8,total=2*slots+fixtureWords+2;
 auto *step=m->getFunction(zone?(q==1?"zone_step":("zone_group_"+Twine(q)).str()):(q==1?"xarray_step":("xarray_group_"+Twine(q)).str()));
 if(!step)return 5;
 auto *old=m->getFunction("__wk_load_test");if(!old||!old->use_empty())return 6;old->eraseFromParent();
 std::vector<GlobalVariable*> obsolete;for(auto &g:m->globals()){g.removeDeadConstantUsers();if(g.use_empty())obsolete.push_back(&g);}
 for(auto *g:obsolete)g->eraseFromParent();
 auto *array=ArrayType::get(Type::getInt64Ty(c),total);auto *memory=new GlobalVariable(*m,array,false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(array),"proto_memory");memory->setAlignment(Align(8));
 auto *entry=Function::Create(FunctionType::get(Type::getInt32Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"proto_entry",*m);entry->setSection("syscall");
 auto *start=BasicBlock::Create(c,"entry",entry);IRBuilder<> b(start);
 auto cell=[&](unsigned i){return b.CreateConstGEP1_64(b.getInt64Ty(),memory,i);};
 Value *selector=b.CreateLoad(b.getInt64Ty(),cell(total-2));auto *bad=BasicBlock::Create(c,"invalid.selector",entry),*run=BasicBlock::Create(c,"select.record",entry);
 b.CreateCondBr(b.CreateICmpUGT(selector,b.getInt64(1)),bad,run);b.SetInsertPoint(bad);b.CreateRet(b.getInt32(2));b.SetInsertPoint(run);
 Value *record=b.CreateSelect(b.CreateICmpEQ(selector,b.getInt64(0)),cell(0),cell(slots));auto *fixture=cell(2*slots);
 auto *init=BasicBlock::Create(c,"initialize",entry),*call=BasicBlock::Create(c,"call.step",entry);
 b.CreateCondBr(b.CreateICmpEQ(b.CreateLoad(b.getInt64Ty(),cell(total-1)),b.getInt64(0)),call,init);b.SetInsertPoint(init);
 std::vector<unsigned> fields;
 if(zone){for(unsigned order=0;order<11;order++)for(unsigned mt=0;mt<4;mt++){unsigned head=192+order*72+mt*16;fields.push_back(head);fields.push_back(head+8);}for(unsigned n=0;n<44;n++){fields.push_back(1216+n*16);fields.push_back(1224+n*16);}}
 else{
  fields={0,24,32,40,48,64}; // cursor pointer fields and array head
  for(unsigned n=0;n<4;n++){unsigned base=72+n*576;fields.push_back(base+8);fields.push_back(base+16);for(unsigned s=0;s<64;s++)fields.push_back(base+40+s*8);}
 }
 for(unsigned offset:fields){
  Value *address=b.CreateConstGEP1_64(b.getInt8Ty(),fixture,offset),*encoded=b.CreateLoad(b.getInt64Ty(),address);
  auto *fix=BasicBlock::Create(c,"relocate.field",entry),*next=BasicBlock::Create(c,"next.field",entry);
  // Only encoded fixture-relative addresses are relocated. Tags/NULL stay scalar.
  b.CreateCondBr(b.CreateICmpUGE(encoded,b.getInt64(1ULL<<63)),fix,next);b.SetInsertPoint(fix);
  Value *relative=b.CreateSub(encoded,b.getInt64(1ULL<<63));auto *valid=BasicBlock::Create(c,"bounded.field",entry);
  b.CreateCondBr(b.CreateICmpULT(relative,b.getInt64(fixtureBytes)),valid,bad);b.SetInsertPoint(valid);
  Value *pointer=b.CreateGEP(b.getInt8Ty(),fixture,relative);b.CreateStore(b.CreatePtrToInt(pointer,b.getInt64Ty()),address);b.CreateBr(next);b.SetInsertPoint(next);
 }
 if(zone)b.CreateStore(b.CreatePtrToInt(fixture,b.getInt64Ty()),b.CreateConstGEP1_64(b.getInt64Ty(),record,4));
 b.CreateStore(b.getInt64(0),cell(total-1));b.CreateBr(call);b.SetInsertPoint(call);
 Value *status=zone?b.CreateCall(step,{record}):b.CreateCall(step,{fixture,record});b.CreateRet(b.CreateTrunc(status,b.getInt32Ty()));
 DIBuilder di(*m);auto *file=di.createFile("pointer-loop-jit", ".");di.createCompileUnit(dwarf::DW_LANG_C,file,"private fixture entry",false,"",0);
 auto *u32=di.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);auto *ptr=di.createPointerType(nullptr,64);
 auto *sp=di.createFunction(file,"proto_entry","proto_entry",file,1,di.createSubroutineType(di.getOrCreateTypeArray({u32,ptr})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);entry->setSubprogram(sp);di.createParameterVariable(sp,"ctx",1,file,1,ptr,true);di.finalize();
 for(auto &bb:*entry)for(auto &i:bb)i.setDebugLoc(DILocation::get(c,1,1,sp));
 auto *license=ConstantDataArray::getString(c,"GPL",true);auto *lic=new GlobalVariable(*m,license->getType(),true,GlobalValue::ExternalLinkage,license,"proto_license");lic->setSection("license");
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);
 outs()<<"kind,quantum,record_bytes,fixture_bytes,map_bytes,relocated_fields\n"<<(zone?"zone":"xarray")<<","<<q<<","<<slots*8<<","<<fixtureBytes<<","<<total*8<<","<<fields.size()<<"\n";
}
