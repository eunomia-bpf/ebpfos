// SPDX-License-Identifier: GPL-2.0-only
// Scoped PoC: borrow source IR/BTF; emit only new native entries, never a copy
// of the whole source module. Unselected source bodies remain lazy.
#include "../static_calls/pass.cpp"
#include "checked_dispatch.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/Signals.h"
#include <fstream>
int main(int argc,char **argv) {
  sys::PrintStackTraceOnErrorSignal(argv[0]);
  if(argc!=5 && argc!=6 && argc!=7 && argc!=8)return 2;
  bool destructive=argc==6 && StringRef(argv[5])=="destructive";
  bool status=destructive || (argc==6 && StringRef(argv[5])=="status");if(argc==6 && !status)return 2;
  LLVMContext context;SMDiagnostic error;
  auto module=getLazyIRFileModule(argv[1],error,context,true);if(!module)return 2;
  if(auto e=module->materializeMetadata()){errs()<<toString(std::move(e));return 2;}
  std::ifstream names(argv[3]);if(!names)return 2;
  std::vector<std::string> group;std::set<std::string> unique;std::string name;
  while(std::getline(names,name)) {
    if(name.empty() || !unique.insert(name).second)return 2;
    auto *f=module->getFunction(name);if(!f){errs()<<"missing scoped function: "<<name<<'\n';return 2;}
    if(auto e=f->materialize()){errs()<<toString(std::move(e));return 2;}group.push_back(name);
  }
  if(argc==8) {
    if(StringRef(argv[7])!="pipeline")return 2;
    std::string reportPath=std::string(argv[4])+".pipeline.json";
    setenv("EBPFOS_STATIC_CALL_BTF",argv[2],1);
    setenv("EBPFOS_TYPE_BTF",argv[5],1);
    setenv("EBPFOS_NATIVE_SET",argv[6],1);
    setenv("EBPFOS_CHECKED_INDIRECT_OUT",reportPath.c_str(),1);
    PassBuilder builder;llvmGetPassPluginInfo().RegisterPassBuilderCallbacks(builder);
    ModuleAnalysisManager analyses;builder.registerModuleAnalyses(analyses);
    ModulePassManager passes;
    if(auto error=builder.parsePassPipeline(passes,"ebpfos-indirect-lower,verify")) {
      errs()<<toString(std::move(error));return 2;
    }
    passes.run(*module,analyses);
    for(auto &name:group)if(verifyFunction(*module->getFunction(name),&errs()))return 1;
    auto buffer=MemoryBuffer::getFile(reportPath);
    if(!buffer) {outs()<<"{\"registered_entries_absent\":true}\n";return 0;}
    outs()<<(*buffer)->getBuffer();return 0;
  }
  if(argc==7) {
    CheckedIndirectLower pass;auto report=pass.lower(*module,argv[2],argv[5],argv[6]);
    for(auto &name:group)if(verifyFunction(*module->getFunction(name),&errs()))return 1;
    report["group_size"]=int64_t(group.size());report["registered"]=false;
    outs()<<formatv("{0:2}\n",json::Value(std::move(report)));return 0;
  }
  Module native("checked_dispatch",context);native.setTargetTriple(module->getTargetTriple());
  native.setDataLayout(module->getDataLayout());
  ebpfos::ImageTypes types(argv[2],module->getDataLayout());
  json::Array rows,references;unsigned changed=0,refused=0;
  std::ofstream definitions(std::string(argv[4])+".def");if(!definitions)return 2;
  {
    Analysis source(*module,argv[2],false);ebpfos::CheckedDispatch dispatch(native,types,status,0,destructive);
    // Match the production collector: resolve source types before any
    // symbol address is replaced with a typed reference getter.
    CheckedIndirectSites sourceSites(source);std::map<CallInst *,unsigned> sourcePrototypes;
    for(auto &site:sourceSites.calls)sourcePrototypes[site.instruction]=site.prototype;
    for(auto &name:group) {
      auto *f=module->getFunction(name);SmallVector<CallInst *,8> sites;
      for(auto &instruction:instructions(f))for(auto &operand:instruction.operands()) {
        auto *target=function(operand);
        if(!target || target->isIntrinsic())continue;
        if(auto *call=dyn_cast<CallBase>(&instruction);call && &operand==&call->getCalledOperandUse())continue;
        unsigned prototype=source.prototype(target);
        auto *entry=dispatch.reference(*target,prototype);auto row=source.site(&instruction);
        row["symbol"]=target->getName();row["prototype"]=prototype;
        if(entry) {
          auto *import=module->getFunction(entry->getName());
          if(!import)import=Function::Create(entry->getFunctionType(),GlobalValue::ExternalLinkage,entry->getName(),*module);
          import->setSection(".ksyms");
          if(ebpfos::CheckedDispatch::replaceReference(operand,*import)) {
            row["entry"]=entry->getName();row["status"]="typed_reference_emitted";
          } else row["status"]="refused";
        } else row["status"]="refused";
        references.push_back(std::move(row));
      }
      for(auto &instruction:instructions(f))if(auto *call=dyn_cast<CallInst>(&instruction))
        if(!call->isInlineAsm() && !function(call->getCalledOperand()) &&
           !ebpfos::cpuSelectionSource(*call) && !ebpfos::stockScalarHelperRead(*call))sites.push_back(call);
      // Resolve every source signature before changing operands/instructions.
      SmallVector<unsigned,8> prototypes;for(auto *call:sites)prototypes.push_back(sourcePrototypes.at(call));
      for(unsigned i=0;i<sites.size();++i) {
        auto *old=sites[i];auto row=source.site(old);unsigned proto=prototypes[i];row["prototype"]=proto;
        if(status && !proto)if(auto found=sourceSites.unionPrototypes.find(old);found!=sourceSites.unionPrototypes.end()) {
          SmallVector<Function *,2> imports;json::Array choices,names;
          for(unsigned alternative:found->second) {
            auto *entry=dispatch.entry(old->getFunctionType(),alternative);
            if(!entry){imports.clear();break;}
            auto *import=module->getFunction(entry->getName());
            if(!import)import=Function::Create(entry->getFunctionType(),GlobalValue::ExternalLinkage,entry->getName(),*module);
            import->setSection(".ksyms");imports.push_back(import);choices.push_back(alternative);names.push_back(entry->getName());
          }
          auto *abort=module->getFunction("bpf_throw");
          if(!abort)abort=Function::Create(FunctionType::get(Type::getVoidTy(context),{Type::getInt64Ty(context)},false),
            GlobalValue::ExternalLinkage,"bpf_throw",*module);
          if(!abort->isDeclaration())abort->deleteBody();abort->setSection(".ksyms");
          if(!imports.empty() && ebpfos::CheckedDispatch::replaceAlternatives(*old,imports,abort)) {
            row["status"]="typed_union_dispatch_emitted";row["prototypes"]=std::move(choices);
            row["entries"]=std::move(names);++changed;
          } else {row["status"]="refused";++refused;}
          rows.push_back(std::move(row));continue;
        }
        unsigned mask=ebpfos::CheckedDispatch::literalNullMask(*old,status);
        Function *entry=proto && ebpfos::CheckedDispatch::canReplace(*old,status,mask) ?
          dispatch.entry(old->getFunctionType(),proto,mask) : nullptr;
        if(entry && old->getCallingConv()==CallingConv::C && !old->hasOperandBundles() && !old->isMustTailCall()) {
          auto *import=module->getFunction(entry->getName());
          if(!import)import=Function::Create(entry->getFunctionType(),GlobalValue::ExternalLinkage,entry->getName(),*module);
          import->setSection(".ksyms");
          // PoC declaration only. Production uses the native-image importer;
          // this diagnostic neither registers an entry nor claims admission.
          Function *abort=nullptr;
          if(status) {
            abort=module->getFunction("bpf_throw");
            if(!abort)abort=Function::Create(FunctionType::get(Type::getVoidTy(context),{Type::getInt64Ty(context)},false),
              GlobalValue::ExternalLinkage,"bpf_throw",*module);
            if(!abort->isDeclaration())abort->deleteBody();
            abort->setSection(".ksyms");
          }
          if(!ebpfos::CheckedDispatch::replace(*old,*import,abort))return 1;
          row["status"]="typed_dispatch_emitted";row["entry"]=entry->getName();++changed;
        } else {row["status"]="refused";row["reason"]=proto?"unsupported_native_dispatch_abi":"missing_source_call_prototype";++refused;}
        rows.push_back(std::move(row));
      }
    }
    for(auto *entry:dispatch.allEntries())
      definitions<<"NATIVE_FUNCTION("<<entry->getName().str()<<", "<<entry->getName().str()<<", "
        <<dispatch.registrationFlags(*entry)<<")\n";
    for(auto &[name,entry]:dispatch.references)
      definitions<<"NATIVE_FUNCTION("<<entry->getName().str()<<", "<<entry->getName().str()<<", 0)\n";
    std::error_code ec;raw_fd_ostream requests(std::string(argv[4])+".requests.json",ec);
    if(ec)return 1;
    requests<<formatv("{0:2}\n",json::Value(dispatch.requests()));
  }
  for(auto &name:group)if(verifyFunction(*module->getFunction(name),&errs()))return 1;
  if(verifyModule(native,&errs()))return 1;
  std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 1;
  WriteBitcodeToFile(native,output);
  outs()<<formatv("{0:2}\n",json::Value(json::Object{{"group_size",int64_t(group.size())},
    {"advanced",changed},{"refused",refused},{"registered",false},{"admitted",0},
    {"references",std::move(references)},{"calls",std::move(rows)}}));
}
