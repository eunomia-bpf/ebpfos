// SPDX-License-Identifier: GPL-2.0-only
// Prototype: check a word offset into a complete one-word source object.
#include "tools/componentizer/idioms/percpu_symbol_types.h"
#include "tools/componentizer/component_link/exception_paths.h"
#include "tools/componentizer/plan/asm_terminal_trap.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Support/JSON.h"
using namespace llvm;
namespace {
// Layout descriptions select a check; they are never attached as verifier
// pointer facts. Retain all source pointers, NULLs, loads and address spaces.
struct Origins {
 ebpfos::ImageTypes &types;
 std::optional<ebpfos::Address> resolve(Value *value,SmallPtrSet<Value *,16> seen={}) {
  if(!value->getType()->isPointerTy()||value->getType()->getPointerAddressSpace()||
     !seen.insert(value).second)return std::nullopt;
  auto &image=types.image;
  bool debug=getenv("PX2_ORIGIN_DEBUG");
  if(debug){errs()<<"resolve ";value->printAsOperand(errs(),false);errs()<<"\n";}
  if(auto *global=dyn_cast<GlobalVariable>(value)) {
   if(global->getSection()!=".ksyms")return std::nullopt;
   auto ids=image.find(BTF_KIND_VAR,global->getName());
   if(ids.size()!=1)return std::nullopt;
   unsigned id=image.type(ids[0])->type;
   if(debug)errs()<<"global "<<global->getName()<<" id="<<id<<" match="<<x86_effects::matchesStorage(types,global->getValueType(),id)<<"\n";
   if(!x86_effects::matchesStorage(types,global->getValueType(),id))return std::nullopt;
   return ebpfos::Address{id,0};
  }
  if(auto *gep=dyn_cast<GEPOperator>(value)) {
   APInt offset(types.layout.getIndexSizeInBits(0),0);
   auto base=resolve(gep->getPointerOperand(),seen);
   if(!base||!gep->accumulateConstantOffset(types.layout,offset)||!offset.isSignedIntN(64))return std::nullopt;
   int64_t sum;
   if(__builtin_add_overflow(base->offset,offset.getSExtValue(),&sum))return std::nullopt;
   return ebpfos::Address{base->object,sum};
  }
  if(auto *load=dyn_cast<LoadInst>(value)) {
   auto base=resolve(load->getPointerOperand(),seen);
   if(!base||load->isAtomic())return std::nullopt;
   auto member=types.field(base->object,base->offset,types.layout.getPointerSize(0));
   if(debug)errs()<<"load member="<<(member?*member:0)<<"\n";
   return member?types.pointer(*member,value->getType()):std::nullopt;
  }
  SmallVector<Value *,8> inputs;
  if(auto *phi=dyn_cast<PHINode>(value))for(Value *input:phi->incoming_values())inputs.push_back(input);
  else if(auto *select=dyn_cast<SelectInst>(value))inputs={select->getTrueValue(),select->getFalseValue()};
  else return std::nullopt;
  std::optional<ebpfos::Address> result;
  for(auto *input:inputs) {
   // A NULL alternative has no competing layout. Ignoring it here does not
   // discharge nullability: the actual memory access is still checked.
   if(isa<ConstantPointerNull>(input))continue;
   auto next=resolve(input,seen);
   if(debug)errs()<<"join next="<<(next?next->object:0)<<" offset="<<(next?next->offset:0)<<" old="<<(result?result->object:0)<<"\n";
   if(!next)return std::nullopt;
   if(result&&*result!=*next) {
    // Compare the allocated layout only. For example, an RCU-tagged
    // pointer and its fallback can describe the same eight-byte object.
    // No tag, pointer fact, lifetime obligation or executable load changes.
    std::set<std::pair<unsigned,unsigned>> compared;
    if(result->offset!=next->offset||!image.sameGraph(image.strip(result->object),image.strip(next->object),compared))return std::nullopt;
   }
   result=next;
  }
  return result;
 }
};
// Only the complete scalar word or records/arrays with one full scalar word.
// Reject pointers, unions, padding, bitfields and larger allocations.
bool oneWord(const ebpfos::BTF &image,unsigned id,unsigned depth=0) {
 if(depth>32)return false;
 auto *type=image.type(image.strip(id));
 if(!type||btf__resolve_size(image.data,id)!=8)return false;
 if(btf_is_int(type))return !btf_int_offset(type)&&btf_int_bits(type)==64;
 if(btf_is_enum64(type))return true;
 if(btf_is_array(type))return btf_array(type)->nelems==1&&oneWord(image,btf_array(type)->type,depth+1);
 return btf_is_struct(type)&&btf_vlen(type)==1&&!btf_member_bit_offset(type,0)&&
   !btf_member_bitfield_size(type,0)&&oneWord(image,btf_members(type)[0].type,depth+1);
}
struct Checks:PassInfoMixin<Checks> {
 PreservedAnalyses run(Module &m,ModuleAnalysisManager &) {
  const char *path=getenv("EBPFOS_TYPE_BTF");if(!path)report_fatal_error("matching BTF required");
  ebpfos::ImageTypes types(path,m.getDataLayout());Origins origins{types};
  struct Site {Instruction *access;GetElementPtrInst *gep;unsigned object;};
  SmallVector<Site,16> sites;
  for(auto &f:m)for(auto &i:instructions(f)) {
   auto *load=dyn_cast<LoadInst>(&i);auto *store=dyn_cast<StoreInst>(&i);
   if(!load&&!store)continue;
   if((load&&load->isAtomic())||(store&&store->isAtomic()))continue;
   auto *valueType=load?load->getType():store->getValueOperand()->getType();
   auto *gep=dyn_cast<GetElementPtrInst>(load?load->getPointerOperand():store->getPointerOperand());
   if(!valueType->isIntegerTy(64)||!gep||gep->getNumIndices()!=1||
      !gep->getSourceElementType()->isIntegerTy(64)||gep->getAddressSpace()||
      isa<ConstantInt>(gep->getOperand(1)))continue;
   // Small index types can wrap their scaled address. Require the actual
   // 64-bit logical word index and check it before the GEP's memory use.
   if(!gep->getOperand(1)->getType()->isIntegerTy(64))continue;
   auto fact=origins.resolve(gep->getPointerOperand());
   if(!fact||fact->offset||isa<GlobalVariable>(gep->getPointerOperand())||
      !oneWord(types.image,fact->object))continue;
   sites.push_back({&i,gep,fact->object});
  }
  auto callbacks=component_link::exceptionCallbackClosure(m);
  SmallPtrSet<Function *,16> changed;SmallPtrSet<GetElementPtrInst *,16> oldGeps;
  json::Array records;unsigned trap=0;
  for(auto site:sites) {
   auto *use=site.access;auto *f=use->getFunction();auto *index=site.gep->getOperand(1);
   auto *result=f->getReturnType();bool integer=result->isIntegerTy()&&
      result->getIntegerBitWidth()>=32&&result->getIntegerBitWidth()<=64&&!callbacks.contains(f);
   if(!integer&&!trap){trap=component_link::terminalTrapDescriptor(m,types.image);
    if(!trap)report_fatal_error("existing terminal operation required");}
   IRBuilder<> before(use);before.SetCurrentDebugLocation(use->getDebugLoc());
   auto *outside=before.CreateICmpNE(index,ConstantInt::get(index->getType(),0),"loaded.word.outside");
   auto *end=SplitBlockAndInsertIfThen(outside,use,true);IRBuilder<> failure(end);
   if(integer){failure.CreateRet(ConstantInt::get(result,uint64_t(int64_t(-34))));end->eraseFromParent();}
   else asm_lifter::emitTerminalTrap(failure,trap);
   IRBuilder<> normal(use);auto *fixed=cast<GetElementPtrInst>(site.gep->clone());
   fixed->setOperand(1,ConstantInt::get(index->getType(),0));normal.Insert(fixed,"loaded.word.address");
   if(auto *load=dyn_cast<LoadInst>(use))load->setOperand(0,fixed);else cast<StoreInst>(use)->setOperand(1,fixed);
   records.push_back(json::Object{{"function",f->getName()},{"object",types.image.name(site.object)},
      {"btf_id",int64_t(site.object)},{"store",isa<StoreInst>(use)},
      {"volatile",isa<LoadInst>(use)?cast<LoadInst>(use)->isVolatile():cast<StoreInst>(use)->isVolatile()},
      {"failure",integer?"integer -ERANGE bits":"existing terminal operation"}});
   changed.insert(f);oldGeps.insert(site.gep);
  }
  for(auto *gep:oldGeps)if(gep->use_empty())gep->eraseFromParent();
  component_link::invalidateFailureEffects(m,changed);
  if(verifyModule(m,&errs()))report_fatal_error("invalid loaded word check");
  outs()<<json::Value(json::Object{{"word_checks",int64_t(sites.size())},{"sites",std::move(records)}})<<'\n';
  return sites.empty()?PreservedAnalyses::all():PreservedAnalyses::none();
 }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo(){return{
 LLVM_PLUGIN_API_VERSION,"prototype-loaded-word-checks",LLVM_VERSION_STRING,[](PassBuilder &b){
 b.registerPipelineParsingCallback([](StringRef n,ModulePassManager &p,ArrayRef<PassBuilder::PipelineElement>){
  if(n!="proto-loaded-word-checks")return false;p.addPass(Checks());return true;});}};}
