// SPDX-License-Identifier: GPL-2.0-only
// One consuming-cell prototype class; host/LLVM controls only.
#include "../static_calls/pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include <fstream>
int main(int argc,char **argv) {
  if(argc!=2 && argc!=3)return 2;
  bool baseline=argc==3 && StringRef(argv[2])=="baseline";
  auto *raw=btf__new_empty();assert(raw);
  unsigned word=btf__add_int(raw,"unsigned long",8,0);
  unsigned address=btf__add_ptr(raw,0),qualified=btf__add_const(raw,0);
  unsigned otherAddress=btf__add_ptr(raw,qualified);
  auto signature=[&](unsigned input) {
    unsigned p=btf__add_func_proto(raw,word);
    assert(!btf__add_func_param(raw,"buffer",input));
    assert(!btf__add_func_param(raw,"length",word));return p;
  };
  unsigned expected=signature(address),other=signature(otherAddress);
  unsigned callback=btf__add_ptr(raw,expected),otherCallback=btf__add_ptr(raw,other);
  auto slot=[&](const char *name,unsigned type) {
    unsigned id=btf__add_struct(raw,name,16);
    assert(!btf__add_field(raw,"prefix",word,0,0));
    assert(!btf__add_field(raw,"callback",type,64,0));return id;
  };
  unsigned record=slot("callback_cell",callback),otherRecord=slot("other_callback_cell",otherCallback);
  __u32 size=0;auto *data=btf__raw_data(raw,&size);assert(data && size);
  {std::ofstream f(argv[1],std::ios::binary);f.write(static_cast<const char *>(data),size);}
  unsigned checks=0;json::Array rows;
  for(StringRef mode:{"direct","select","phi","global","array","late-store","branch-store",
                       "missing-declaration","short-storage","shifted-cell",
                       "conflicting-stores","volatile-store","existing-proof"}) {
    LLVMContext c;Module module("stored_callback",c);
    module.setTargetTriple("x86_64-unknown-linux-gnu");module.setDataLayout("e-p:64:64");
    module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
    ebpfos::ImageTypes types(argv[1],module.getDataLayout());DIBuilder debug(module);
    auto *file=debug.createFile("stored_callback.c","controls");
    debug.createCompileUnit(dwarf::DW_LANG_C,file,"control",true,"",0);
    ebpfos::DebugTypes descriptions(types,debug,file);
    auto *pointer=PointerType::getUnqual(c);auto *integer=Type::getInt64Ty(c);
    auto *physical=FunctionType::get(integer,{pointer,integer},false);
    auto *f=Function::Create(FunctionType::get(integer,{pointer,pointer,pointer,integer,Type::getInt1Ty(c)},false),
        GlobalValue::ExternalLinkage,"call_"+mode,module);
    auto *scope=debug.createFunction(file,f->getName(),f->getName(),file,1,
      debug.createSubroutineType(debug.getOrCreateTypeArray({descriptions.get(word),
        descriptions.get(address),descriptions.get(address),descriptions.get(address),
        descriptions.get(word),debug.createBasicType("bool",8,dwarf::DW_ATE_boolean)})),
      1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
    f->setSubprogram(scope);auto *entry=BasicBlock::Create(c,"entry",f);
    IRBuilder<> b(entry);auto *location=DILocation::get(c,1,0,scope);b.SetCurrentDebugLocation(location);
    auto *storage=StructType::get(c,{integer,pointer});
    auto declare=[&](unsigned type,bool valid=true) {
      auto *allocation=b.CreateAlloca(valid ? static_cast<Type *>(storage):ArrayType::get(Type::getInt8Ty(c),8));
      if(mode!="missing-declaration")debug.insertDeclare(allocation,
        debug.createAutoVariable(scope,"cell",file,1,descriptions.get(type)),
        debug.createExpression(),location,b.GetInsertBlock());
      return allocation;
    };
    Value *allocation=nullptr;
    if(mode=="global") {
      auto *global=new GlobalVariable(module,storage,false,GlobalValue::InternalLinkage,
          Constant::getNullValue(storage),"callback_storage");
      global->addDebugInfo(debug.createGlobalVariableExpression(file,"callback_storage",
          "callback_storage",file,1,descriptions.get(record),true));allocation=global;
    } else if(mode=="array") {
      auto *array=b.CreateAlloca(ArrayType::get(storage,2));allocation=array;
      auto *type=debug.createArrayType(256,64,descriptions.get(record),
          debug.getOrCreateArray({debug.getOrCreateSubrange(0,2)}));
      debug.insertDeclare(array,debug.createAutoVariable(scope,"cells",file,1,type),
          debug.createExpression(),location,b.GetInsertBlock());
    } else allocation=declare(record,mode!="short-storage");
    Value *target=f->getArg(0);
    if(mode=="select")target=b.CreateSelect(f->getArg(4),target,f->getArg(1));
    if(mode=="phi") {
      auto *left=BasicBlock::Create(c,"left",f),*right=BasicBlock::Create(c,"right",f),*join=BasicBlock::Create(c,"join",f);
      b.CreateCondBr(f->getArg(4),left,right);b.SetInsertPoint(left);b.CreateBr(join);
      b.SetInsertPoint(right);b.CreateBr(join);b.SetInsertPoint(join);
      auto *phi=b.CreatePHI(pointer,2);phi->addIncoming(f->getArg(0),left);phi->addIncoming(f->getArg(1),right);target=phi;
    }
    if(mode=="existing-proof")debug.insertDbgValueIntrinsic(target,
      debug.createAutoVariable(scope,"declared",file,1,descriptions.get(callback)),
      debug.createExpression(),location,b.GetInsertBlock());
    auto save=[&](Value *object) {
      auto *at=b.CreateGEP(Type::getInt8Ty(c),object,b.getInt64(mode=="shifted-cell" ? 9 : mode=="array" ? 24:8));
      auto *store=b.CreateStore(target,at);if(mode=="volatile-store")store->setVolatile(true);return store;
    };
    if(mode=="branch-store") {
      auto *left=BasicBlock::Create(c,"saved",f),*join=BasicBlock::Create(c,"join",f);
      b.CreateCondBr(f->getArg(4),left,join);b.SetInsertPoint(left);save(allocation);b.CreateBr(join);b.SetInsertPoint(join);
    } else if(mode!="late-store")save(allocation);
    if(mode=="conflicting-stores" || mode=="existing-proof")save(declare(otherRecord));
    auto *call=b.CreateCall(physical,target,{f->getArg(2),f->getArg(3)});
    if(mode=="late-store")save(allocation);
    b.CreateRet(call);debug.finalize();assert(descriptions.supported);
    assert(!verifyModule(module,&errs()));
    std::vector<std::pair<Instruction *,SmallVector<Value *,8>>> originals;
    for(auto &i:instructions(f))originals.push_back({&i,SmallVector<Value *,8>(i.operands())});
    Analysis source(module,argv[1],false);CheckedCallPrototypes prototypes(source);
    unsigned actual=prototypes.get(call);
    bool positive=mode=="direct" || mode=="select" || mode=="phi" || mode=="global" || mode=="array" || mode=="existing-proof";
    bool accepted=positive && (!baseline || mode=="existing-proof");
    ++checks;if(bool(actual)!=accepted){errs()<<mode<<" expected="<<accepted<<" actual="<<actual<<'\n';return 1;}
    if(actual){++checks;assert(actual==expected);}
    for(auto &original:originals) {
      ++checks;assert(original.first->getNumOperands()==original.second.size());
      for(unsigned i=0;i<original.second.size();++i){++checks;assert(original.first->getOperand(i)==original.second[i]);}
    }
    ++checks;assert(!verifyModule(module,&errs()));
    rows.push_back(json::Object{{"case",mode},{"prototype",actual},{"accepted",accepted},{"body_changes",0}});
  }
  btf__free(raw);outs()<<json::Value(json::Object{{"controls",checks},{"cases",std::move(rows)},{"KVM",false}})<<'\n';
}
