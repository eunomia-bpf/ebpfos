// SPDX-License-Identifier: GPL-2.0-only
// Experimental compiler for source field-load/call pairs. No default wiring.
#include "../static_calls/pass.cpp"
#include "open_field_calls.h"
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/SourceMgr.h>
#include <fstream>
#include <zlib.h>

static json::Object transform(Module &moduleRef,ImageTypes &types,ImageTypes &target,
                              const char *sourcePath,const std::string &compiledPath,
                              const std::string &nativePath) {
  auto *module=&moduleRef;
  auto &context=module->getContext();
  bool indirect=false;
  for(auto &function:*module)if(!function.isDeclaration())
    for(auto &instruction:instructions(function))if(auto *call=dyn_cast<CallInst>(&instruction))
      indirect|=!call->isInlineAsm() && !::function(call->getCalledOperand()) &&
           !isa<ConstantExpr>(call->getCalledOperand());
  if(!indirect)return json::Object{{"changed_calls",0},{"native_entries",0},{"registered",false},
      {"verifier_scope","C"},{"calls",json::Array()}};
  types.debugIds.clear();types.enclosingIds.clear();target.debugIds.clear();target.enclosingIds.clear();
  Analysis analysis(*module,sourcePath,false);
  DIBuilder declarations(*module);
  auto *declarationFile=declarations.createFile("scope_field_calls","compiler");
  Module native("source_field_calls",context);native.setDataLayout(module->getDataLayout());
  native.setTargetTriple(module->getTargetTriple());
  if(auto *flags=module->getModuleFlagsMetadata())
    for(auto *flag:flags->operands())native.getOrInsertNamedMetadata("llvm.module.flags")->addOperand(flag);
  json::Array rows;unsigned changed=0;
  {
    ebpfos::scope::OpenFieldCalls entries(native,types,target);
    SmallVector<CallInst *,16> calls;
    for(auto &function:*module)if(!function.isDeclaration())
      for(auto &instruction:instructions(function))if(auto *call=dyn_cast<CallInst>(&instruction))
        if(!call->isInlineAsm() && !::function(call->getCalledOperand()) &&
           !isa<ConstantExpr>(call->getCalledOperand()))calls.push_back(call);
    for(auto *call:calls) {
      json::Object row{{"function",call->getFunction()->getName()},{"status","not_eligible"}};
      auto *load=dyn_cast<LoadInst>(call->getCalledOperand());
      std::string reason;
      if(!load || !load->hasOneUse() || load->isAtomic() || load->isVolatile() ||
          load->getParent()!=call->getParent() || !load->comesBefore(call))reason="target_not_one_plain_field_load";
      if(reason.empty() && load->getPointerAddressSpace())reason="owner_address_space";
      if(reason.empty())for(auto *next=load->getNextNode();next!=call;next=next->getNextNode())
        if(!isa<DbgInfoIntrinsic>(next) && (next->mayReadOrWriteMemory() || next->mayHaveSideEffects())) {
          reason="effect_between_target_load_and_call";break;
        }
      if(reason.empty() && (call->arg_size()>4 || call->getCallingConv()!=CallingConv::C ||
          call->hasOperandBundles() || call->isMustTailCall() || call->getFunctionType()->isVarArg()))reason="call_register_abi";
      if(reason.empty())for(unsigned i=0;i<call->arg_size();++i)
        for(auto attribute:{Attribute::ByVal,Attribute::ByRef,Attribute::InAlloca,Attribute::Preallocated,
                           Attribute::StructRet,Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError})
          if(call->paramHasAttr(i,attribute))reason="special_parameter_abi";
      if(reason.empty()) {
        const auto &targets=analysis.flow(load);
        if(targets.unknown.empty() && !targets.targets.empty())reason="closed_source_target_set";
      }
      unsigned prototype=0,record=0;uint64_t offset=0;Value *owner=nullptr;
      if(reason.empty()) {
        auto field=analysis.addressField(load->getPointerOperand(),0,load);
        int64_t displacement=0;
        owner=GetPointerBaseWithConstantOffset(load->getPointerOperand(),displacement,module->getDataLayout());
        if(!owner->getType()->isPointerTy() || owner->getType()->getPointerAddressSpace())reason="owner_address_space";
        else if(!field.first || displacement<0 || field.second!=displacement || analysis.objectType(owner)!=field.first)
          reason="owner_field_type_unresolved";
        else {
          record=field.first;offset=displacement;
          auto *pointer=analysis.btf.type(analysis.btf.strip(analysis.atOffset(record,offset),false));
          prototype=pointer && btf_is_ptr(pointer) ? analysis.btf.strip(pointer->type,false):0;
        }
      }
      auto *entry=reason.empty()?entries.entry(record,offset,prototype,call->getFunctionType(),*call->getFunction()):nullptr;
      if(reason.empty() && !entry)reason=entries.refusal.empty()?"owner_field_or_prototype_abi":entries.refusal;
      if(reason.empty()) {
        auto *import=module->getFunction(entry->getName());
        if(import && (import->getFunctionType()!=entry->getFunctionType() || !import->isDeclaration()))
          reason="conflicting_native_entry";
        else {
          if(!import)import=Function::Create(entry->getFunctionType(),GlobalValue::ExternalLinkage,entry->getName(),*module);
          import->setSection(".ksyms");import->setDSOLocal(false);
          import->setSubprogram(declarations.createFunction(declarationFile,entry->getName(),entry->getName(),
              declarationFile,0,entry->getSubprogram()->getType(),0,DINode::FlagPrototyped,DISubprogram::SPFlagZero));
          IRBuilder<> builder(call);SmallVector<Value *,5> actuals{owner};
          actuals.append(call->arg_begin(),call->arg_end());
          auto *replacement=builder.CreateCall(import,actuals);replacement->setDebugLoc(call->getDebugLoc());
          SmallVector<AttributeSet,5> attributes{AttributeSet()};
          auto abi=[&](AttributeSet original){AttrBuilder result(context);
            for(auto kind:{Attribute::SExt,Attribute::ZExt})if(original.hasAttribute(kind))result.addAttribute(kind);
            return AttributeSet::get(context,result);};
          for(unsigned i=0;i<call->arg_size();++i)attributes.push_back(abi(call->getAttributes().getParamAttrs(i)));
          replacement->setAttributes(AttributeList::get(context,AttributeSet(),abi(call->getAttributes().getRetAttrs()),attributes));
          ebpfos::scope::record(*call->getFunction(),"C");
          call->replaceAllUsesWith(replacement);call->eraseFromParent();load->eraseFromParent();
          row["status"]="candidate_emitted";row["entry"]=entry->getName().str();row["record"]=record;row["offset"]=offset;
          ++changed;
        }
      }
      if(!reason.empty())row["reason"]=reason;
      rows.push_back(std::move(row));
    }
  }
  declarations.finalize();
  if(verifyModule(*module,&errs()) || verifyModule(native,&errs()))report_fatal_error("invalid scope C module");
  json::Array interfaces;
  if(changed) {
    std::error_code errorCode;
    raw_fd_ostream compiled(compiledPath,errorCode);if(errorCode)report_fatal_error("cannot write compiled scope C unit");
    WriteBitcodeToFile(*module,compiled,true);
    raw_fd_ostream exported(nativePath,errorCode);if(errorCode)report_fatal_error("cannot write native scope C unit");
    WriteBitcodeToFile(native,exported,true);
    std::ofstream registry(nativePath+".def");if(!registry)report_fatal_error("cannot write scope C registrations");
    for(auto &function:native)if(!function.isDeclaration()) {
      // The native entry dereferences its owner. Ordinary trusted-argument
      // checking must establish a live owner before entering native code.
      std::string flags=function.getReturnType()->isPointerTy()?"KF_RET_NULL":"0";
      registry<<"SCOPE_FIELD_ENTRY("<<function.getName().str()<<", "<<flags<<")\n";
      interfaces.push_back(json::Object{{"name",function.getName().str()},{"flags",flags},
          {"arguments",function.arg_size()}});
    }
  }
  unsigned definitions=0;for(auto &function:native)definitions+=!function.isDeclaration();
  return json::Object{{"changed_calls",changed},{"native_entries",definitions},
      {"registered",false},{"verifier_scope","C"},{"native_interfaces",std::move(interfaces)},{"calls",std::move(rows)}};
}
static std::unique_ptr<Module> input(const std::string &path,LLVMContext &context) {
  gzFile file=gzopen(path.c_str(),"rb");if(!file)report_fatal_error("cannot read scope C input");
  std::string data;char buffer[65536];int bytes;
  while((bytes=gzread(file,buffer,sizeof(buffer)))>0)data.append(buffer,bytes);
  int status=gzclose(file);if(bytes<0 || status!=Z_OK)report_fatal_error("invalid compressed scope C input");
  SMDiagnostic error;auto memory=MemoryBuffer::getMemBufferCopy(data,path);
  auto module=parseIR(memory->getMemBufferRef(),error,context);
  if(!module){error.print("scope-open-fields",errs());report_fatal_error("invalid scope C input");}
  return module;
}
int main(int argc,char **argv) {
  if(argc==6 && StringRef(argv[1])=="--batch") {
    DataLayout layout("e-m:e-p:64:64-i64:64-i128:128-n8:16:32:64-S128");
    ImageTypes source(argv[2],layout),image(argv[3],layout);
    std::ifstream manifest(argv[4]);std::string line;
    while(std::getline(manifest,line)) {
      StringRef row(line);auto [id,rest]=row.split('\t');auto [name,path]=rest.split('\t');
      if(id.empty() || name.empty() || path.empty())return 3;
      LLVMContext context;auto module=input(path.str(),context);
      auto *function=module->getFunction(name);if(!function || function->isDeclaration())return 5;
      auto stem=std::string(argv[5])+"/"+id.str();
      auto report=transform(*module,source,image,argv[2],stem+".bc",stem+"-native.bc");
      report["id"]=id;report["function"]=name;
      outs()<<json::Value(std::move(report))<<'\n';outs().flush();
    }
    return manifest.eof()?0:8;
  }
  if(argc!=6 && argc!=7){errs()<<"usage: scope-open-fields INPUT.bc SOURCE_BTF OUTPUT.bc NATIVE.bc REPORT.json [IMAGE_BTF]\n"
      <<"or: scope-open-fields --batch SOURCE_BTF IMAGE_BTF MANIFEST.tsv OUTPUT_DIRECTORY\n";return 2;}
  LLVMContext context;auto module=input(argv[1],context);
  ImageTypes source(argv[2],module->getDataLayout()),image(argc==7?argv[6]:argv[2],module->getDataLayout());
  auto report=transform(*module,source,image,argv[2],argv[3],argv[4]);
  json::Array functions;for(auto &function:*module)if(!function.isDeclaration())functions.push_back(function.getName().str());
  report["defined_functions"]=std::move(functions);
  std::error_code error;raw_fd_ostream output(argv[5],error);if(error)return 5;
  output<<json::Value(std::move(report))<<'\n';
}
