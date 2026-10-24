// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "native_scalar_record_abi.h"
#include "../debug_linkage.h"
#include "../plan/koperation_emitter.h"

namespace component_link {
// Replace only compiler-owned, two-word result storage. The original logical
// signature and argument debug projections survive; ordinary verification
// checks the body. Publication separately requires the actual JIT result op.
inline bool restoreNativeResult2(llvm::Function &source,ebpfos::ImageTypes &types) {
 using namespace llvm;
 auto &module=*source.getParent();auto &c=module.getContext();
 auto marker=source.getFnAttribute("ebpfos.integer.result");
 if(!marker.isStringAttribute() || marker.getValueAsString()!="{i64;i64;}" ||
    !source.getReturnType()->isVoidTy() || source.isVarArg() || source.arg_empty() ||
    source.arg_size()>6 || !source.use_empty() || source.hasFnAttribute("ebpfos.scalar-tail") ||
    source.hasFnAttribute(Attribute::AllocSize) || source.getCallingConv()!=CallingConv::C ||
    module.getDataLayout().getPointerSizeInBits()!=64)return false;
 auto *output=source.getArg(source.arg_size()-1);
 if(!output->getType()->isPointerTy() || output->getType()->getPointerAddressSpace() ||
    !output->hasNoCaptureAttr() || !output->hasAttribute(Attribute::WriteOnly))return false;
 auto ids=types.image.find(BTF_KIND_FUNC,source.getName());
 if(ids.size()!=1)return false;
 auto *proto=types.image.type(types.image.type(ids[0])->type);
 auto *scope=source.getSubprogram();auto *saved=source.getMetadata("ebpfos.source.value-abi");
 auto *logical=saved && saved->getNumOperands()==1?dyn_cast_or_null<DISubroutineType>(saved->getOperand(0)):nullptr;
 if(!proto || !btf_is_func_proto(proto) || !scope || !scope->getType() ||
    scope->getType()->getTypeArray().size()<2 || !logical ||
    !ebpfos::component_link::nativeResult2Type(types.image.data,proto->type) ||
    logical->getTypeArray().size()!=btf_vlen(proto)+1 ||
    !ebpfos::objectParameterLayout(types,proto->type,dyn_cast_or_null<DIType>(logical->getTypeArray()[0])))return false;
 // Full input layout and register order are checked by entry-abi after this
 // transformation. No body or native callers are changed on a refused draft.
 for(auto &arg:source.args())if(&arg!=output &&
     (arg.hasByValAttr() || arg.hasStructRetAttr() || arg.hasInAllocaAttr() || arg.hasPreallocatedAttr()))return false;
 auto operations=types.image.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_native_result2");
 if(operations.size()!=1)return false;
 auto *op=types.image.type(types.image.type(operations[0])->type);
 if(!op || !btf_is_func_proto(op) || btf_vlen(op)!=2 ||
    !ebpfos::component_link::scalarRecordWordType(types.image.type(types.image.strip(op->type))) ||
    !ebpfos::component_link::scalarRecordWordType(types.image.type(types.image.strip(btf_params(op)[0].type))) ||
    !ebpfos::component_link::scalarRecordWordType(types.image.type(types.image.strip(btf_params(op)[1].type))))return false;
 unsigned bound=koperation_data::descriptorId(module,"native_result2");
 if(bound && bound!=operations[0])return false;
 if(!bound)module.getOrInsertNamedMetadata("ebpfos.koperation.bindings")->addOperand(MDNode::get(c,{
  MDString::get(c,"native_result2"),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(c),operations[0]))}));
 SmallVector<Type *,5> args;SmallVector<AttributeSet,5> attributes;
 for(auto &arg:source.args())if(&arg!=output) {
  args.push_back(arg.getType());attributes.push_back(source.getAttributes().getParamAttrs(arg.getArgNo()));
 }
 auto *entry=Function::Create(FunctionType::get(Type::getInt64Ty(c),args,false),source.getLinkage(),"",&module);
 entry->copyAttributesFrom(&source);entry->takeName(&source);
 entry->setAttributes(AttributeList::get(c,source.getAttributes().getFnAttrs(),{},attributes));
 entry->removeFnAttr("ebpfos.integer.result");entry->addFnAttr("ebpfos.native-result2");
 entry->setMemoryEffects(MemoryEffects::unknown());
 SmallVector<std::pair<unsigned,MDNode *>,8> metadata;source.getAllMetadata(metadata);
 for(auto [kind,node]:metadata)entry->setMetadata(kind,node);
 entry->splice(entry->begin(),&source);
 for(auto &arg:source.args())if(&arg!=output) {
  auto *next=entry->getArg(arg.getArgNo());next->takeName(&arg);arg.replaceAllUsesWith(next);
 }
 IRBuilder<> start(&*entry->getEntryBlock().getFirstInsertionPt());
 auto *storage=start.CreateAlloca(ArrayType::get(start.getInt64Ty(),2),nullptr,"native.result");storage->setAlignment(Align(8));
 output->replaceAllUsesWith(storage);
 DIBuilder debug(module,true);
 auto *revised=MDNode::replaceWithDistinct(scope->clone());ebpfos::rebaseDebugSubprogram(*entry,revised);
 auto physical=scope->getType()->getTypeArray();
 SmallVector<Metadata *,8> signature(physical.begin(),physical.end());
 // Integer-result lowering adds one artificial physical output formal.
 signature.pop_back();signature[0]=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
 revised->replaceType(debug.createSubroutineType(debug.getOrCreateTypeArray(signature)));
 SmallVector<Metadata *,8> retained;
 for(auto *node:revised->getRetainedNodes()) {
  auto *variable=dyn_cast<DILocalVariable>(node);
  if(variable && variable->getArg()==source.arg_size() && variable->getName()=="integer_result" && variable->isArtificial())continue;
  retained.push_back(node);
 }
 revised->replaceRetainedNodes(debug.getOrCreateArray(retained));
 SmallVector<Metadata *,4> annotations(revised->getAnnotations().begin(),revised->getAnnotations().end());
 annotations.push_back(MDTuple::get(c,{MDString::get(c,"btf_decl_tag"),MDString::get(c,"ebpfos:native-result2")}));
 // DISubprogram annotations have no mutator; clone the final scope with the
 // extra calling-convention annotation, retaining its original source unit.
 auto *finalScope=DISubprogram::getDistinct(c,revised->getScope(),revised->getName(),revised->getLinkageName(),
  revised->getFile(),revised->getLine(),revised->getType(),revised->getScopeLine(),revised->getContainingType(),
  revised->getVirtualIndex(),revised->getThisAdjustment(),revised->getFlags(),revised->getSPFlags(),
  revised->getUnit(),revised->getTemplateParams(),revised->getDeclaration(),revised->getRetainedNodes(),
  revised->getThrownTypes(),debug.getOrCreateArray(annotations),revised->getTargetFuncName());
 ebpfos::rebaseDebugSubprogram(*entry,finalScope);
 entry->setMetadata("ebpfos.source.transport-abi",MDNode::get(c,{finalScope->getType()}));
 SmallVector<ReturnInst *,8> returns;
 for(auto &instruction:instructions(entry))if(auto *ret=dyn_cast<ReturnInst>(&instruction))returns.push_back(ret);
 for(auto *ret:returns) {
  IRBuilder<> ir(ret);ir.SetCurrentDebugLocation(ret->getDebugLoc());
  auto *first=ir.CreateAlignedLoad(ir.getInt64Ty(),storage,Align(8));
  auto *second=ir.CreateAlignedLoad(ir.getInt64Ty(),ir.CreateConstGEP1_64(ir.getInt8Ty(),storage,8),Align(8));
  // The unused second operation input forces the first result's arithmetic
  // before the register write, even when instruction scheduling could defer
  // it. Both proof inputs are scalars; the native MOV reads only arg0.
  koperation_data::emitKoperation(ir,operations[0],operations[0],{second,first},64,true);
  ir.CreateRet(first);ret->eraseFromParent();
 }
 debug.finalize();source.setSubprogram(nullptr);source.eraseFromParent();
 LoopAnalysisManager loops;FunctionAnalysisManager functions;CGSCCAnalysisManager cgscc;ModuleAnalysisManager modules;
 PassBuilder passes;passes.registerModuleAnalyses(modules);passes.registerCGSCCAnalyses(cgscc);
 passes.registerFunctionAnalyses(functions);passes.registerLoopAnalyses(loops);
 passes.crossRegisterProxies(loops,functions,cgscc,modules);
 FunctionPassManager cleanup;cleanup.addPass(SROAPass(SROAOptions::ModifyCFG));cleanup.addPass(InstCombinePass());
 cleanup.run(*entry,functions);return true;
}
}
