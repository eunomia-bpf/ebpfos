// SPDX-License-Identifier: GPL-2.0-only
// Prototype: NULL checks at pointer stores and decoded memory instructions.
#include "tools/componentizer/btf_image_types.h"
#include "tools/componentizer/component_link/exception_paths.h"
#include "tools/componentizer/idioms/atomic_memory_footprint.h"
#include "tools/componentizer/idioms/locked_bits_footprint.h"
#include "tools/componentizer/idioms/image_nonnull_arguments.h"
#include "tools/componentizer/plan/asm_terminal_trap.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Support/JSON.h"
using namespace llvm;
namespace {
// Mirror the image's existing non-NULL field obligation. This decides where
// to check a stored value; it supplies no store permission, type or lifetime.
bool nonnullPointee(const ebpfos::BTF &image,unsigned id) {
 std::set<unsigned> seen;
 while(id&&seen.insert(id).second){auto *t=image.type(id);if(!t)return false;
  if(btf_is_type_tag(t)&&!btf_kflag(t)&&image.name(id)=="nonnull")return true;
  if(!btf_is_mod(t)&&!btf_is_typedef(t)&&!btf_is_type_tag(t))break;id=t->type;
 }return false;
}
bool requiredCell(ebpfos::ImageTypes &types,unsigned root,uint64_t offset,unsigned expected,std::set<unsigned> seen={}) {
 auto &image=types.image;unsigned id=image.strip(root);auto *t=image.type(id);
 if(!t||!seen.insert(id).second)return false;
 if(btf_is_array(t)){auto *a=btf_array(t);int64_t bytes=btf__resolve_size(image.data,a->type);
  return bytes>0&&offset/bytes<a->nelems&&requiredCell(types,a->type,offset%bytes,expected,seen);}
 if(!btf_is_struct(t)||offset>=t->size)return false;
 unsigned covering=0;bool required=false;
 for(unsigned n=0;n<btf_vlen(t);++n){auto member=btf_members(t)[n];uint64_t bits=btf_member_bit_offset(t,n);
  int64_t bytes=btf__resolve_size(image.data,member.type);
  if(bytes<=0||offset<bits/8||offset-bits/8>=uint64_t(bytes))continue;++covering;
  if(btf_member_bitfield_size(t,n)||bits%8||bits/8>t->size||uint64_t(bytes)>t->size-bits/8)continue;
  auto *pointer=image.type(image.strip(member.type));uint64_t delta=offset-bits/8;
  if(pointer&&btf_is_ptr(pointer)){
   if(delta||bytes!=8||member.type!=expected)continue;
   required=nonnullPointee(image,pointer->type);StringRef name=btf__name_by_offset(image.data,member.name_off);
   for(StringRef suffix:{"__safe_trusted","__safe_rcu"}){
    auto schemas=image.find(BTF_KIND_STRUCT,image.name(id)+suffix.str());if(schemas.size()!=1)continue;
    auto *schema=image.type(schemas.front());
    for(unsigned k=0;k<btf_vlen(schema);++k){auto m=btf_members(schema)[k];auto *p=image.type(m.type);
     if(p&&btf_is_ptr(p)&&image.strip(p->type)==image.strip(pointer->type)&&name==btf__name_by_offset(image.data,m.name_off))required=true;
    }
   }
  }else required=requiredCell(types,member.type,delta,expected,seen);
 }return covering==1&&required;
}
bool requiredStore(StoreInst &store,ebpfos::ImageTypes &types) {
 auto *value=store.getValueOperand(),*destination=store.getPointerOperand();
 if(!value->getType()->isPointerTy()||value->getType()->getPointerAddressSpace()||destination->getType()->getPointerAddressSpace()||store.isAtomic())return false;
 auto *access=store.getMetadata("ebpfos.btf.access");if(!access||access->getNumOperands()!=3)return false;
 uint64_t a[3];for(unsigned n=0;n<3;++n){auto *c=mdconst::dyn_extract<ConstantInt>(access->getOperand(n));
  if(!c||!c->getType()->isIntegerTy(64)||c->getValue().getActiveBits()>(n==1?63u:32u))return false;a[n]=c->getZExtValue();}
 auto field=types.field(a[0],a[1],8);if(!field||*field!=a[2])return false;
 auto *pointer=types.image.type(types.image.strip(*field));if(!pointer||!btf_is_ptr(pointer))return false;
 int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(destination,offset,types.layout);if(offset<0)return false;
 uint64_t object=0,parent=0;
 if(auto *arg=dyn_cast<Argument>(base)){
  auto attr=arg->getParent()->getAttributes().getParamAttr(arg->getArgNo(),"ebpfos.btf.pointee");
  if(!attr.isStringAttribute()||attr.getValueAsString().getAsInteger(10,object))return false;
 }else if(auto *inst=dyn_cast<Instruction>(base)){
  auto *m=inst->getMetadata("ebpfos.btf.pointee");if(!m||m->getNumOperands()!=2)return false;
  auto *id=mdconst::dyn_extract<ConstantInt>(m->getOperand(0)),*start=mdconst::dyn_extract<ConstantInt>(m->getOperand(1));
  if(!id||!start||id->getValue().getActiveBits()>32||start->getValue().getActiveBits()>63)return false;
  object=id->getZExtValue();parent=start->getZExtValue();
 }else return false;
 return object&&object==a[0]&&parent<=UINT64_MAX-uint64_t(offset)&&parent+offset==a[1]&&requiredCell(types,a[0],a[1],a[2]);
}
bool knownNonnull(Value *value,Instruction &use,DominatorTree &tree) {
 value=value->stripPointerCasts();
 if(isa<AllocaInst>(value)||isa<GlobalValue>(value))return true;
 if(ebpfos::image_nonnull_detail::sourceNonnullByBranch(value,use,tree))return true;
 SmallPtrSet<const Argument *,1> inferred;ebpfos::ImageNonnullOptions facts;
 facts.checkedNonnull=[](const Argument &arg){return ebpfos::checkedNonnullArgument(arg);};
 return ebpfos::sourceNonnullAt(value,use,tree,inferred,facts);
}
struct Checks:PassInfoMixin<Checks> {
 PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
  const char *path=getenv("EBPFOS_TYPE_BTF");if(!path)report_fatal_error("matching image required");
  ebpfos::ImageTypes types(path,module.getDataLayout());
  struct Site{Instruction *use;Value *pointer;StringRef kind;};SmallVector<Site,32> sites;
  for(auto &f:module)for(auto &i:instructions(f)){
   if(auto *store=dyn_cast<StoreInst>(&i);store&&requiredStore(*store,types))sites.push_back({store,store->getValueOperand(),"stored pointer value"});
   if(auto *call=dyn_cast<CallInst>(&i);call&&isa<InlineAsm>(call->getCalledOperand())&&!call->arg_empty()&&call->getArgOperand(0)->getType()->isPointerTy())
    if(ebpfos::atomicMemoryFootprint(*call,types.image)||ebpfos::lockedBitsFootprint(*call,types.image))sites.push_back({call,call->getArgOperand(0),"decoded atomic memory operand"});
  }
  DenseMap<Function *,std::unique_ptr<DominatorTree>> trees;SmallPtrSet<Function *,32> changed;
  json::Array records,conflicts;unsigned trap=0;auto callbacks=component_link::exceptionCallbackClosure(module);
  for(auto site:sites){auto *use=site.use;auto *f=use->getFunction();auto *pointer=site.pointer->stripPointerCasts();
   if(pointer->getType()->getPointerAddressSpace())continue;
   if(isa<ConstantPointerNull>(pointer)){conflicts.push_back(json::Object{{"function",f->getName()},{"kind",site.kind}});continue;}
   auto &tree=trees[f];if(!tree)tree=std::make_unique<DominatorTree>(*f);
   if(!tree->isReachableFromEntry(use->getParent())||knownNonnull(pointer,*use,*tree))continue;
   IRBuilder<> before(use);before.SetCurrentDebugLocation(use->getDebugLoc());
   auto *condition=before.CreateICmpEQ(pointer,ConstantPointerNull::get(cast<PointerType>(pointer->getType())),"memory.use.null");
   auto *end=SplitBlockAndInsertIfThen(condition,use,true);IRBuilder<> failure(end);
   auto *result=f->getReturnType();bool integer=result->isIntegerTy()&&result->getIntegerBitWidth()>=32&&result->getIntegerBitWidth()<=64&&!callbacks.contains(f);
   if(integer){failure.CreateRet(ConstantInt::get(result,uint64_t(int64_t(-14))));end->eraseFromParent();}
   else {if(!trap){trap=component_link::terminalTrapDescriptor(module,types.image);if(!trap)report_fatal_error("existing terminal operation required");}asm_lifter::emitTerminalTrap(failure,trap);}
   tree->recalculate(*f);changed.insert(f);
   records.push_back(json::Object{{"function",f->getName()},{"kind",site.kind},{"line",int64_t(use->getDebugLoc()?use->getDebugLoc().getLine():0)},{"failure",integer?"integer -EFAULT bits":"existing terminal operation"}});
  }
  component_link::invalidateFailureEffects(module,changed);if(verifyModule(module,&errs()))report_fatal_error("invalid memory-use NULL check");
  outs()<<json::Value(json::Object{{"checks",int64_t(records.size())},{"sites",std::move(records)},{"literal_null_conflicts",std::move(conflicts)}})<<'\n';
  return changed.empty()?PreservedAnalyses::all():PreservedAnalyses::none();
 }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo(){return{LLVM_PLUGIN_API_VERSION,"prototype-memory-use-null",LLVM_VERSION_STRING,[](PassBuilder &b){b.registerPipelineParsingCallback([](StringRef name,ModulePassManager &m,ArrayRef<PassBuilder::PipelineElement>){if(name!="proto-memory-use-null-checks")return false;m.addPass(Checks());return true;});}};}
