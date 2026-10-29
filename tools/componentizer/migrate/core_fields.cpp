// SPDX-License-Identifier: GPL-2.0-only
// Emit standard field CO-RE relocations for static scalar record users.
#include "field_records.h"
#include "pointer_core.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/Alignment.h"
#include "llvm/MC/TargetRegistry.h"
#include "llvm/Support/TargetSelect.h"
#include "llvm/Target/TargetMachine.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/Passes/PassBuilder.h"
namespace {
unsigned sourceIndex(Record &record,const std::string &name) {
 auto *type=cast<DICompositeType>(plain(record.debug->getVariable()->getType()));
 unsigned index=0;
 for(auto *node:type->getElements())if(auto *field=dyn_cast<DIDerivedType>(node)) {
  if(field->getTag()!=dwarf::DW_TAG_member)continue;
  if(field->getName()==name)return index;
  ++index;
 }
 throw std::runtime_error("field has no source member index");
}
struct Relocation {Record before,after;std::vector<Access> memory;FieldCalls originalCalls;};
}
int main(int argc,char **argv) {
 if(argc!=5){errs()<<"core-fields ORIGINAL_SOURCE.bc NEW_SOURCE.bc OUTPUT.bc REPORT.json\n";return 2;}
 try {
  LLVMContext context;SMDiagnostic diagnostic;
  auto before=parseIRFile(argv[1],diagnostic,context),after=parseIRFile(argv[2],diagnostic,context);
  if(!before||!after){diagnostic.print(argv[0],errs());return 2;}
  auto &layout=after->getDataLayout();std::vector<Relocation> plans;
  for(auto &global:after->globals()) {
   auto *original=before->getGlobalVariable(global.getName(),true);
   if(!original||!isa<StructType>(global.getValueType())||!isa<StructType>(original->getValueType()))continue;
   auto oldNames=names(*original),newNames=names(global);
   if(oldNames.empty()||oldNames!=newNames||offsets(*original)==offsets(global))continue;
   auto old=record(*original,before->getDataLayout()),next=record(global,layout);
   auto *oldType=cast<DICompositeType>(plain(old.debug->getVariable()->getType()));
   auto *newType=cast<DICompositeType>(plain(next.debug->getVariable()->getType()));
   if(newType->getName().empty()||newType->getName()!=oldType->getName())
    throw std::runtime_error("CO-RE needs the same named source record");
   bool moved=false;
   for(auto &[name,field]:old.fields) {
    auto &other=next.fields.at(name);
    if(!sameFieldType(field,other))
     throw std::runtime_error("changed field representation requires migration");
    moved|=field.offset!=other.offset;
   }
   if(!moved)continue;
   if(global.isThreadLocal()||global.getAddressSpace()||global.isConstant()!=original->isConstant())
    throw std::runtime_error("CO-RE needs the original storage class");
   auto calls=fieldCalls(next.global,newType,*before),previous=fieldCalls(old.global,oldType,*after);
   auto memory=accesses(next.global,next.fields,layout,&calls.calls);
   plans.push_back({std::move(old),std::move(next),std::move(memory),std::move(previous)});
  }
  json::Array rewritten;
  relocatePointerFields(*before,*after,rewritten);
  for(auto &plan:plans) {
   auto *source=plan.after.global;auto object=source->getName().str();
   auto *native=new GlobalVariable(*after,plan.before.global->getValueType(),source->isConstant(),
    GlobalValue::ExternalLinkage,nullptr,object+".native");
   native->setDSOLocal(false);native->setAlignment(plan.before.global->getAlign());
   nativeStorageBinding(*native,*plan.before.global);
   native->addDebugInfo(plan.before.debug);unit(*after,plan.before.debug);
   auto *description=cast<DICompositeType>(plain(plan.after.debug->getVariable()->getType()));
   for(auto access:plan.memory) {
    IRBuilder<> builder(access.instruction);
    auto *pointer=relocatedFieldPointer(builder,*after,source->getValueType(),native,*access.field,
      plan.before.fields.at(access.field->name),sourceIndex(plan.after,access.field->name),description);
    if(auto *load=dyn_cast<LoadInst>(access.instruction))load->setOperand(0,pointer);
    else if(auto *store=dyn_cast<StoreInst>(access.instruction))store->setOperand(1,pointer);
    else access.instruction->setOperand(0,pointer);
    Align available=commonAlignment(plan.before.global->getAlign().valueOrOne(),plan.before.fields.at(access.field->name).offset);
    if(auto *load=dyn_cast<LoadInst>(access.instruction)) {
     if(load->isAtomic()&&load->getAlign()>available)throw std::runtime_error("native atomic field alignment is insufficient");
     load->setAlignment(std::min(load->getAlign(),available));
    } else if(auto *store=dyn_cast<StoreInst>(access.instruction)) {
     if(store->isAtomic()&&store->getAlign()>available)throw std::runtime_error("native atomic field alignment is insufficient");
     store->setAlignment(std::min(store->getAlign(),available));
    } else if((isa<AtomicRMWInst>(access.instruction)&&cast<AtomicRMWInst>(access.instruction)->getAlign()>available)||
              (isa<AtomicCmpXchgInst>(access.instruction)&&cast<AtomicCmpXchgInst>(access.instruction)->getAlign()>available))
     throw std::runtime_error("native atomic field alignment is insufficient");
    clearFieldAliases(*access.instruction);
    rewritten.push_back(json::Object{{"object",object},{"type",description->getName()},{"field",access.field->name},
     {"source_offset",int64_t(access.field->offset)},{"native_offset",int64_t(plan.before.fields.at(access.field->name).offset)}});
   }
   originalWrites(plan.before,before->getDataLayout(),native,*after,
    &plan.originalCalls.calls,&plan.originalCalls.arguments);
   source->replaceAllUsesWith(native);source->eraseFromParent();native->setName(object);
  }
  if(verifyModule(*after,&errs()))return 1;
  // Native fields already use the live offsets. BPF preserve-access intrinsics
  // need the normal pipeline, including those present in the original input.
  if(Triple(after->getTargetTriple()).isBPF()) {
  // Upstream BPF's required O0 pipeline lowers preserve-access intrinsics.
  LLVMInitializeBPFTargetInfo();LLVMInitializeBPFTarget();LLVMInitializeBPFTargetMC();
  std::string targetError;
  const auto *target=TargetRegistry::lookupTarget(after->getTargetTriple(),targetError);
  if(!target){errs()<<targetError<<'\n';return 2;}
  std::unique_ptr<TargetMachine> machine(target->createTargetMachine(after->getTargetTriple(),"generic","",TargetOptions(),std::nullopt));
  LoopAnalysisManager loops;FunctionAnalysisManager functions;
  CGSCCAnalysisManager calls;ModuleAnalysisManager modules;
  PassBuilder passes(machine.get());passes.registerModuleAnalyses(modules);
  passes.registerCGSCCAnalyses(calls);passes.registerFunctionAnalyses(functions);
  passes.registerLoopAnalyses(loops);passes.crossRegisterProxies(loops,functions,calls,modules);
  auto pipeline=passes.buildPerModuleDefaultPipeline(OptimizationLevel::O0);pipeline.run(*after,modules);
  }
  if(verifyModule(*after,&errs()))return 1;
  std::error_code error;raw_fd_ostream output(argv[3],error);if(error)return 2;WriteBitcodeToFile(*after,output);output.close();
  raw_fd_ostream report(argv[4],error);if(error)return 2;
  report<<json::Value(json::Object{{"relocations",std::move(rewritten)},
   {"mode",Triple(after->getTargetTriple()).isBPF()?"bpf-core":"native-layout"},
   {"scope","scalar accesses and retained pointer loads of static records and record arguments; BPF uses standard libbpf CO-RE, Native uses live field offsets; original pointer contracts retained; no side storage or epoch"}})<<'\n';
 }catch(const std::runtime_error &error){
  errs()<<error.what()<<'\n';std::error_code io;raw_fd_ostream report(argv[4],io);
  if(io)return 2;
  report<<json::Value(json::Object{{"status","unsupported"},{"reason",error.what()}})<<'\n';return 1;
 }catch(const std::exception &error){errs()<<error.what()<<'\n';return 2;}
 return 0;
}
