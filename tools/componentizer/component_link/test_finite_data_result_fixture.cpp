// SPDX-License-Identifier: GPL-2.0-only
// Build a source-IR fixture, then observe returned bytes/nullness without
// exporting address bits. Kernel function instructions remain unchanged.
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
#include <fstream>
#include <string>
using namespace llvm;
int graphFixtureMain(int,char **);
static bool write(Module &module,StringRef path) {
 std::error_code ec;raw_fd_ostream out(path,ec);if(ec || verifyModule(module,&errs()))return false;
 WriteBitcodeToFile(module,out);return true;
}
int main(int argc,char **argv) {
 if(argc!=7)return 1;
 LLVMContext context;SMDiagnostic error;auto source=parseIRFile(argv[1],error,context);if(!source)return 2;
 // Extracted, unused initializer links may name the rest of native Linux.
 // They are environment addresses only, never substitutes for executable code.
 for(Function &fn:*source)if(fn.isDeclaration() && !fn.isIntrinsic()) {
  for(User *user:fn.users())if(isa<Instruction>(user))return 3;
  fn.setLinkage(GlobalValue::ExternalWeakLinkage);
 }
 for(GlobalVariable &global:source->globals())if(global.isDeclaration()) {
  for(Instruction &i:instructions(source->getFunction(argv[2])))for(Value *operand:i.operands())
   if(operand->getType()->isPointerTy() && getUnderlyingObject(operand)==&global)return 4;
  global.setLinkage(GlobalValue::ExternalWeakLinkage);
 }
 std::string input=std::string(argv[4])+".source.bc";if(!write(*source,input))return 5;
 char *original=argv[1];argv[1]=input.data();errs()<<"before_graph\n";int rc=graphFixtureMain(argc,argv);errs()<<"after_graph "<<rc<<"\n";argv[1]=original;if(rc)return rc;
 auto schemaBuffer=MemoryBuffer::getFile(argv[3]);if(!schemaBuffer)return 6;
 auto parsed=json::parse((*schemaBuffer)->getBuffer());if(!parsed)return 7;
 auto *schema=parsed->getAsObject();if(!schema)return 8;
 unsigned bytes=schema->getInteger("result_bytes").value_or(0);if(bytes>64)return 9;
 for(unsigned output:{4u,5u}) {
  errs()<<"output "<<output<<"\n";
  LLVMContext c;auto module=parseIRFile(argv[output],error,c);if(!module)return 10;
  module->getNamedGlobal("io")->setAlignment(Align(64));
  auto *packet=module->getFunction("packet");CallInst *call=nullptr;PtrToIntInst *projection=nullptr;
  for(Instruction &i:instructions(packet)) {
   if(auto *site=dyn_cast<CallInst>(&i);site && site->getCalledFunction() && site->getCalledFunction()->getName()==argv[2])call=site;
   if(auto *p=dyn_cast<PtrToIntInst>(&i);p && call && p->getPointerOperand()==call)projection=p;
  }
  if(!call)return 11;errs()<<"found_call\n";
  // Controlled scalar state is initialized and observed in both guests.
  if(auto *globals=schema->getArray("global_inputs"))for(auto &item:*globals) {
   auto *spec=item.getAsObject();if(!spec)return 16;
   auto name=spec->getString("name");auto word=spec->getInteger("word"),offset=spec->getInteger("observe_offset");
   auto *global=name?module->getNamedGlobal(*name):nullptr;
   if(!global || !word || *word<0 || *word>=5 || !offset || *offset<0 || !global->getValueType()->isIntegerTy(32))return 16;
   auto *io=module->getNamedGlobal("io");IRBuilder<> before(call);
   before.CreateStore(before.CreateTrunc(before.CreateLoad(before.getInt64Ty(),before.CreateInBoundsGEP(before.getInt64Ty(),io,before.getInt64(*word))),before.getInt32Ty()),global);
   IRBuilder<> after(call->getNextNode());auto *bytes=after.CreateStructGEP(io->getValueType(),io,3);
   after.CreateAlignedStore(after.CreateLoad(after.getInt32Ty(),global),after.CreateInBoundsGEP(after.getInt8Ty(),bytes,after.getInt64(*offset)),Align(1));
   if(output==5){global->setInitializer(nullptr);global->setLinkage(GlobalValue::ExternalLinkage);}
  }
  // Test the exported scalar result ABI directly. Native projection below
  // identifies its original data address; BPF consumes the corresponding
  // provider selector. The normal linker still packs source arguments.
  if(output==5 && schema->getBoolean("result_selector").value_or(false)) {
   if(!projection)return 17;auto *old=call->getCalledFunction();auto *scope=old->getSubprogram();
   auto descriptor=schema->getString("result_descriptor");if(!scope || !scope->getType() || !descriptor)return 17;
   auto *type=FunctionType::get(Type::getInt32Ty(c),old->getFunctionType()->params(),false);
   auto *next=Function::Create(type,old->getLinkage(),"",module.get());next->copyAttributesFrom(old);
   for(auto kind:{Attribute::NonNull,Attribute::NoAlias,Attribute::Alignment,Attribute::Dereferenceable,Attribute::DereferenceableOrNull})next->removeRetAttr(kind);
   next->setMetadata("ebpfos.source.value-abi",MDNode::get(c,{scope->getType()}));next->addFnAttr("ebpfos.symbol.results",*descriptor);
   DIBuilder debug(*module,true);auto types=scope->getType()->getTypeArray();SmallVector<Metadata *,8> physical(types.begin(),types.end());physical[0]=debug.createBasicType("__ebpfos_symbol_result",32,dwarf::DW_ATE_unsigned);
   auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray(physical));
   next->setSubprogram(DISubprogram::get(c,scope->getScope(),old->getName(),old->getName(),scope->getFile(),scope->getLine(),signature,scope->getScopeLine(),scope->getContainingType(),scope->getVirtualIndex(),scope->getThisAdjustment(),scope->getFlags()&~DINode::FlagAllCallsDescribed,scope->getSPFlags()&~DISubprogram::SPFlagDefinition,nullptr,scope->getTemplateParams(),scope->getDeclaration()));
   next->takeName(old);IRBuilder<> b(call);SmallVector<Value *,8> args(call->args());auto *code=b.CreateCall(next,args);code->setCallingConv(call->getCallingConv());
   projection->replaceAllUsesWith(b.CreateZExt(code,b.getInt64Ty()));projection->eraseFromParent();assert(call->use_empty());call->eraseFromParent();assert(old->use_empty());old->eraseFromParent();debug.finalize();
   if(!write(*module,argv[output]))return 18;continue;
  }
  // Explicit scalar global state is a fixture input in both independent runs.
  if(auto *fields=schema->getArray("global_fields"))for(auto &value:*fields) {
   auto *description=value.getAsObject();if(!description)return 14;
   auto name=description->getString("name"),field=description->getString("field");
   auto input=description->getInteger("word");
   auto *global=name?module->getNamedGlobal(*name):nullptr;
   if(!global || !field || !input || *input<0 || *input>=5)return 14;
   SmallVector<DIGlobalVariableExpression *,2> debug;global->getDebugInfo(debug);
   if(debug.empty())return 14;DIType *type=debug[0]->getVariable()->getType();
   while(auto *derived=dyn_cast_or_null<DIDerivedType>(type))type=derived->getBaseType();
   auto *record=dyn_cast_or_null<DICompositeType>(type);if(!record)return 14;
   DIDerivedType *member=nullptr;
   for(DINode *node:record->getElements())if(auto *candidate=dyn_cast<DIDerivedType>(node))
    if(candidate->getTag()==dwarf::DW_TAG_member && candidate->getName()==*field)member=candidate;
   if(!member || member->getOffsetInBits()%8 || member->getSizeInBits()!=32)return 14;
   auto *io=module->getNamedGlobal("io");IRBuilder<> setup(call);
   auto *word=setup.getInt64Ty();auto *slot=setup.CreateInBoundsGEP(word,io,setup.getInt64(*input));
   auto *address=setup.CreateInBoundsGEP(setup.getInt8Ty(),global,setup.getInt64(member->getOffsetInBits()/8));
   setup.CreateAlignedStore(setup.CreateTrunc(setup.CreateLoad(word,slot),setup.getInt32Ty()),address,Align(1));
   if(output==5){global->setInitializer(nullptr);global->setLinkage(GlobalValue::ExternalLinkage);}
  }
  errs()<<"global_fields_done\n";if(call->getType()->isPointerTy()) {
   if(!projection)return 12;
   IRBuilder<> entry(&*packet->getEntryBlock().getFirstInsertionPt());auto *slot=entry.CreateAlloca(call->getType());
   IRBuilder<> builder(projection);auto *store=builder.CreateStore(call,slot);store->setVolatile(true);
   Value *result=builder.CreateZExt(builder.CreateICmpNE(call,ConstantPointerNull::get(cast<PointerType>(call->getType()))),builder.getInt64Ty());
   if(bytes) {
    auto *block=projection->getParent();auto *done=block->splitBasicBlock(projection,"observe.done");block->getTerminator()->eraseFromParent();
    auto *read=BasicBlock::Create(c,"observe.bytes",packet,done);IRBuilder<> branch(block);
    branch.CreateCondBr(branch.CreateICmpNE(call,ConstantPointerNull::get(cast<PointerType>(call->getType()))),read,done);
    IRBuilder<> observe(read);Value *hash=observe.getInt64(1469598103934665603ULL);
    for(unsigned n=0;n<bytes;++n) {
     auto *address=observe.CreateInBoundsGEP(observe.getInt8Ty(),call,observe.getInt64(n));
     hash=observe.CreateMul(observe.CreateXor(hash,observe.CreateZExt(observe.CreateLoad(observe.getInt8Ty(),address),observe.getInt64Ty())),observe.getInt64(1099511628211ULL));
    }
    observe.CreateBr(done);auto *phi=PHINode::Create(builder.getInt64Ty(),2,"observed.bytes",&*done->begin());
    phi->addIncoming(builder.getInt64(0),block);phi->addIncoming(hash,read);result=phi;
   }
   if(auto *choices=schema->getArray("result_symbols")) {
    IRBuilder<> identify(projection);result=identify.CreateSelect(identify.CreateICmpEQ(call,
        ConstantPointerNull::get(cast<PointerType>(call->getType()))),identify.getInt64(schema->getInteger("null_result_code").value_or(0)),identify.getInt64(~uint64_t(0)));
    unsigned index=0;
    for(auto &choice:*choices) {
     auto *description=choice.getAsObject();if(!description)return 15;
     auto name=description->getString("name");auto offset=description->getInteger("offset");
     auto *global=name?module->getNamedGlobal(*name):nullptr;
     if(!global || !offset || *offset<0 || !global->getValueType()->isSized() ||
        uint64_t(*offset)>module->getDataLayout().getTypeAllocSize(global->getValueType()).getFixedValue())return 15;
     auto *address=identify.CreateInBoundsGEP(identify.getInt8Ty(),global,identify.getInt64(*offset));
     result=identify.CreateSelect(identify.CreateICmpEQ(call,address),identify.getInt64(description->getInteger("code").value_or(++index)),result);
     if(output==5){global->setInitializer(nullptr);global->setLinkage(GlobalValue::ExternalLinkage);}
    }
   }
   projection->replaceAllUsesWith(result);projection->eraseFromParent();
  }
  if(!write(*module,argv[output]))return 13;
 }
 std::ifstream layoutInput(argv[6]);std::string line,layout;
 while(std::getline(layoutInput,line))layout+=(line=="result_pointer 1"?"result_pointer 0":line)+"\n";
 layoutInput.close();std::ofstream layoutOutput(argv[6]);layoutOutput<<layout;
 return 0;
}
