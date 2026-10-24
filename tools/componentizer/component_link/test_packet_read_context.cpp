// SPDX-License-Identifier: GPL-2.0-only
#include CONTEXT_HEADER
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/IR/Verifier.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=3 && argc!=4)return 2;
 StringRef name=argv[2];unsigned cases=0;
 for(StringRef mode:{"ordinary_packet","null_packet","no_marker","not_artificial","stronger_tag","packet_write","packet_atomic","packet_escape","packet_pointer","packet_unknown","nonnull","dereferenceable","typed_pointer","no_readonly","no_nocapture","explicit_object"}) {
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);if(!module)return 3;auto *target=module->getFunction(name);if(!target || target->arg_size()!=2)return 4;
  auto *tail=target->getArg(1);auto *scope=target->getSubprogram();auto *beforeType=target->getFunctionType();unsigned bodyCount=std::distance(inst_begin(*target),inst_end(*target));
  if(mode=="no_marker")target->removeFnAttr("ebpfos.scalar-tail");
  if(mode=="no_readonly")tail->removeAttr(Attribute::ReadOnly);
  if(mode=="no_nocapture")tail->removeAttr(Attribute::NoCapture);
  if(mode=="explicit_object")target->removeParamAttr(0,"ebpfos.typed.object");
  if(mode=="nonnull")tail->addAttr(Attribute::NonNull);
  if(mode=="dereferenceable")tail->addAttr(Attribute::getWithDereferenceableBytes(context,8));
  if(mode=="not_artificial" || mode=="stronger_tag" || mode=="typed_pointer") {
   DIType *type=nullptr;auto flags=DINode::FlagZero;DINodeArray annotations;
   for(DINode *node:scope->getRetainedNodes())if(auto *v=dyn_cast<DILocalVariable>(node);v && v->getScope()==scope && v->getArg()==2){type=v->getType();flags=v->getFlags();annotations=v->getAnnotations();}
   if(!type)return 5;
   if(mode=="not_artificial")flags=DINode::DIFlags(unsigned(flags)&~unsigned(DINode::FlagArtificial));
   if(mode=="stronger_tag")annotations=DINodeArray(MDTuple::get(context,{annotations.get()->getOperand(0).get(),MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:nonnull")})}));
   if(mode=="typed_pointer") {
    auto *old=cast<DIDerivedType>(type);type=DIDerivedType::get(context,old->getTag(),old->getName(),old->getFile(),old->getLine(),old->getScope(),old->getBaseType(),old->getSizeInBits(),old->getAlignInBits(),old->getOffsetInBits(),old->getDWARFAddressSpace(),old->getFlags(),old->getExtraData(),MDTuple::get(context,{MDTuple::get(context,{MDString::get(context,"btf_type_tag"),MDString::get(context,"rcu")})}));
    auto signature=scope->getType()->getTypeArray();SmallVector<Metadata *,4> types;for(unsigned i=0;i<signature.size();++i)types.push_back(i==2?type:signature[i]);scope->replaceType(DISubroutineType::get(context,scope->getType()->getFlags(),scope->getType()->getCC(),MDTuple::get(context,types)));
   }
   DenseMap<DILocalVariable *,DILocalVariable *> replacements;
   auto replace=[&](DILocalVariable *v){if(v->getScope()!=scope || v->getArg()!=2)return v;auto [at,inserted]=replacements.try_emplace(v,nullptr);if(inserted)at->second=DILocalVariable::get(context,scope,v->getName(),v->getFile(),v->getLine(),type,2,flags,v->getAlignInBits(),annotations);return at->second;};
   SmallVector<Metadata *,8> retained;for(DINode *node:scope->getRetainedNodes())retained.push_back(isa<DILocalVariable>(node)?replace(cast<DILocalVariable>(node)):node);scope->replaceRetainedNodes(MDTuple::get(context,retained));
   for(Instruction &i:instructions(target)){if(auto *d=dyn_cast<DbgVariableIntrinsic>(&i))d->setVariable(replace(d->getVariable()));for(DPValue &d:i.getDbgValueRange())d.setVariable(replace(d.getVariable()));}
  }
  if(mode.starts_with("packet_")) {
   IRBuilder<> change(&*target->getEntryBlock().getFirstInsertionPt());
   if(mode=="packet_write")change.CreateStore(change.getInt64(1),tail);
   if(mode=="packet_atomic")change.CreateAtomicRMW(AtomicRMWInst::Add,tail,change.getInt64(1),MaybeAlign(8),AtomicOrdering::Monotonic);
   if(mode=="packet_escape"){auto *slot=new GlobalVariable(*module,tail->getType(),false,GlobalValue::InternalLinkage,ConstantPointerNull::get(cast<PointerType>(tail->getType())),"escape");change.CreateStore(tail,slot);}
   if(mode=="packet_pointer")change.CreateLoad(PointerType::getUnqual(context),tail);
   if(mode=="packet_unknown"){auto f=module->getOrInsertFunction("unknown",FunctionType::get(change.getVoidTy(),{tail->getType()},false));change.CreateCall(f,{tail});}
  }
  bodyCount=std::distance(inst_begin(*target),inst_end(*target));
  auto *caller=Function::Create(FunctionType::get(Type::getVoidTy(context),false),GlobalValue::ExternalLinkage,"caller",*module);IRBuilder<> b(BasicBlock::Create(context,"entry",caller));
  Value *out=b.CreateAlloca(ArrayType::get(b.getInt8Ty(),60));Value *packet=b.CreateAlloca(b.getInt64Ty());b.CreateStore(b.getInt64(0),packet);
  if(mode=="null_packet")packet=ConstantPointerNull::get(PointerType::getUnqual(context));
  auto *call=b.CreateCall(target,{out,packet});call->setCallingConv(target->getCallingConv());b.CreateRetVoid();
  SmallVector<unsigned,2> checks;bool actual=component_link::memoryInlineContracts(*call,checks) && checks.empty();bool contextual=component_link::callerStatePreservesContracts(*target);bool expected=argc==4 && (mode=="ordinary_packet" || mode=="null_packet");
  outs()<<mode<<'\t'<<actual<<'\t'<<contextual<<'\n';
  if(actual!=expected || contextual!=expected)return 6;
  if(target->getFunctionType()!=beforeType || std::distance(inst_begin(*target),inst_end(*target))!=bodyCount)return 7;
  if(verifyModule(*module,&errs()))return 8;++cases;
 }
 outs()<<"PACKET_READ_CONTEXT cases="<<cases<<" source_body_unchanged=1\n";
}
