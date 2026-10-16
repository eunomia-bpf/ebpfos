// SPDX-License-Identifier: GPL-2.0-only
// Export original permanent per-CPU objects, with a checked CPU index. This
// creates no allocation, pointer-field assertion or verifier extension.
#include "cpu_instance_names.h"
#include "../idioms/percpu_symbol_types.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <fstream>
using namespace llvm;
static bool permanent(const GlobalVariable &global) {
  return !global.getSection().starts_with(".init") && !global.getSection().starts_with(".exit") &&
      !global.getSection().starts_with(".discard") &&
      global.hasDefinitiveInitializer() && !global.isExternallyInitialized() &&
      !global.isThreadLocal() && !global.getAddressSpace() &&
      !global.hasAvailableExternallyLinkage() && !global.hasWeakLinkage() &&
      !global.hasLinkOnceLinkage() && !global.hasCommonLinkage() &&
      !global.isInterposable();
}
int main(int argc,char **argv) {
  if(argc!=5){errs()<<"usage: export-cpu-instances NATIVE_BC BTF OUTPUT_BC FRAGMENT\n";return 2;}
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 1;}
  auto *offsets=module->getGlobalVariable("__per_cpu_offset",true);
  auto *count=module->getGlobalVariable("nr_cpu_ids",true);
  auto *array=offsets ? dyn_cast<ArrayType>(offsets->getValueType()):nullptr;
  if(!offsets || !count || !permanent(*offsets) || !permanent(*count) ||
      !array || !array->getElementType()->isIntegerTy(64) || !array->getNumElements() ||
      array->getNumElements()>UINT32_MAX || !count->getValueType()->isIntegerTy(32) ||
      module->getDataLayout().getPointerSizeInBits()!=64) {
    errs()<<"missing permanent native CPU-offset array/count\n";return 1;
  }
  // Reuse the existing complete source/storage proof, including the matching
  // native BTF VAR, source DWARF and every embedded field. It grants no rights.
  x86_effects::bindCpuSymbols(*module,argv[2]);
  ebpfos::ImageTypes types(argv[2],module->getDataLayout());
  DIBuilder debug(*module,true);std::ofstream fragment(argv[4]);if(!fragment)return 1;
  json::Array rows;unsigned exported=0;SmallVector<GlobalVariable *,32> sources;
  for(auto &global:module->globals())
    if(global.getSection().starts_with(".data..percpu"))sources.push_back(&global);
  for(auto *global:sources) {
    json::Object row{{"object",global->getName().str()}};
    auto refuse=[&](StringRef reason){row["status"]="refused";row["reason"]=reason.str();rows.push_back(std::move(row));};
    auto *identity=global->getMetadata("ebpfos.percpu.symbol");
    if(!permanent(*global) || global->isConstant() || !identity || identity->getNumOperands()!=2) {
      refuse("not a proved permanent native per-CPU object");continue;
    }
    auto *id=mdconst::dyn_extract<ConstantInt>(identity->getOperand(1));
    unsigned type=id ? types.image.strip(id->getZExtValue(),false):0;
    auto *record=types.image.type(type);
    if(!record || !btf_is_struct(record) || !record->size) {
      refuse("return is not a complete nominal struct");continue;
    }
    SmallVector<DIGlobalVariableExpression *,2> descriptions;global->getDebugInfo(descriptions);
    if(descriptions.empty()){refuse("missing original source description");continue;}
    auto *source=descriptions.front()->getVariable();auto *sourceType=source->getType();
    if(!ebpfos::objectParameterLayout(types,type,sourceType)) {
      refuse("source return description disagrees with native BTF");continue;
    }
    std::string name=ebpfos::native_set::cpuInstanceName(global->getName());
    if(module->getNamedValue(name)){errs()<<"CPU-instance export collision: "<<name<<'\n';return 1;}
    auto *entry=Function::Create(FunctionType::get(PointerType::get(context,0),
        {Type::getInt32Ty(context)},false),GlobalValue::ExternalLinkage,name,*module);
    entry->setDSOLocal(true);entry->addFnAttr(Attribute::NoInline);
    entry->addFnAttr(Attribute::NoUnwind);entry->addFnAttr(Attribute::NoRedZone);
    auto *file=source->getFile();auto *u32=debug.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);
    auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({
        debug.createPointerType(sourceType,64),u32}));
    auto *scope=debug.createFunction(file,name,name,file,source->getLine(),signature,
        source->getLine(),DINode::FlagPrototyped,DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized);
    auto *units=module->getNamedMetadata("llvm.dbg.cu");
    if(!units || !units->getNumOperands()){errs()<<"missing native compile unit\n";return 1;}
    scope->replaceUnit(cast<DICompileUnit>(units->getOperand(0)));entry->setSubprogram(scope);
    auto *location=DILocation::get(context,source->getLine(),0,scope);
    auto *parameter=debug.createParameterVariable(scope,"cpu",1,file,source->getLine(),u32,true);
    auto *start=BasicBlock::Create(context,"entry",entry);
    auto *selected=BasicBlock::Create(context,"selected",entry);
    auto *invalid=BasicBlock::Create(context,"invalid",entry);
    IRBuilder<> builder(start);builder.SetCurrentDebugLocation(location);
    auto *cpu=builder.CreateFreeze(entry->getArg(0),"cpu.checked");
    debug.insertDbgValueIntrinsic(cpu,parameter,debug.createExpression(),location,start);
    auto *valid=builder.CreateAnd(builder.CreateICmpULT(cpu,builder.getInt32(array->getNumElements())),
        builder.CreateICmpULT(cpu,builder.CreateLoad(builder.getInt32Ty(),count)));
    builder.CreateCondBr(valid,selected,invalid);
    builder.SetInsertPoint(invalid);builder.CreateRet(ConstantPointerNull::get(builder.getPtrTy()));
    builder.SetInsertPoint(selected);
    auto *delta=builder.CreateLoad(builder.getInt64Ty(),builder.CreateInBoundsGEP(array,offsets,
        {builder.getInt32(0),builder.CreateZExt(cpu,builder.getInt64Ty())}));
    // CPU instances are separate allocations; an inbounds GEP from the
    // template would assert a false LLVM allocation relationship.
    builder.CreateRet(builder.CreateGEP(builder.getInt8Ty(),global,delta));
    appendToCompilerUsed(*module,{entry});
    fragment<<"NATIVE_FUNCTION("<<name<<", "<<name<<", KF_RET_NULL)\n";
    row["status"]="exported";row["native_symbol"]=name;row["type"]=type;
    row["bytes"]=record->size;rows.push_back(std::move(row));++exported;
  }
  debug.finalize();if(verifyModule(*module,&errs()))return 1;
  std::error_code ec;raw_fd_ostream output(argv[3],ec);if(ec)return 1;
  WriteBitcodeToFile(*module,output);
  outs()<<json::Value(json::Object{{"exported",exported},{"entries",std::move(rows)}})<<'\n';
}
