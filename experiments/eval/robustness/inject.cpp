// SPDX-License-Identifier: GPL-2.0-only
// Evaluation-only mutations of an actual prepared replacement, after lowering.
#include <llvm/Bitcode/BitcodeWriter.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/raw_ostream.h>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=6){errs()<<"input function fault image-btf output\n";return 2;}
 LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);
 if(!m){error.print(argv[0],errs());return 2;}
 auto *f=m->getFunction(argv[2]);StringRef fault=argv[3];
 if(!f||f->isDeclaration()||f->arg_size()!=2||!f->getReturnType()->isIntegerTy(1))return 3;
 // Removing optimization promises makes the deliberately faulty effects explicit.
 for(auto kind:{Attribute::WillReturn,Attribute::MustProgress,Attribute::NoFree,
                Attribute::NoSync,Attribute::NoRecurse,Attribute::Memory})f->removeFnAttr(kind);
 f->setMemoryEffects(MemoryEffects::unknown());
 auto *originalEntry=&f->getEntryBlock();
 auto *entry=BasicBlock::Create(c,"rq4.injected",f,originalEntry);IRBuilder<> b(entry);
 auto currentTask=[&]() {
  auto *type=FunctionType::get(b.getPtrTy(),false);
  return b.CreateCall(type,ConstantExpr::getIntToPtr(b.getInt64(BPF_FUNC_get_current_task_btf),PointerType::getUnqual(c)),{},"rq4.task");
 };
 if(fault=="out-of-bounds" || fault=="array-control") {
  // Preserve an actual four-element local array through instruction selection.
  auto *array=ArrayType::get(b.getInt64Ty(),4);
  auto *local=b.CreateAlloca(array,nullptr,"rq4.array");
  auto *last=b.CreateGEP(array,local,{b.getInt32(0),b.getInt32(3)});
  b.CreateStore(b.getInt64(7),last,true);
  auto *element=b.CreateGEP(array,local,{b.getInt32(0),b.getInt32(fault=="out-of-bounds"?4:3)});
  b.CreateLoad(b.getInt64Ty(),element,"rq4.array.read")->setVolatile(true);
 } else if(fault=="null" || fault=="null-control") {
  auto *pointer=b.CreateSelect(f->getArg(1),currentTask(),ConstantPointerNull::get(b.getPtrTy()),"rq4.possibly.null");
  if(fault=="null-control") {
   auto *read=BasicBlock::Create(c,"rq4.nonnull",f,originalEntry);
   b.CreateCondBr(b.CreateIsNull(pointer),originalEntry,read);b.SetInsertPoint(read);
  }
  b.CreateLoad(b.getInt64Ty(),pointer,"rq4.nullable.read")->setVolatile(true);
 } else if(fault=="endless-loop") {
  auto *loop=BasicBlock::Create(c,"rq4.loop",f,originalEntry);b.CreateBr(loop);IRBuilder<>(loop).CreateBr(loop);
 } else if(fault=="unowned-field") {
  // Use a genuine typed task pointer so the refusal tests write authority,
  // rather than failing earlier on an untyped destination address.
  auto *image=btf__parse(argv[4],nullptr);if(libbpf_get_error(image))return 7;
  int id=btf__find_by_name_kind(image,"task_struct",BTF_KIND_STRUCT);if(id<=0)return 7;
  auto *type=btf__type_by_id(image,id);unsigned offset=0;bool found=false;
  for(unsigned i=0;i<btf_vlen(type);++i) {
   auto *member=btf_members(type)+i;
   if(StringRef(btf__name_by_offset(image,member->name_off))=="prio") {
    if(btf_member_bitfield_size(type,i) || btf_member_bit_offset(type,i)%8 || btf__resolve_size(image,member->type)!=4)return 7;
    offset=btf_member_bit_offset(type,i)/8;found=true;
   }
  }
  btf__free(image);if(!found)return 7;
  auto *p=b.CreateGEP(b.getInt8Ty(),currentTask(),b.getInt64(offset));
  b.CreateStore(b.getInt32(0x13579bdf),p,true);
  outs()<<"task_struct.prio offset="<<offset<<" bytes=4\n";
 } else if(fault=="wrong-return") {
  // Real pointer result and matching debug prototype; the native target is bool.
  auto *nf=Function::Create(FunctionType::get(b.getPtrTy(),f->getFunctionType()->params(),false),
                            f->getLinkage(),"rq4.new",m.get());
  nf->copyAttributesFrom(f);nf->removeRetAttr(Attribute::ZExt);nf->removeRetAttr(Attribute::SExt);nf->setSubprogram(f->getSubprogram());
  SmallVector<std::pair<unsigned,MDNode*>> metadata;f->getAllMetadata(metadata);
  for(auto &item:metadata)nf->setMetadata(item.first,item.second);
  auto a=nf->arg_begin();for(auto &old:f->args()){old.replaceAllUsesWith(&*a);a->setName(old.getName());++a;}
  nf->splice(nf->begin(),f);
  SmallVector<CallInst*> calls;for(auto *u:f->users())if(auto *call=dyn_cast<CallInst>(u))calls.push_back(call);else return 4;
  for(auto *call:calls){IRBuilder<> cb(call);SmallVector<Value*> args(call->args());auto *nc=cb.CreateCall(nf,args);nc->setCallingConv(call->getCallingConv());call->replaceAllUsesWith(cb.CreateIsNotNull(nc));call->eraseFromParent();}
  std::string name=f->getName().str();f->eraseFromParent();nf->setName(name);f=nf;
  for(auto &bb:*f)if(auto *ret=dyn_cast_or_null<ReturnInst>(bb.getTerminator())){IRBuilder<> rb(ret);rb.CreateRet(ConstantExpr::getIntToPtr(rb.getInt64(0x13579bdf),rb.getPtrTy()));ret->eraseFromParent();}
  auto *sp=f->getSubprogram();if(!sp||!sp->getType())return 5;
  DIBuilder db(*m);SmallVector<Metadata*> types;
  for(auto type:sp->getType()->getTypeArray())types.push_back(type);
  types[0]=db.createPointerType(db.createBasicType("rq4_wrong_u8",8,dwarf::DW_ATE_unsigned),64);
  sp->replaceType(db.createSubroutineType(db.getOrCreateTypeArray(types)));db.finalize();
 } else return 2;
 if(!b.GetInsertBlock()->getTerminator())b.CreateBr(originalEntry);
 if(verifyModule(*m,&errs()))return 6;
 std::error_code ec;raw_fd_ostream out(argv[5],ec,sys::fs::OF_None);if(ec)return 7;
 WriteBitcodeToFile(*m,out);outs()<<f->getName()<<" "<<fault<<"\n";
}
