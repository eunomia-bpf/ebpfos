// SPDX-License-Identifier: GPL-2.0-only
// All selected type-recovery sites, with restored source/ABI mutations.
// These are LLVM checks, not kernel admission or execution.
#include "../static_calls/pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <fstream>
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  LLVMContext c;SMDiagnostic error;auto module=getLazyIRFileModule(argv[1],error,c,true);
  if(!module)return 2;
  if(auto e=module->materializeMetadata()){errs()<<toString(std::move(e));return 2;}
  std::ifstream names(argv[3]);std::string name;SmallVector<Function *> group;
  while(std::getline(names,name)) {
    auto *f=module->getFunction(name);if(!f)return 2;
    if(auto e=f->materialize()){errs()<<toString(std::move(e));return 2;}group.push_back(f);
  }
  Analysis source(*module,argv[2],false);CheckedPrototypeValues values(source);
  SmallVector<CallInst *> sites;
  for(auto *f:group)for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i))
    if(!call->isInlineAsm() && !function(call->getCalledOperand()) && !source.sourceCallPrototype(call,0))sites.push_back(call);
  unsigned controls=0,recovered=0,erased=0,conflicts=0,sameABIConflicts=0,killedControls=0;json::Array rows;
  auto require=[&](bool condition) {
    ++controls;
    if(!condition) {errs()<<"source-type control "<<controls<<" failed after "<<recovered<<" recovered sites\n";
      report_fatal_error("checked source-type control failed");}
  };
  for(auto *call:sites) {
    auto *f=call->getFunction();SmallVector<unsigned> before;
    for(auto &arg:f->args())before.push_back(source.objectType(&arg));
    unsigned proto=values.get(call);require(proto);++recovered;
    for(auto &arg:f->args())require(before[arg.getArgNo()]==source.objectType(&arg));
    require(!source.sourceCallPrototype(call,0));
    auto row=source.site(call);row["prototype"]=proto;rows.push_back(std::move(row));
    Value *target=call->getCalledOperand();
    call->setCalledOperand(PoisonValue::get(target->getType()));require(!values.get(call));call->setCalledOperand(target);
    auto *physical=call->getFunctionType();
    call->mutateFunctionType(FunctionType::get(Type::getInt64Ty(c),physical->params(),false));
    require(!values.get(call));call->mutateFunctionType(physical);
    // A second fully described function type with the same physical register
    // ABI must not win by order over the original nominal signature.
    unsigned other=0;
    for(unsigned pointer:values.types().pointers) {
      unsigned candidate=source.btf.strip(source.btf.type(pointer)->type);auto *p=source.btf.type(candidate);
      if(!p || !btf_is_func_proto(p) || btf_vlen(p)!=call->arg_size() || !abiType(source.btf,call->getType(),p->type))continue;
      bool fits=true;for(unsigned i=0;i<call->arg_size();++i)
        fits &= btf_params(p)[i].type && abiType(source.btf,call->getArgOperand(i)->getType(),btf_params(p)[i].type);
      std::set<std::pair<unsigned,unsigned>> seen;
      if(fits && !source.btf.sameGraph(proto,candidate,seen)){other=candidate;break;}
    }
    bool sameABI=bool(other);
    if(!other)for(unsigned pointer:values.types().pointers) {
      unsigned candidate=source.btf.strip(source.btf.type(pointer)->type);auto *p=source.btf.type(candidate);
      if(p && btf_is_func_proto(p) && !btf_vlen(p) && !p->type) {other=candidate;break;}
    }
    require(other);
    {
      DIBuilder debug(*module,true);auto *file=debug.createFile("checked_value_control.c","test");
      ebpfos::DebugTypes descriptions(values.types(),debug,file,true);
      auto *signature=descriptions.get(other);require(signature && descriptions.supported);
      auto *variable=debug.createAutoVariable(f->getSubprogram(),"conflicting_callback",file,1,
        debug.createPointerType(signature,64));
      auto *injected=debug.insertDbgValueIntrinsic(target,variable,debug.createExpression(),
        DILocation::get(c,1,0,f->getSubprogram()),call);
      CheckedPrototypeValues conflicting(source);require(!conflicting.get(call));++conflicts;
      sameABIConflicts+=sameABI;
      injected->eraseFromParent();debug.finalize();
    }
    // A fragment is not a declaration of the whole pointer. Existing source
    // BTF facts remain valid without debug; erased cases must refuse.
    SmallVector<std::pair<DbgValueInst *,DIExpression *>> expressions;
    for(auto &i:instructions(f))if(auto *dbg=dyn_cast<DbgValueInst>(&i))
      if(dbg->getNumVariableLocationOps()==1 && !dbg->isKillLocation() &&
         dbg->getValue() && dbg->getValue()->getType()->isPointerTy() &&
         !dbg->getExpression()->getNumElements()) {
        expressions.push_back({dbg,dbg->getExpression()});
        dbg->setExpression(DIExpression::get(c,{dwarf::DW_OP_LLVM_fragment,0,32}));
      }
    CheckedPrototypeValues fragments(source);
    if(!source.objectType(target)) {require(!fragments.get(call));++erased;}
    else require(fragments.get(call)==proto);
    for(auto &[dbg,expression]:expressions)dbg->setExpression(expression);
    // A removed debug value is a valid empty metadata location. It has a
    // reported operand count of one and a null getValue(), not a pointer.
    for(auto &[dbg,expression]:expressions) {
      auto *saved=dbg->getRawLocation();auto *value=dbg->getValue();
      dbg->setRawLocation(MDNode::get(c,{}));
      require(dbg->getNumVariableLocationOps()==1 && !dbg->getValue());
      CheckedPrototypeValues killed(source);
      auto found=killed.declarations.find(value);
      require(found==killed.declarations.end() || !llvm::is_contained(found->second,dbg));
      dbg->setRawLocation(saved);++killedControls;
    }
    require(values.get(call)==proto);require(!verifyFunction(*f,&errs()));
  }
  outs()<<formatv("{0:2}\n",json::Value(json::Object{{"functions",int64_t(group.size())},
    {"recovered",recovered},{"controls",controls},{"conflicting_signatures_refused",conflicts},
    {"same_register_abi_conflicts_refused",sameABIConflicts},
    {"empty_debug_locations_ignored",killedControls},
    {"erased_without_whole_declarations_refused",erased},{"sites",std::move(rows)},
    {"kvm",false},{"admitted",0}}));
}
