// SPDX-License-Identifier: GPL-2.0-only
// One scoped class check on every selected source site, with restored negative
// mutations. No synthetic closure or kernel admission is represented here.
#include "../static_calls/pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <fstream>
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  LLVMContext context;SMDiagnostic error;auto module=getLazyIRFileModule(argv[1],error,context,true);
  if(!module)return 2;
  if(auto e=module->materializeMetadata()){errs()<<toString(std::move(e));return 2;}
  std::ifstream input(argv[3]);std::string name;std::vector<Function *> group;
  while(std::getline(input,name)) {
    auto *f=module->getFunction(name);if(!f)return 2;
    if(auto e=f->materialize()){errs()<<toString(std::move(e));return 2;}group.push_back(f);
  }
  Analysis source(*module,argv[2],false);CheckedCallPrototypes prototypes(source);
  unsigned sites=0,controls=0;json::Array rows;
  for(auto *f:group)for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i)) {
    unsigned proto=prototypes.traceProbe(call);if(!proto)continue;
    ++sites;auto row=source.site(call);row["prototype"]=proto;rows.push_back(std::move(row));
    auto require=[&](bool condition) {++controls;if(!condition)report_fatal_error("trace prototype negative accepted");};
    Value *target=call->getCalledOperand(),*data=call->getArgOperand(0);
    call->setCalledOperand(ConstantPointerNull::get(cast<PointerType>(target->getType())));
    require(!prototypes.traceProbe(call));call->setCalledOperand(target);
    call->setArgOperand(0,ConstantPointerNull::get(cast<PointerType>(data->getType())));
    require(!prototypes.traceProbe(call));call->setArgOperand(0,data);
    auto *dataLoad=cast<LoadInst>(data->stripPointerCastsAndAliases());Value *address=dataLoad->getPointerOperand();
    dataLoad->setOperand(0,cast<LoadInst>(target->stripPointerCastsAndAliases())->getPointerOperand());
    require(!prototypes.traceProbe(call));dataLoad->setOperand(0,address);
    if(call->arg_size()>1) {
      Value *actual=call->getArgOperand(1);call->setArgOperand(1,PoisonValue::get(actual->getType()));
      require(!prototypes.traceProbe(call));call->setArgOperand(1,actual);
    }
    auto &probe=prototypes.iterators.at(f).front();LoadInst *seed=nullptr;
    for(auto &instruction:instructions(f))if(auto *load=dyn_cast<LoadInst>(&instruction)) {
      int64_t at=0;auto *root=GetPointerBaseWithConstantOffset(load->getPointerOperand(),at,module->getDataLayout());
      if(root==probe.object && at==probe.arrayOffset) {seed=load;break;}
    }
    if(!seed)report_fatal_error("trace prototype has no source array load");
    Value *seedAddress=seed->getPointerOperand();
    seed->setOperand(0,ConstantPointerNull::get(cast<PointerType>(seedAddress->getType())));
    require(!prototypes.traceProbe(call));seed->setOperand(0,seedAddress);
    require(prototypes.traceProbe(call)==proto);
  }
  for(auto *f:group)if(verifyFunction(*f,&errs()))return 1;
  outs()<<formatv("{0:2}\n",json::Value(json::Object{{"functions",int64_t(group.size())},
    {"recovered_sites",sites},{"controls",controls},{"sites",std::move(rows)},{"kvm",false}}));
}
