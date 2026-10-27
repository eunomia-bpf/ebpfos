// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "checked_prototypes.h"
#include "encoded_references.h"

// Resolve the complete source class before changing any operand. The planner
// and consumer share these facts, including trace probes and callback values.
struct CheckedIndirectSites {
  struct Call {CallInst *instruction;unsigned prototype;};
  struct Reference {Use *use;Function *target;unsigned prototype;};
  SmallVector<Call,32> calls;
  std::map<CallInst *,SmallVector<unsigned,2>> unionPrototypes;
  SmallVector<Reference,32> references;
  SmallVector<EncodedFunctionReference,8> encodedReferences;
  explicit CheckedIndirectSites(Analysis &source) {
    CheckedCallPrototypes prototypes(source);
    for(auto &f:source.m)for(auto &i:instructions(f)) {
      if(auto *call=dyn_cast<CallInst>(&i);call && !call->isInlineAsm() && !function(call->getCalledOperand()) &&
          !ebpfos::cpuSelectionSource(*call) && !ebpfos::stockScalarHelperRead(*call))
      {
        unsigned prototype=prototypes.get(call);calls.push_back({call,prototype});
        if(!prototype) {
          auto alternatives=prototypes.values.unionAlternatives(call);
          if(!alternatives.empty())unionPrototypes.emplace(call,std::move(alternatives));
        }
      }
      for(auto &operand:i.operands())if(auto *target=function(operand);target && !target->isIntrinsic()) {
        if(!ebpfos::functionReferenceDataOperand(operand))continue;
        references.push_back({&operand,target,source.prototype(target)});
      }
      for(auto &operand:i.operands())if(auto reference=EncodedFunctionReference::get(operand))
        encodedReferences.push_back(std::move(*reference));
    }
  }
};

// Emit provider requests from the ordinary compiler, without granting any
// binding or altering source IR. P consumes them in the original native unit;
// the normal importer still requires the real image, registration and types.
struct CheckedIndirectRequests:PassInfoMixin<CheckedIndirectRequests> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    if(ebpfos::scope::usesCallx(module))return PreservedAnalyses::all();
    const char *path=std::getenv("EBPFOS_CHECKED_REQUESTS_OUT"),
      *sourcePath=std::getenv("EBPFOS_STATIC_CALL_BTF");
    if(!path || !sourcePath)report_fatal_error("checked requests need an output path and source BTF");
    Analysis source(module,sourcePath,false);CheckedIndirectSites sites(source);
    ebpfos::ImageTypes types(sourcePath,module.getDataLayout());
    Module native("checked_dispatch_requests",module.getContext());
    native.setDataLayout(module.getDataLayout());native.setTargetTriple(module.getTargetTriple());
    json::Object requests;
    {
      ebpfos::CheckedDispatch dispatch(native,types,true);
      for(auto &[call,prototype]:sites.calls)
        if(prototype) {
          unsigned mask=ebpfos::CheckedDispatch::literalNullMask(*call,true);
          if(ebpfos::CheckedDispatch::canReplace(*call,true,mask))dispatch.entry(call->getFunctionType(),prototype,mask);
        }
      for(auto &[call,prototypes]:sites.unionPrototypes)
        if(ebpfos::CheckedDispatch::canReplace(*call,true))for(unsigned prototype:prototypes)
          dispatch.entry(call->getFunctionType(),prototype);
      for(auto &[use,target,prototype]:sites.references)if(prototype)dispatch.reference(*target,prototype);
      for(auto &reference:sites.encodedReferences)for(auto *target:reference.targets)
        if(unsigned prototype=source.prototype(target))dispatch.reference(*target,prototype);
      requests=dispatch.requests();
    }
    std::error_code error;raw_fd_ostream output(path,error);
    if(error)report_fatal_error("cannot write checked requests");
    output<<formatv("{0:2}\n",json::Value(std::move(requests)));output.close();
    if(output.has_error())report_fatal_error("cannot finish checked requests");
    return PreservedAnalyses::all();
  }
};
