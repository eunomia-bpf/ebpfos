// SPDX-License-Identifier: GPL-2.0-only
// Unknown wide call prototypes stay unchanged, without reading VOID as a
// FUNC_PROTO or emitting an unchecked scalar dispatcher.
#include "../static_calls/pass.cpp"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include <fstream>
int main(int argc,char **argv) {
  if(argc==3 || (argc==4 && StringRef(argv[2])=="reference-boundaries")) {
    if(StringRef(argv[2])=="reference-boundaries") {
      LLVMContext c;Module module("reference-operand-boundaries",c);
      module.setTargetTriple("x86_64-unknown-linux-gnu");
      module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
      auto *ptr=PointerType::getUnqual(c);auto *word=Type::getInt64Ty(c);
      auto *target=Function::Create(FunctionType::get(word,false),GlobalValue::ExternalLinkage,"original",module);
      target->setDSOLocal(true);
      auto *getter=Function::Create(FunctionType::get(word,false),GlobalValue::ExternalLinkage,"getter",module);
      auto *consumer=Function::Create(FunctionType::get(Type::getVoidTy(c),{ptr},false),GlobalValue::ExternalLinkage,"consume",module);
      auto *f=Function::Create(FunctionType::get(Type::getVoidTy(c),{ptr},false),GlobalValue::ExternalLinkage,"cases",module);
      IRBuilder<> b(BasicBlock::Create(c,"entry",f));
      auto *stored=b.CreateStore(target,f->getArg(0));
      auto *assembly=InlineAsm::get(consumer->getFunctionType(),"# $0","i",true);
      auto *immediate=b.CreateCall(assembly,{target});
      OperandBundleDef metadata("source.control",SmallVector<Value *,1>{b.getInt32(1)});
      auto *bundledArgument=b.CreateCall(consumer,{target},{metadata});
      OperandBundleDef address("source.control",SmallVector<Value *,1>{target});
      auto *bundledControl=b.CreateCall(consumer,{ConstantPointerNull::get(ptr)},{address});
      auto *direct=b.CreateCall(target);b.CreateRetVoid();
      SmallVector<Use *,4> excluded{&immediate->getArgOperandUse(0),
        &bundledArgument->getArgOperandUse(0),&bundledControl->getOperandUse(bundledControl->getBundleOperandsStartIndex()),
        &direct->getCalledOperandUse()};
      if(verifyModule(module,&errs()))return 1;
      Analysis source(module,argv[1],false);CheckedIndirectSites sites(source);
      unsigned discovered=0,rewritten=0;
      for(auto *use:excluded) {
        for(auto &site:sites.references)discovered+=site.use==use;
        rewritten+=bool(ebpfos::CheckedDispatch::replaceReference(*use,*getter));
      }
      bool ordinary=bool(ebpfos::CheckedDispatch::replaceReference(stored->getOperandUse(0),*getter));
      bool valid=!verifyModule(module,&errs());
      outs()<<"boundary_controls="<<excluded.size()<<" discovered="<<discovered
        <<" rewritten="<<rewritten<<" ordinary_rewritten="<<ordinary<<" llvm_valid="<<valid<<'\n';
      if(argc==4) {
        // Isolate the actual assembler constraint from bundle/control tests.
        // Retain the assembly operand produced by the real replacement helper.
        bundledArgument->eraseFromParent();bundledControl->eraseFromParent();direct->eraseFromParent();
        std::error_code error;raw_fd_ostream out(argv[3],error);if(error)return 2;
        WriteBitcodeToFile(module,out);
      }
      return discovered || rewritten || !ordinary || !valid;
    } else if(StringRef(argv[2])=="effect-flags") {
      StringRef name="__ebpfos_checked_destructive_status_p1";
      for(auto flags:{"KF_DESTRUCTIVE","0 | KF_DESTRUCTIVE","KF_DESTRUCTIVE | KF_RET_NULL"})
        if(!checkedEntryFlags(name,flags))return 1;
      for(auto flags:{"0","KF_RET_NULL","KF_DESTRUCTIVE | KF_ACQUIRE","KF_DESTRUCTIVE | KF_RELEASE",
                      "KF_DESTRUCTIVE | KF_SLEEPABLE","KF_DESTRUCTIVE | KF_RCU","UNKNOWN"})
        if(checkedEntryFlags(name,flags))return 1;
      outs()<<"destructive_registration_controls=10\n";
    } else if(StringRef(argv[2])=="source-bindings")ebpfos::native_set::read(argv[1]);
    else if(StringRef(argv[2])=="checked-bindings") {
      auto list=checkedRegistrations(argv[1]);
      json::Object bindings;
      for(auto &[source,native]:list.sources)bindings[source]=native;
      outs()<<json::Value(json::Object{{"entries",int64_t(list.entries.size())},
        {"sources",int64_t(list.sources.size())},{"contracts",int64_t(list.contracts.size())},
        {"directives",int64_t(list.directives.size())},{"bindings",std::move(bindings)}})<<'\n';
    } else return 2;
    return 0;
  }
  if(argc!=4)return 2;
  LLVMContext c;Module module("unknown-wide-prototypes",c);
  module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  auto *pointer=PointerType::getUnqual(c);SmallVector<CallInst *> sites;
  for(unsigned shape=0;shape<2;++shape) {
    auto *f=Function::Create(FunctionType::get(Type::getVoidTy(c),{pointer},false),
      GlobalValue::ExternalLinkage,"untyped_"+std::to_string(shape),module);
    SmallVector<Type *> parameters(5,shape ? (Type *)pointer : Type::getInt64Ty(c));
    SmallVector<Value *> arguments;for(auto *p:parameters)arguments.push_back(Constant::getNullValue(p));
    IRBuilder<> b(BasicBlock::Create(c,"entry",f));
    sites.push_back(b.CreateCall(FunctionType::get(Type::getVoidTy(c),parameters,false),f->getArg(0),arguments));
    b.CreateRetVoid();
  }
  auto bytes=[&] {
    std::string bytes;raw_string_ostream out(bytes);WriteBitcodeToFile(module,out);return bytes;
  };
  {
    Analysis schema(module,argv[1],false);unsigned prototype=0;
    for(unsigned id:schema.btf.find(BTF_KIND_FUNC_PROTO,"")) {
      auto *type=schema.btf.type(id);
      if(btf_vlen(type) && btf_params(type)[0].type && !schema.btf.storageDeclTags.count(id)) {prototype=id;break;}
    }
    if(!prototype)return 1;
    auto *type=schema.btf.type(prototype);unsigned result=type->type;
    SmallVector<struct btf_param,8> parameters(btf_params(type),btf_params(type)+btf_vlen(type));
    SmallVector<std::string,8> names;
    for(auto parameter:parameters)names.push_back(btf__name_by_offset(schema.btf.data,parameter.name_off));
    auto clone=[&](bool contract) {
      int id=btf__add_func_proto(schema.btf.data,result);if(id<1)return unsigned(0);
      for(unsigned i=0;i<parameters.size();++i) {
        auto name=contract && !i ? names[i]+"__sz" : names[i];
        if(btf__add_func_param(schema.btf.data,name.c_str(),parameters[i].type))return unsigned(0);
      }
      return unsigned(id);
    };
    unsigned plain=clone(false),contract=clone(true);if(!plain || !contract)return 1;
    std::set<std::pair<unsigned,unsigned>> seen;
    if(!schema.btf.sameGraph(prototype,contract,seen) ||
       !CheckedPrototypeValues::samePrototype(schema,prototype,plain) ||
       CheckedPrototypeValues::samePrototype(schema,prototype,contract) ||
       CheckedPrototypeValues::samePrototype(schema,prototype,0))return 1;
  }
  auto before=bytes();ModuleAnalysisManager analyses;RegisteredCheckedIndirectLower automatic;
  unsetenv("EBPFOS_NATIVE_SET");
  if(!automatic.run(module,analyses).areAllPreserved() || bytes()!=before)return 1;
  // The no-export path must not read BTF or even create debug metadata.
  std::string empty=std::string(argv[3])+".no-checked-entries";
  for(auto declarations:{"", "NATIVE_FUNCTION(unrelated, unrelated, 0)\n",
      "NATIVE_FUNCTION(other_source, __ebpfos_checked_p1, 0)\n",
      "NATIVE_FUNCTION(unrelated, original, 0)\nNATIVE_FUNCTION(unrelated, adapter, 0)\n"}) {
    {std::ofstream out(empty);out<<declarations;}
    setenv("EBPFOS_NATIVE_SET",empty.c_str(),1);
    setenv("EBPFOS_STATIC_CALL_BTF","not-read",1);setenv("EBPFOS_TYPE_BTF","not-read",1);
    if(!automatic.run(module,analyses).areAllPreserved() || bytes()!=before)return 1;
  }
  // Explicit request output works without an image or any checked entry;
  // these unknown source shapes must not become guessed provider requests.
  setenv("EBPFOS_STATIC_CALL_BTF",argv[1],1);
  std::string requestPath=std::string(argv[3])+".requests.json";
  setenv("EBPFOS_CHECKED_REQUESTS_OUT",requestPath.c_str(),1);
  if(!automatic.run(module,analyses).areAllPreserved() || bytes()!=before)return 1;
  auto requestFile=MemoryBuffer::getFile(requestPath);if(!requestFile)return 1;
  auto parsed=json::parse((*requestFile)->getBuffer());if(!parsed || !parsed->getAsObject())return 1;
  auto *requests=parsed->getAsObject();
  if(!requests->getArray("dispatch") || !requests->getArray("dispatch")->empty() ||
     !requests->getArray("references") || !requests->getArray("references")->empty() ||
     requests->getBoolean("checked_status")!=true)return 1;
  unsetenv("EBPFOS_CHECKED_REQUESTS_OUT");
  CheckedIndirectLower pass;auto report=pass.lower(module,argv[1],argv[2],argv[3]);
  if(report.getInteger("advanced_calls")!=0 || report.getInteger("advanced_addresses")!=0 || verifyModule(module,&errs()))return 1;
  for(auto *call:sites)if(call->getCalledOperand()!=call->getFunction()->getArg(0))return 1;
  outs()<<"unknown_wide_shapes=2 unchanged=2 automatic_noops=5 request_noops=1 byte_identical=1 llvm_valid=1 equivalent_source_graphs=1 contract_conflicts_refused=1 missing_prototypes_refused=1\n";
}
