// SPDX-License-Identifier: GPL-2.0-only
// One callback-union transport family; the host guard is a control model.
#include "checked_dispatch.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <cassert>
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=2 && argc!=3)return 2;
  bool narrow=argc==3 && StringRef(argv[2])=="i16";
  bool destructive=argc==3 && StringRef(argv[2])=="destructive";if(argc==3 && !narrow && !destructive)return 2;
  std::string prefix=argv[1];
  auto *btf=btf__new_empty();assert(btf && !btf__set_pointer_size(btf,8));
  int word=btf__add_int(btf,"unsigned long",8,0),record=btf__add_struct(btf,"object",8);
  assert(!btf__add_field(btf,"value",word,0,0));
  int pointer=btf__add_ptr(btf,record),qualifier=btf__add_const(btf,record),constant=btf__add_ptr(btf,qualifier);
  int resultType=narrow ? btf__add_int(btf,"unsigned short",2,0):word;
  SmallVector<unsigned,2> prototypes;
  for(int parameter:{pointer,constant}) {
    int id=btf__add_func_proto(btf,resultType);assert(id>0);
    assert(!btf__add_func_param(btf,"object",parameter));
    assert(!btf__add_func_param(btf,"value",word));prototypes.push_back(id);
  }
  __u32 length=0;auto *data=btf__raw_data(btf,&length);
  {std::ofstream out(prefix+".btf",std::ios::binary);out.write(static_cast<const char *>(data),length);}
  LLVMContext context;Module native("union-native",context),original("union-source",context);
  for(auto *module:{&native,&original}) {
    module->setTargetTriple("x86_64-pc-linux-gnu");
    module->setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
  }
  auto *ptr=PointerType::getUnqual(context);auto *i64=Type::getInt64Ty(context);
  auto *result=narrow ? Type::getInt16Ty(context):i64;
  auto *physical=FunctionType::get(result,{ptr,i64},false);
  auto *source=Function::Create(FunctionType::get(result,{ptr,ptr,i64},false),
    GlobalValue::ExternalLinkage,"original_call",original);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",source));
  auto *call=builder.CreateCall(physical,source->getArg(0),{source->getArg(1),source->getArg(2)});
  if(narrow){source->addRetAttr(Attribute::ZExt);call->addRetAttr(Attribute::ZExt);}
  builder.CreateRet(call);
  auto after=CloneModule(original);auto *compiled=after->getFunction("original_call");compiled->setName("compiled_call");
  auto *old=cast<CallInst>(&*compiled->getEntryBlock().begin());
  ebpfos::ImageTypes types((prefix+".btf").c_str(),native.getDataLayout());
  SmallVector<Function *,2> entries;SmallVector<std::string,2> names;
  {
    ebpfos::CheckedDispatch dispatch(native,types,true,0,destructive);
    for(unsigned prototype:prototypes) {
      auto *entry=dispatch.entry(physical,prototype);assert(entry);
      names.push_back(entry->getName().str());
      auto *import=Function::Create(entry->getFunctionType(),GlobalValue::ExternalLinkage,entry->getName(),*after);
      import->setSection(".ksyms");entries.push_back(import);
    }
  }
  auto *abort=Function::Create(FunctionType::get(Type::getVoidTy(context),{i64},false),
    GlobalValue::ExternalLinkage,"bpf_throw",*after);abort->setSection(".ksyms");
  unsigned controls=0;
  auto unchanged=[&](auto action) {
    auto count=compiled->size();auto instructionCount=compiled->getInstructionCount();
    assert(!action());assert(compiled->size()==count && compiled->getInstructionCount()==instructionCount);
    assert(old->getCalledOperand()==compiled->getArg(0));++controls;
  };
  unchanged([&]{return ebpfos::CheckedDispatch::replaceAlternatives(*old,ArrayRef<Function *>(entries).take_front(1),abort);});
  entries[1]->setSection("");
  unchanged([&]{return ebpfos::CheckedDispatch::replaceAlternatives(*old,entries,abort);});
  entries[1]->setSection(".ksyms");
  unchanged([&]{return ebpfos::CheckedDispatch::replaceAlternatives(*old,entries);});
  {
    // Retained compiler CFI bundles cannot be silently discarded.
    auto *blocked=Function::Create(source->getFunctionType(),GlobalValue::ExternalLinkage,"cfi_control",*after);
    IRBuilder<> b(BasicBlock::Create(context,"entry",blocked));
    SmallVector<Value *,1> inputs{ConstantInt::get(Type::getInt32Ty(context),7)};
    OperandBundleDef bundle("kcfi",inputs);
    auto *checked=b.CreateCall(physical,blocked->getArg(0),{blocked->getArg(1),blocked->getArg(2)},{bundle});
    b.CreateRet(checked);assert(!ebpfos::CheckedDispatch::replaceAlternatives(*checked,entries,abort));
    blocked->eraseFromParent();++controls;
  }
  assert(ebpfos::CheckedDispatch::replaceAlternatives(*old,entries,abort));++controls;
  unsigned typed=0,exceptions=0,indirect=0;
  for(auto &instruction:instructions(compiled))if(auto *c=dyn_cast<CallInst>(&instruction)) {
    auto *target=c->getCalledFunction();indirect+=!target;
    if(target) {typed+=ebpfos::checkedStatusEntry(target->getName());exceptions+=target==abort;}
  }
  assert(typed==2 && exceptions==1 && !indirect);++controls;
  for(auto *module:{&native,&original,after.get()})assert(!verifyModule(*module,&errs()));++controls;
  auto write=[&](Module &module,StringRef suffix) {
    std::error_code error;raw_fd_ostream out(prefix+suffix.str(),error);assert(!error);WriteBitcodeToFile(module,out);
  };
  write(native,".native.bc");write(original,".before.bc");write(*after,".after.bc");
  outs()<<json::Value(json::Object{{"controls",controls},{"entries",json::Array{names[0],names[1]}},
    {"typed_calls",typed},{"failure_exits",exceptions},{"indirect",indirect},
    {"result_bits",narrow ? 16:64},{"kvm",false}})<<'\n';
  btf__free(btf);
}
