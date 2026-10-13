// SPDX-License-Identifier: GPL-2.0-only
// A CPU-instance destination is a source object, never a constant value.
#include "pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <fstream>
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);if(!module)return 2;
  ebpfos::BTF image(argv[2]);if(!image.data)return 2;
  IRBuilder<> builder(context);
  auto *target=module->getFunction("target_add");
  auto *key=module->getNamedGlobal("__SCK__same");
  if(!target || !key)return 2;
  auto funcs=image.find(BTF_KIND_FUNC,"target_add");if(funcs.size()!=1)return 2;
  int word=btf__add_int(image.data,"cpu_destination_word",8,0);
  int code=btf__add_ptr(image.data,image.type(funcs.front())->type);
  int record=btf__add_struct(image.data,"cpu_destination_record",16);
  if(word<0 || code<0 || record<0 ||
     btf__add_field(image.data,"callback",code,0,0)<0 ||
     btf__add_field(image.data,"data",word,64,0)<0)return 2;
  auto *physical=StructType::get(builder.getPtrTy(),builder.getInt64Ty());
  auto *object=new GlobalVariable(*module,physical,false,GlobalValue::InternalLinkage,
    ConstantAggregateZero::get(physical),"cpu_destination_object");
  object->setSection(".data..percpu");
  auto *offset=new GlobalVariable(*module,builder.getInt64Ty(),false,GlobalValue::InternalLinkage,
    builder.getInt64(0),"this_cpu_off");offset->setSection(".data..percpu");
  int variable=btf__add_var(image.data,object->getName().str().c_str(),BTF_VAR_STATIC,record);
  auto keyVariables=image.find(BTF_KIND_VAR,key->getName());if(keyVariables.size()!=1)return 2;
  if(variable<0 || btf__add_datasec(image.data,".data..percpu",32)<0 ||
     btf__add_datasec_var_info(image.data,variable,0,16)<0 ||
     btf__add_datasec_var_info(image.data,keyVariables.front(),16,16)<0)return 2;
  std::string path=std::string(argv[2])+".cpu-destinations.btf";unsigned size=0;
  auto *bytes=btf__raw_data(image.data,&size);if(!bytes)return 2;
  std::ofstream file(path,std::ios::binary);file.write(static_cast<const char *>(bytes),size);file.close();
  auto *writer=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getInt64Ty()},false),
    GlobalValue::ExternalLinkage,"cpu_destination_writer",*module);
  builder.SetInsertPoint(BasicBlock::Create(context,"entry",writer));
  auto *assembly=InlineAsm::get(FunctionType::get(builder.getInt64Ty(),{builder.getPtrTy()},false),
    "movq %gs:$1, $0","=r,*m,~{dirflag},~{fpsr},~{flags}",false);
  auto *selected=builder.CreateCall(assembly,{offset});
  selected->addParamAttr(0,Attribute::get(context,Attribute::ElementType,builder.getInt64Ty()));
  auto *address=builder.CreateIntToPtr(builder.CreateAdd(selected,
    ConstantExpr::getPtrToInt(object,builder.getInt64Ty())),builder.getPtrTy());
  auto at=[&](int64_t displacement){return builder.CreateGEP(builder.getInt8Ty(),address,builder.getInt64(displacement));};
  struct Case {const char *name;Instruction *write;bool excluded;};
  SmallVector<Case,8> cases;
  cases.push_back({"callback",builder.CreateStore(target,at(0)),true});
  cases.push_back({"data",builder.CreateStore(builder.getInt32(7),at(12)),true});
  cases.push_back({"atomic",builder.CreateAtomicRMW(AtomicRMWInst::Xchg,at(0),target,
    MaybeAlign(8),AtomicOrdering::SequentiallyConsistent),true});
  cases.push_back({"crossing",builder.CreateStore(target,at(12)),false});
  cases.push_back({"negative",builder.CreateStore(target,at(-4)),false});
  auto *arbitrary=builder.CreateIntToPtr(builder.CreateAdd(writer->getArg(0),
    ConstantExpr::getPtrToInt(object,builder.getInt64Ty())),builder.getPtrTy());
  cases.push_back({"unknown-selector",builder.CreateStore(target,arbitrary),false});
  auto *keyAddress=builder.CreateIntToPtr(builder.CreateAdd(selected,
    ConstantExpr::getPtrToInt(key,builder.getInt64Ty())),builder.getPtrTy());
  cases.push_back({"non-percpu-key",builder.CreateStore(target,keyAddress),false});
  auto *keyTarget=builder.CreateStore(target,keyAddress);
  auto *keyMetadata=builder.CreateStore(builder.getInt64(7),builder.CreateGEP(
    builder.getInt8Ty(),keyAddress,builder.getInt64(8)));
  builder.CreateRetVoid();
  Analysis source(*module,path.c_str(),false);
  Binding binding;binding.key=key;source.bindings.emplace(key,std::move(binding));
  for(auto test:cases) {
    auto &result=source.bindings.at(key);result.targets.clear();result.unknown.clear();result.null=false;
    source.bindingMemoryWrite(*test.write,nullptr);
    bool excluded=result.targets.empty() && result.unknown.empty() && !result.null;
    if(excluded!=test.excluded){errs()<<test.name<<": unexpected key effect\n";return 1;}
    if(!test.excluded && result.unknown.empty())return 1;
  }
  // A CPU-selected key is still a key: its function cell is a producer,
  // whereas a contained write to its metadata is disjoint from that cell.
  key->setSection(".data..percpu");
  auto &result=source.bindings.at(key);result.targets.clear();result.unknown.clear();result.null=false;
  source.bindingMemoryWrite(*keyTarget,nullptr);
  if(result.targets!=std::set<Function *>{target} || !result.unknown.empty())return 1;
  result.targets.clear();source.bindingMemoryWrite(*keyMetadata,nullptr);
  if(!result.targets.empty() || !result.unknown.empty())return 1;
  // Losing the actual source object's storage contract restores uncertainty.
  object->setSection(".data");
  result.targets.clear();result.unknown.clear();
  source.bindingMemoryWrite(*cases.front().write,nullptr);
  if(result.targets.empty() || result.unknown.empty() || verifyModule(*module,&errs()))return 1;
  outs()<<"CPU key destinations: 3 contained exclusions, 4 unresolved destinations, selected key target/metadata, lost-storage refusal: pass\n";
}
