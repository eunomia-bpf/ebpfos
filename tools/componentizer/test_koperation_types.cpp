// SPDX-License-Identifier: GPL-2.0-only
#include "function_route/route_btf.h"
#include "plan/koperation_result.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
static unsigned named(ebpfos::BTF &btf,unsigned kind,StringRef name) {
  auto ids=btf.find(kind,name);
  if(ids.size()!=1)errs()<<"native fixture type missing: "<<name<<" kind "<<kind<<'\n';
  assert(ids.size()==1);return ids[0];
}
static unsigned number(MDNode *record,unsigned i) {
  assert(record && record->getNumOperands()>i);
  return mdconst::extract<ConstantInt>(record->getOperand(i))->getZExtValue();
}
int main(int argc,char **argv) {
  assert(argc==5);LLVMContext context;ebpfos::BTF btf(argv[2]);assert(btf.data);
  unsigned producer=named(btf,BTF_KIND_FUNC,"pointer_result");
  unsigned packedProducer=named(btf,BTF_KIND_FUNC,"pointer_with_argument");
  unsigned scalar=named(btf,BTF_KIND_FUNC,"scalar_result");
  unsigned tagged=named(btf,BTF_KIND_FUNC,"tagged_result");
  unsigned opaque=named(btf,BTF_KIND_FUNC,"opaque_result");
  unsigned root=named(btf,BTF_KIND_STRUCT,"root");
  unsigned child=named(btf,BTF_KIND_STRUCT,"child");
  if(StringRef(argv[1])=="--id") {
    outs()<<named(btf,BTF_KIND_FUNC,"bpf_ebpfos_kop_current_task")<<'\n';return 0;
  }
  if (StringRef(argv[1])=="make") {
    Module module("koperation-types",context);
    module.setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
    auto *word=Type::getInt64Ty(context);
    auto *ptr=PointerType::get(context,0);
    for (StringRef name:{"direct","packed","chain","echo","scalar","tagged",
                         "missing","malformed","nonfunction","bad_id","narrow",
                         "variable","missing_variable","scalar_variable","numeric_variable","tagged_variable",
                         "opaque","opaque_variable"}) {
      auto *function=Function::Create(FunctionType::get(word,false),GlobalValue::ExternalLinkage,name,module);
      IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
      bool packed=name=="packed" || name=="echo";
      bool variable=name.contains("variable");
      Type *result=name=="narrow" ? builder.getInt32Ty() : word;
      if(variable && name!="numeric_variable")result=ptr;
      if (packed)result=StructType::get(context,{word,word});
      auto *signature=FunctionType::get(result,packed ? ArrayRef<Type *>({word}) : ArrayRef<Type *>(),false);
      auto *assembly=InlineAsm::get(signature,packed ? "r0 = 0\n# $2" : "r0 = 0",
          packed ? "={r0},={r1},1" : "={r0}",true);
      SmallVector<Value *,1> arguments;if(packed)arguments.push_back(builder.getInt64(0));
      CallInst *call;
      if(variable)call=builder.CreateCall(signature,ConstantExpr::getIntToPtr(builder.getInt64(158),ptr),{},"native.result");
      else call=builder.CreateCall(assembly,arguments,"native.result");
      if(variable)ebpfos::describeNativeVariableResult(*call,
          name=="scalar_variable" ? "scalar_storage" : name=="tagged_variable" ? "tagged_root" :
          name=="opaque_variable" ? "opaque_storage" :
          name=="missing_variable" ? "unknown_variable" : "current_task");
      else if(name!="missing")ebpfos::describeKoperation(*call,
          name=="scalar" ? scalar : name=="tagged" ? tagged : name=="opaque" ? opaque :
          name=="nonfunction" ? root : name=="bad_id" ? 0x7fffffff :
          packed ? packedProducer : producer);
      if(name=="malformed")call->setMetadata("ebpfos.koperation.func",
          MDNode::get(context,MDString::get(context,"not-a-FUNC-ID")));
      Value *value=call;
      if(packed)value=builder.CreateExtractValue(call,name=="echo" ? 1 : 0,"register.result");
      if(name=="narrow")value=builder.CreateZExt(value,word);
      auto *address=value->getType()->isPointerTy() ? value : builder.CreateIntToPtr(value,ptr,"root.address");
      Value *field=builder.CreateGEP(builder.getInt8Ty(),address,builder.getInt64(8));
      auto *loaded=builder.CreateLoad(ptr,field,"raw.child");
      auto *null=builder.CreateICmpEQ(loaded,ConstantPointerNull::get(ptr),"original.null");
      Value *readAddress=loaded;
      if(name=="chain")readAddress=builder.CreateIntToPtr(builder.CreateAdd(
          builder.CreatePtrToInt(loaded,word),builder.getInt64(8)),ptr);
      auto *read=builder.CreateLoad(word,readAddress,"child.read");
      builder.CreateRet(builder.CreateSelect(null,builder.getInt64(0),read));
    }
    assert(!verifyModule(module,&errs()));std::error_code ec;
    raw_fd_ostream output(argv[4],ec,sys::fs::OF_None);assert(!ec);WriteBitcodeToFile(module,output);
    return 0;
  }
  SMDiagnostic error;auto module=parseIRFile(argv[3],error,context);assert(module);
  bool consumed=StringRef(argv[1])=="consumer";
  if(StringRef(argv[1])=="origin" || StringRef(argv[1])=="kop-origin") {
    unsigned recovered=0;
    for(Function &function:*module)for(Instruction &instruction:instructions(function))
      if(auto *call=dyn_cast<CallInst>(&instruction))
        if(auto *record=call->getMetadata(StringRef(argv[1])=="origin" ? "ebpfos.btf.native-var-result" : "ebpfos.koperation.func")) {
          assert(record->getNumOperands()==1);
          if(StringRef(argv[1])=="origin") {
            assert(cast<MDString>(record->getOperand(0))->getString()=="current_task");
            assert(call->getType()->isPointerTy());
          } else assert(number(record,0)==named(btf,BTF_KIND_FUNC,"bpf_ebpfos_kop_current_task"));
          assert(number(call->getMetadata("ebpfos.btf.pointee"),0)==root);
          ++recovered;
        }
    assert(recovered==1);outs()<<"REAL_EMITTER_ORIGIN_PASS "<<argv[1]<<" pointer_results=1\n";return 0;
  }
  unsigned positive=0;
  for(Function &function:*module) {
    if(function.isDeclaration())continue;
    StringRef name=function.getName();bool eligible=name=="direct" || name=="packed" || name=="chain" || name=="variable";
    CallInst *raw=nullptr;Instruction *result=nullptr;LoadInst *childLoad=nullptr,*read=nullptr;ICmpInst *null=nullptr;
    unsigned casts=0;
    for(Instruction &instruction:instructions(function)) {
      if(auto *call=dyn_cast<CallInst>(&instruction)) {
        if(call->getName()=="native.result")raw=call;
        else if(call->getCalledFunction() && call->getCalledFunction()->getName()=="bpf_rdonly_cast") {
          assert(eligible);++casts;
          assert(cast<ConstantInt>(call->getArgOperand(1))->getZExtValue()==child);
        }
      }
      if(instruction.getName()=="register.result")result=&instruction;
      if(instruction.getName()=="raw.child")childLoad=cast<LoadInst>(&instruction);
      if(instruction.getName()=="child.read")read=cast<LoadInst>(&instruction);
      if(instruction.getName()=="original.null")null=cast<ICmpInst>(&instruction);
    }
    assert(raw && childLoad && read && null);assert(null->getOperand(0)==childLoad);
    if(!result)result=raw;
    if(consumed)assert(casts==unsigned(eligible));
    else {
      assert(bool(result->getMetadata("ebpfos.btf.pointee"))==eligible);
      assert(bool(childLoad->getMetadata("ebpfos.btf.pointee"))==eligible);
      if(eligible) {
        assert(number(result->getMetadata("ebpfos.btf.pointee"),0)==root);
        assert(number(childLoad->getMetadata("ebpfos.btf.pointee"),0)==child);
        assert(number(childLoad->getMetadata("ebpfos.btf.access"),0)==root);
        assert(number(read->getMetadata("ebpfos.btf.access"),0)==child);
        assert(number(read->getMetadata("ebpfos.btf.access"),1)==unsigned(name=="chain" ? 8 : 0));
      }
      assert(!casts);
    }
    positive+=eligible;
  }
  assert(positive==4);outs()<<"KOPERATION_TYPES_PASS positive=4 excluded=14 null_tests_preserved=18\n";
}
