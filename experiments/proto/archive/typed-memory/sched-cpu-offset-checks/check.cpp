// SPDX-License-Identifier: GPL-2.0-only
// Prototype: checked CPU selection replaces integer per-CPU address recovery.
#include "tools/componentizer/idioms/percpu_symbol_types.h"
#include "tools/componentizer/component_link/exception_paths.h"
#include "tools/componentizer/plan/asm_terminal_trap.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/Utils/Local.h"
#include "llvm/Support/JSON.h"
using namespace llvm;
namespace {
unsigned arrayType(const ebpfos::BTF &image,unsigned id) {
 for(unsigned depth=0;depth<16;++depth) {
  id=image.strip(id);auto *t=image.type(id);if(!t)return 0;
  if(btf_is_array(t))return id;
  if(!btf_is_struct(t)||btf_vlen(t)!=1||btf_member_bit_offset(t,0)||btf_member_bitfield_size(t,0))return 0;
  id=btf_members(t)[0].type;
 }return 0;
}
struct Offsets {
 GlobalVariable *table;unsigned count;
 Value *cpu(Value *offset,SmallPtrSet<Value *,16> seen={}) {
  if(!seen.insert(offset).second)return nullptr;
  if(auto *load=dyn_cast<LoadInst>(offset)) {
   if(!load->isSimple()||!load->getType()->isIntegerTy(64))return nullptr;
   auto *gep=dyn_cast<GetElementPtrInst>(load->getPointerOperand());
   if(!gep||gep->getPointerOperand()!=table||gep->getNumIndices()!=2||gep->getAddressSpace())return nullptr;
   auto *array=dyn_cast<ArrayType>(gep->getSourceElementType());auto *zero=dyn_cast<ConstantInt>(gep->getOperand(1));
   if(!array||array->getNumElements()!=count||!array->getElementType()->isIntegerTy(64)||!zero||!zero->isZero())return nullptr;
   Value *index=gep->getOperand(2);
   if(auto *cast=dyn_cast<CastInst>(index);cast&&(cast->getOpcode()==Instruction::SExt||cast->getOpcode()==Instruction::ZExt))index=cast->getOperand(0);
   auto *type=dyn_cast<IntegerType>(index->getType());
   return type&&type->getBitWidth()<=64&&type->getBitWidth()>=Log2_64_Ceil(uint64_t(count)+1)?index:nullptr;
  }
  SmallVector<Value *,4> incoming;
  if(auto *phi=dyn_cast<PHINode>(offset))for(Value *v:phi->incoming_values())incoming.push_back(v);
  else if(auto *select=dyn_cast<SelectInst>(offset))incoming={select->getTrueValue(),select->getFalseValue()};
  else return nullptr;
  Value *result=nullptr;
  for(auto *v:incoming){auto *next=cpu(v,seen);if(!next||(result&&result!=next))return nullptr;result=next;}
  return result;
 }
};
struct Checks:PassInfoMixin<Checks> {
 PreservedAnalyses run(Module &m,ModuleAnalysisManager &) {
  const char *path=getenv("EBPFOS_TYPE_BTF");if(!path)report_fatal_error("matching image required");
  ebpfos::ImageTypes types(path,m.getDataLayout());auto area=ebpfos::cpuAreaView(types.image);
  auto *table=m.getGlobalVariable("__per_cpu_offset");auto *root=m.getGlobalVariable("__percpu_area");
  unsigned count=0,diagnosticArray=0;bool tableLayout=false,rootLayout=false;
  if(area&&table&&root&&!table->hasInitializer()&&!root->hasInitializer()&&table->getSection()==".ksyms"&&root->getSection()==".ksyms"&&root->getMetadata("ebpfos.percpu.area.root")) {
   auto ids=types.image.find(BTF_KIND_VAR,table->getName());
   if(ids.size()==1) {
    unsigned id=arrayType(types.image,types.image.type(ids[0])->type);diagnosticArray=id;auto *t=types.image.type(id);
    Type *physical=table->getValueType();
    if(auto *record=dyn_cast<StructType>(physical);record&&record->getNumElements()==1)physical=record->getElementType(0);
    tableLayout=x86_effects::matchesStorage(types,physical,id);// The existing section-root description supplies only its byte extent.
    // Pass the actual named per-CPU VAR to helper153; that helper checks
    // the template capability. Do not invent a full physical record match
    // across the image's pointer-field overlays or attach a pointee tag.
    auto *description=root->getMetadata("ebpfos.percpu.area.root");
    auto *bytes=description&&description->getNumOperands()==1?mdconst::dyn_extract<ConstantInt>(description->getOperand(0)):nullptr;
    rootLayout=bytes&&bytes->getZExtValue()==area->size;
    if(t&&btf_is_array(t)&&btf_array(t)->nelems&&btf_array(t)->nelems<=UINT32_MAX&&
       m.getDataLayout().getTypeAllocSize(table->getValueType())==btf__resolve_size(types.image.data,id)&&
       tableLayout&&rootLayout)
     count=btf_array(t)->nelems;
   }
  }
  struct Site{IntToPtrInst *pointer;Value *cpu;uint64_t offset;};SmallVector<Site,8> sites;
  Offsets offsets{table,count};
  if(count)for(auto &f:m)for(auto &i:instructions(f))if(auto *pointer=dyn_cast<IntToPtrInst>(&i)) {
   if(pointer->getAddressSpace()||!pointer->getSrcTy()->isIntegerTy(64))continue;
   auto *sum=dyn_cast<BinaryOperator>(pointer->getOperand(0));if(!sum||sum->getOpcode()!=Instruction::Add)continue;
   for(unsigned side=0;side<2;++side) {
    auto *base=dyn_cast<PtrToIntOperator>(sum->getOperand(side));if(!base)continue;
    Value *address=base->getPointerOperand();APInt delta(64,0);
    if(auto *gep=dyn_cast<GEPOperator>(address)) {
     if(gep->getPointerOperand()!=root||!gep->accumulateConstantOffset(m.getDataLayout(),delta))continue;
    }else if(address!=root)continue;
    if(delta.isNegative()||delta.getZExtValue()>=area->size)continue;
    auto *cpu=offsets.cpu(sum->getOperand(1-side));if(cpu)sites.push_back({pointer,cpu,delta.getZExtValue()});
   }
  }
  auto callbacks=component_link::exceptionCallbackClosure(m);SmallPtrSet<Function *,8> changed;unsigned trap=0;json::Array records;
  for(auto site:sites) {
   auto *pointer=site.pointer;auto *f=pointer->getFunction();auto *result=f->getReturnType();
   bool integer=result->isIntegerTy()&&result->getIntegerBitWidth()>=32&&result->getIntegerBitWidth()<=64&&!callbacks.contains(f);
   if(!integer&&!trap){trap=component_link::terminalTrapDescriptor(m,types.image);if(!trap)report_fatal_error("existing terminal operation required");}
   auto guard=[&](Value *bad,int error) {
    auto *end=SplitBlockAndInsertIfThen(bad,pointer,true);IRBuilder<> fail(end);
    if(integer){fail.CreateRet(ConstantInt::get(result,uint64_t(int64_t(error))));end->eraseFromParent();}
    else asm_lifter::emitTerminalTrap(fail,trap);
   };
   IRBuilder<> b(pointer);b.SetCurrentDebugLocation(pointer->getDebugLoc());
   guard(b.CreateICmpUGE(site.cpu,ConstantInt::get(site.cpu->getType(),count),"cpu.outside"),-34);
   b.SetInsertPoint(pointer);
   auto *cpu32=b.CreateZExtOrTrunc(site.cpu,b.getInt32Ty());
   auto *signature=FunctionType::get(b.getPtrTy(),{b.getPtrTy(),b.getInt32Ty()},false);
   auto *helper=ConstantExpr::getIntToPtr(b.getInt64(153),b.getPtrTy());
   auto *object=b.CreateCall(signature,helper,{root,cpu32},"checked.cpu.object");
   guard(b.CreateICmpEQ(object,ConstantPointerNull::get(b.getPtrTy()),"cpu.object.null"),-14);
   b.SetInsertPoint(pointer);auto *field=b.CreateGEP(b.getInt8Ty(),object,b.getInt64(site.offset),"checked.cpu.field");
   pointer->replaceAllUsesWith(field);RecursivelyDeleteTriviallyDeadInstructions(pointer);changed.insert(f);
   records.push_back(json::Object{{"function",f->getName()},{"cpu_count",int64_t(count)},{"field_offset",int64_t(site.offset)},
     {"guards",2},{"helper",153},{"failure",integer?"integer -ERANGE/-EFAULT bits":"existing terminal operation"}});
  }
  component_link::invalidateFailureEffects(m,changed);
  if(verifyModule(m,&errs()))report_fatal_error("invalid checked CPU offset lowering");
  outs()<<json::Value(json::Object{{"checks",int64_t(sites.size()*2)},{"sites",std::move(records)},{"table_array",int64_t(diagnosticArray)},{"table_layout",tableLayout},{"root_layout",rootLayout},{"cpu_count",int64_t(count)}})<<'\n';
  return sites.empty()?PreservedAnalyses::all():PreservedAnalyses::none();
 }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo(){return{
 LLVM_PLUGIN_API_VERSION,"prototype-cpu-offset-checks",LLVM_VERSION_STRING,[](PassBuilder &builder){
 builder.registerPipelineParsingCallback([](StringRef name,ModulePassManager &manager,ArrayRef<PassBuilder::PipelineElement>){
  if(name!="proto-cpu-offset-checks")return false;manager.addPass(Checks());return true;});}};}
