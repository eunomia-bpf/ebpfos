// SPDX-License-Identifier: GPL-2.0-only
#include "pass.cpp"
#include "llvm/IR/Verifier.h"
#include <fstream>
int main(int argc,char **argv) {
 if(argc!=2)return 2;
 auto *types=btf__new_empty();if(!types || libbpf_get_error(types))return 2;
 int word=btf__add_int(types,"unsigned long",8,0),pointer=btf__add_ptr(types,0);
 int prototype=btf__add_func_proto(types,0);
 auto record=[&](const char *name) {
  int id=btf__add_struct(types,name,8);
  if(id<0 || btf__add_field(types,"value",pointer,0,0)<0)return -1;return id;
 };
 int erased=record("erased"),other=record("other");
 if(word<0 || pointer<0 || prototype<0 || erased<0 || other<0)return 2;
 __u32 bytes=0;auto *raw=btf__raw_data(types,&bytes);if(!raw)return 2;
 std::ofstream file(argv[1],std::ios::binary);file.write(static_cast<const char *>(raw),bytes);file.close();btf__free(types);if(!file)return 2;
 LLVMContext context;Module module("erased-producer-controls",context);
 module.setTargetTriple("x86_64-linux-gnu");module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
 IRBuilder<> build(context);auto *signature=FunctionType::get(build.getVoidTy(),false);
 auto target=[&](const char *name) {
  auto*f=Function::Create(signature,GlobalValue::InternalLinkage,name,module);
  build.SetInsertPoint(BasicBlock::Create(context,"entry",f));build.CreateRetVoid();return f;
 };
 auto *first=target("first"),*second=target("second");
 auto *layout=StructType::get(context,ArrayRef<Type *>{build.getPtrTy()});
 auto global=[&](const char *name,Constant *value,bool constant=false) {
  return new GlobalVariable(module,layout,constant,GlobalValue::InternalLinkage,ConstantStruct::get(layout,{value}),name);
 };
 auto *source=global("source",first),*destination=global("destination",second);
 auto *different=global("different",second),*immutable=global("immutable",first,true);
 auto *owner=Function::Create(signature,GlobalValue::ExternalLinkage,"owner",module);
 build.SetInsertPoint(BasicBlock::Create(context,"entry",owner));
 auto *copy=build.CreateMemCpy(destination,Align(8),source,Align(8),8);
 auto *loaded=build.CreateLoad(build.getPtrTy(),destination);loaded->setVolatile(true);
 auto *call=build.CreateCall(signature,loaded);
 auto *fixed=build.CreateLoad(build.getPtrTy(),immutable);auto *fixedCall=build.CreateCall(signature,fixed);
 auto *ret=build.CreateRetVoid();
 Analysis analysis(module,argv[1],false);
 analysis.prototypes[first]=analysis.prototypes[second]=prototype;
 for(auto *g:{source,destination,immutable}){analysis.sourceStorage[g]={unsigned(erased),0};analysis.indexObject(g,erased,0);}
 analysis.sourceStorage[different]={unsigned(other),0};analysis.indexObject(different,other,0);
 analysis.flows.clear();IndirectAnalysis effects(analysis);effects.discover();
 IndirectAnalysis::Field slot{unsigned(erased),0};
 if(!effects.fields.count(slot)){errs()<<"erased producer field omitted\n";return 1;}
 auto &values=effects.fields.at(slot);
 if(values.prototype || !values.targets.count(first) || !values.unknown.count("missing_btf_prototype") ||
    !effects.transfers.count(cast<MemTransferInst>(copy)))return 1;
 auto site=llvm::find_if(effects.sites,[&](auto&s){return s.call==call;});
 auto fixedSite=llvm::find_if(effects.sites,[&](auto&s){return s.call==fixedCall;});
 if(site==effects.sites.end() || site->closed || site->fields!=std::set<IndirectAnalysis::Field>{slot} ||
    !site->values.targets.count(first) || !site->unknown.count("missing_btf_prototype") ||
    fixedSite==effects.sites.end() || !fixedSite->closed || fixedSite->values.targets!=std::set<Function *>{first})return 1;
 IndirectAnalysis::Slots slots;
 if(!effects.copiedSlots(erased,0,0,8,slots) || slots[0]!=std::set<IndirectAnalysis::Field>{slot})return 1;
 slots.clear();if(effects.copiedSlots(erased,0,0,4,slots))return 1;
 build.SetInsertPoint(ret);
 auto *otherCopy=build.CreateMemCpy(destination,Align(8),different,Align(8),8);
 if(effects.transferEffects(cast<MemTransferInst>(otherCopy)))return 1;
 auto *clear=build.CreateMemSet(destination,build.getInt8(0),8,Align(8));
 if(!effects.clearEffects(cast<MemSetInst>(clear)))return 1;
 json::Object write;
 if(!effects.publishUnknownWrite({slot},ret,write) || !values.unknown.count("unresolved_field_write"))return 1;
 // Ordinary source flow and the nominal ledger can expose different
 // positive seeds. A partial field summary cannot erase the former.
 effects.effects[{slot,nullptr}].targets={first};
 Flow retained;
 if(!effects.loadFlow(loaded,retained,nullptr,nullptr,false) ||
    retained.targets!=std::set<Function *>{first,second})return 1;
 if(verifyModule(module,&errs()))return 1;
 outs()<<"Erased producers, same-field copies, missing prototypes, constant values, partial/different copies, clears and unknown writes: 9 controls pass\n";
}
