// SPDX-License-Identifier: GPL-2.0-only
// Prototype: recover source structure layout to select a word-index check.
#include "tools/componentizer/idioms/percpu_symbol_types.h"
#include "tools/componentizer/component_link/exception_paths.h"
#include "tools/componentizer/plan/asm_terminal_trap.h"
#include "tools/componentizer/plan/koperation_result.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Support/JSON.h"
using namespace llvm;
namespace {
// Layout discovery selects a guard only. It adds no executable pointer,
// trust, lifetime, nullability or field-write declaration.
struct Origins {
 ebpfos::ImageTypes &types;
 DenseMap<StructType *,unsigned> recordLayouts;
 explicit Origins(ebpfos::ImageTypes &image):types(image){}
 std::optional<ebpfos::Address> resolve(Value *value,SmallPtrSet<Value *,16> seen={}) {
  if(!value->getType()->isPointerTy()||value->getType()->getPointerAddressSpace()||
     !seen.insert(value).second)return std::nullopt;
  auto &image=types.image;
  if(auto *arg=dyn_cast<Argument>(value)) {
   auto attr=arg->getParent()->getAttributes().getParamAttr(arg->getArgNo(),"ebpfos.btf.pointee");unsigned id=0;
   if(!attr.isStringAttribute()||attr.getValueAsString().getAsInteger(10,id)||!image.type(id))return std::nullopt;
   return ebpfos::Address{id,0};
  }
  if(auto *global=dyn_cast<GlobalVariable>(value)) {
   if(global->getSection()!=".ksyms")return std::nullopt;
   auto ids=image.find(BTF_KIND_VAR,global->getName());
   if(ids.size()!=1)return std::nullopt;
   unsigned id=image.type(ids[0])->type;
   if(!x86_effects::matchesStorage(types,global->getValueType(),id))return std::nullopt;
   return ebpfos::Address{id,0};
  }
  if(auto *gep=dyn_cast<GEPOperator>(value)) {
   APInt offset(types.layout.getIndexSizeInBits(0),0);auto base=resolve(gep->getPointerOperand(),seen);
   // The source GEP also names a complete physical structure. Use that
   // layout to select a guard when producer descriptions were erased.
   // No type, trust or lifetime fact is attached to the actual pointer.
   if(!base)if(auto *record=dyn_cast<StructType>(gep->getSourceElementType());record&&record->hasName()&&!record->isOpaque()) {
    auto found=recordLayouts.find(record);
    if(found==recordLayouts.end()) {
     StringRef name=record->getName();unsigned match=0;bool ambiguous=false;
     if(name.consume_front("struct."))for(unsigned candidate:image.find(BTF_KIND_STRUCT,name))
      if(x86_effects::matchesStorage(types,record,candidate)) {if(match){ambiguous=true;break;}match=candidate;}
     found=recordLayouts.insert({record,ambiguous?0:match}).first;
    }
    if(found->second)base=ebpfos::Address{found->second,0};
   }
   if(!base||!gep->accumulateConstantOffset(types.layout,offset)||!offset.isSignedIntN(64))return std::nullopt;
   int64_t sum;if(__builtin_add_overflow(base->offset,offset.getSExtValue(),&sum))return std::nullopt;
   return ebpfos::Address{base->object,sum};
  }
  if(auto *load=dyn_cast<LoadInst>(value)) {
   auto base=resolve(load->getPointerOperand(),seen);if(!base||load->isAtomic())return std::nullopt;
   auto member=types.field(base->object,base->offset,types.layout.getPointerSize(0));
   return member?types.pointer(*member,value->getType()):std::nullopt;
  }
  SmallVector<Value *,8> inputs;
  if(auto *phi=dyn_cast<PHINode>(value))for(Value *input:phi->incoming_values())inputs.push_back(input);
  else if(auto *select=dyn_cast<SelectInst>(value))inputs={select->getTrueValue(),select->getFalseValue()};
  else return std::nullopt;
  std::optional<ebpfos::Address> result;
  for(auto *input:inputs) {
   if(isa<ConstantPointerNull>(input))continue;
   auto next=resolve(input,seen);if(!next)return std::nullopt;
   if(result&&*result!=*next) {
    std::set<std::pair<unsigned,unsigned>> compared;
    if(result->offset!=next->offset||!image.sameGraph(image.strip(result->object),image.strip(next->object),compared))return std::nullopt;
   }
   result=next;
  }
  return result;
 }
};
// A complete scalar word, possibly wrapped in one-element arrays/records.
bool word(const ebpfos::BTF &image,unsigned id,unsigned depth=0) {
 if(depth>32)return false;auto *type=image.type(image.strip(id));
 if(!type||btf__resolve_size(image.data,id)!=8)return false;
 if(btf_is_int(type))return !btf_int_offset(type)&&btf_int_bits(type)==64;
 if(btf_is_enum64(type))return true;
 if(btf_is_array(type))return btf_array(type)->nelems==1&&word(image,btf_array(type)->type,depth+1);
 return btf_is_struct(type)&&btf_vlen(type)==1&&!btf_member_bit_offset(type,0)&&
   !btf_member_bitfield_size(type,0)&&word(image,btf_members(type)[0].type,depth+1);
}
// Find an exact embedded one-word subobject. Do not pick the first element
// of a larger array, cross a union, accept padding, or truncate a larger field.
std::optional<unsigned> subword(const ebpfos::BTF &image,unsigned id,int64_t offset,unsigned depth=0) {
 if(depth>32||offset<0)return std::nullopt;
 if(!offset&&word(image,id))return id;
 auto *type=image.type(image.strip(id));if(!type||!btf_is_struct(type))return std::nullopt;
 std::optional<unsigned> result;
 for(unsigned n=0;n<btf_vlen(type);++n) {
  unsigned bits=btf_member_bit_offset(type,n);if(bits%8||btf_member_bitfield_size(type,n))continue;
  unsigned member=btf_members(type)[n].type;int64_t bytes=btf__resolve_size(image.data,member),delta=offset-bits/8;
  if(delta<0||bytes<8||delta>bytes-8)continue;
  auto next=subword(image,member,delta,depth+1);if(!next)continue;
  if(result)return std::nullopt;result=next;
 }
 return result;
}
struct Checks:PassInfoMixin<Checks> {
 PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
  const char *path=getenv("EBPFOS_TYPE_BTF");if(!path)report_fatal_error("matching image BTF required");
  ebpfos::ImageTypes types(path,module.getDataLayout());Origins origins{types};
  struct Site {Instruction *use;GetElementPtrInst *gep;unsigned operand,object,field;int64_t offset;StringRef operation;};
  SmallVector<Site,16> sites;SmallPtrSet<GetElementPtrInst *,16> oldGeps;
  for(auto &f:module)for(auto &i:instructions(f))if(auto *gep=dyn_cast<GetElementPtrInst>(&i)) {
   if(gep->getNumIndices()!=1||!gep->getSourceElementType()->isIntegerTy(64)||gep->getAddressSpace()||
      !gep->getOperand(1)->getType()->isIntegerTy(64)||isa<ConstantInt>(gep->getOperand(1)))continue;
   auto origin=origins.resolve(gep->getPointerOperand());if(!origin)continue;
   // This question is embedded fields, not the previously measured complete
   // one-word object. Excluding those also makes repeated composition stable.
   if(!origin->offset&&word(types.image,origin->object))continue;
   auto field=subword(types.image,origin->object,origin->offset);if(!field)continue;
   for(Use &u:gep->uses()) {
    auto *use=dyn_cast<Instruction>(u.getUser());unsigned operand=u.getOperandNo();StringRef operation;
    if(auto *load=dyn_cast_or_null<LoadInst>(use);load&&operand==0&&load->getType()->isIntegerTy(64))operation="load";
    if(auto *store=dyn_cast_or_null<StoreInst>(use);store&&operand==1&&store->getValueOperand()->getType()->isIntegerTy(64))operation="store";
    if(auto *rmw=dyn_cast_or_null<AtomicRMWInst>(use);rmw&&operand==0&&rmw->getValOperand()->getType()->isIntegerTy(64))operation="atomicrmw";
    if(auto *cmp=dyn_cast_or_null<AtomicCmpXchgInst>(use);cmp&&operand==0&&cmp->getCompareOperand()->getType()->isIntegerTy(64))operation="cmpxchg";
    if(auto *call=dyn_cast_or_null<CallInst>(use)) {
     auto footprint=ebpfos::koperationMemoryAccess(*call,u);
     if(footprint&&footprint->bytes==8)operation="lowered memory instruction";
    }
    if(!operation.empty())sites.push_back({use,gep,operand,origin->object,*field,origin->offset,operation});
   }
  }
  auto callbacks=component_link::exceptionCallbackClosure(module);unsigned trap=0;
  SmallPtrSet<Function *,16> changed;json::Array records;
  for(auto site:sites) {
   auto *use=site.use;auto *function=use->getFunction();auto *index=site.gep->getOperand(1);auto *result=function->getReturnType();
   bool integer=result->isIntegerTy()&&result->getIntegerBitWidth()>=32&&result->getIntegerBitWidth()<=64&&!callbacks.contains(function);
   if(!integer&&!trap){trap=component_link::terminalTrapDescriptor(module,types.image);if(!trap)report_fatal_error("existing terminal operation required");}
   IRBuilder<> before(use);before.SetCurrentDebugLocation(use->getDebugLoc());
   auto *outside=before.CreateICmpNE(index,ConstantInt::get(index->getType(),0),"record.word.outside");
   auto *end=SplitBlockAndInsertIfThen(outside,use,true);IRBuilder<> failure(end);
   if(integer){failure.CreateRet(ConstantInt::get(result,uint64_t(int64_t(-34))));end->eraseFromParent();}
   else asm_lifter::emitTerminalTrap(failure,trap);
   IRBuilder<> normal(use);auto *fixed=cast<GetElementPtrInst>(site.gep->clone());
   fixed->setOperand(1,ConstantInt::get(index->getType(),0));normal.Insert(fixed,"record.word.address");use->setOperand(site.operand,fixed);
   records.push_back(json::Object{{"function",function->getName()},{"object",types.image.name(types.image.strip(site.object))},
     {"btf_id",int64_t(site.object)},{"offset",site.offset},{"field_btf_id",int64_t(site.field)},
     {"operation",site.operation},{"failure",integer?"integer -ERANGE bits":"existing terminal operation"}});
   oldGeps.insert(site.gep);changed.insert(function);
  }
  for(auto *gep:oldGeps)if(gep->use_empty())gep->eraseFromParent();
  component_link::invalidateFailureEffects(module,changed);
  if(verifyModule(module,&errs()))report_fatal_error("invalid embedded word check");
  outs()<<json::Value(json::Object{{"checks",int64_t(sites.size())},{"sites",std::move(records)}})<<'\n';
  return sites.empty()?PreservedAnalyses::all():PreservedAnalyses::none();
 }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo(){return{
 LLVM_PLUGIN_API_VERSION,"prototype-structure-word-checks",LLVM_VERSION_STRING,[](PassBuilder &builder){
 builder.registerPipelineParsingCallback([](StringRef name,ModulePassManager &manager,ArrayRef<PassBuilder::PipelineElement>){
  if(name!="proto-structure-word-checks")return false;manager.addPass(Checks());return true;});}};}
