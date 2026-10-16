// SPDX-License-Identifier: GPL-2.0-only
// Scoped source-fact controls on original calls, never kernel admission.
#include "../static_calls/pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <fstream>
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  LLVMContext context;SMDiagnostic error;
  auto module=getLazyIRFileModule(argv[1],error,context,true);if(!module)return 2;
  if(auto e=module->materializeMetadata())return 2;
  std::ifstream input(argv[3]);std::string name;SmallVector<Function *> group;
  while(std::getline(input,name)) {
    auto *f=module->getFunction(name);if(!f)return 2;
    if(auto e=f->materialize())return 2;group.push_back(f);
  }
  if(group.empty())return 2;
  Analysis source(*module,argv[2],false);CheckedPrototypeValues values(source);
  CheckedCallsiteTypes facts(source,values);if(facts.sites.empty())return 2;
  unsigned controls=0,recovered=0,retained=0,refused=0;DIBuilder debug(*module);
  auto require=[&](bool condition){++controls;if(!condition) {
    errs()<<"failed_source_capture_control="<<controls<<'\n';
    report_fatal_error("source capture control failed");
  }};
  for(auto *f:group)for(auto &instruction:make_early_inc_range(instructions(f))) {
    auto *call=dyn_cast<CallInst>(&instruction);
    if(!call || call->isInlineAsm() || function(call->getCalledOperand()) ||
       ebpfos::cpuSelectionSource(*call) || ebpfos::stockScalarHelperRead(*call))continue;
    CheckedCallPrototypes combined(source);
    unsigned original=source.sourceCallPrototype(call,0);
    if(!original)original=combined.traceProbe(call);
    if(!original)original=values.get(call);
    if(original) {
      auto saved=combined.callsiteTypes.sites;combined.callsiteTypes.sites.clear();
      require(combined.get(call)==original);combined.callsiteTypes.sites=saved;++retained;continue;
    }
    unsigned prototype=facts.get(call);
    if(!prototype){++refused;require(!combined.get(call));continue;}
    ++recovered;require(combined.get(call)==prototype);
    auto saved=facts.sites;auto location=call->getDebugLoc();
    unsigned unrelated=0;
    for(unsigned id:source.btf.find(BTF_KIND_FUNC_PROTO,""))
      if(!values.callABI(call,id)){unrelated=id;break;}
    require(unrelated);
    for(unsigned mutation=0;mutation<7;++mutation) {
      facts.sites=saved;
      for(auto &site:facts.sites)switch(mutation) {
        case 0:site.file+=".wrong";break;
        case 1:site.checksum=std::string(32,'0');break;
        case 2:site.function+=".wrong";break;
        case 3:++site.line;break;
        case 4:++site.column;break;
        case 5:site.prototype=0;break;
        case 6:site.prototype=unrelated;break; // A physically incompatible type cannot describe this call.
      }
      require(!facts.get(call));
    }
    facts.sites=saved;
    // A second conflicting record cannot be chosen by order.
    for(auto site:saved)if(site.prototype==prototype) {
      site.prototype=0;facts.sites.push_back(site);
    }
    require(!facts.get(call));facts.sites=saved;
    call->setDebugLoc({});require(!facts.get(call));call->setDebugLoc(location);
    call->setCallingConv(CallingConv::Fast);require(!facts.get(call));call->setCallingConv(CallingConv::C);
    auto *physical=call->getFunctionType();
    call->mutateFunctionType(FunctionType::get(Type::getInt16Ty(context),physical->params(),false));
    require(!facts.get(call));call->mutateFunctionType(physical);
    SmallVector<Value *,8> args;for(auto &arg:call->args())args.push_back(arg.get());
    OperandBundleDef bundle("kcfi",SmallVector<Value *,1>{ConstantInt::get(Type::getInt32Ty(context),7)});
    auto *checked=CallInst::Create(physical,call->getCalledOperand(),args,{bundle},"",call);
    checked->setDebugLoc(location);require(!facts.get(checked));checked->eraseFromParent();
    // A complete independent C declaration still constrains the captured type.
    auto *scope=f->getSubprogram();
    auto *word=debug.createBasicType("independent_word",64,dwarf::DW_ATE_unsigned);
    auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({word,word}));
    auto *pointer=debug.createPointerType(signature,module->getDataLayout().getPointerSizeInBits());
    auto *variable=debug.createAutoVariable(scope,"independent_callback",scope->getFile(),1,pointer);
    auto *definition=debug.insertDbgValueIntrinsic(call->getCalledOperand(),variable,
      debug.createExpression(),location,call);
    {CheckedPrototypeValues changed(source);CheckedCallsiteTypes constrained(source,changed);require(!constrained.get(call));}
    definition->eraseFromParent();require(facts.get(call)==prototype);
  }
  debug.finalize();for(auto *f:group)require(!verifyFunction(*f,&errs()));
  outs()<<json::Value(json::Object{{"recovered",recovered},{"retained",retained},{"refused",refused},
    {"controls",controls},{"admitted",0},{"kvm",false}})<<'\n';
}
