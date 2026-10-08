// SPDX-License-Identifier: GPL-2.0-only
#include "percpu_local_bits.h"
#include "percpu_sources.h"
#include "llvm/IR/Verifier.h"
#include <cstdio>
using namespace llvm;
int main() {
  unsigned checks = 0;
  auto expect = [&](bool ok) { ++checks; if (!ok) std::abort(); };
  for (unsigned bits : {8u,16u,32u,64u}) for (StringRef op : {"and", "or"})
    for (unsigned form = 0; form < 16; ++form) {
      LLVMContext context; Module module("local CPU bits", context);
      module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
      auto *word = IntegerType::get(context, bits);
      auto *source = new GlobalVariable(module, word, false, GlobalValue::ExternalLinkage,
          ConstantInt::get(word, 0x85), "state");
      source->setSection(".data..percpu"); source->setAlignment(Align(form == 7 ? 1 : 8));
      if (form != 6) source->setMetadata("ebpfos.percpu.gs-only", MDNode::get(context,{}));
      new GlobalVariable(module, ArrayType::get(Type::getInt64Ty(context),8), false,
          GlobalValue::ExternalLinkage, nullptr, "__per_cpu_offset");
      auto *table = module.getOrInsertNamedMetadata("ebpfos.koperation.bindings");
      if (form != 5) table->addOperand(MDNode::get(context, {MDString::get(context,
          "local_"+op.str()+std::to_string(bits)), ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),501))}));
      auto *fn = Function::Create(FunctionType::get(Type::getVoidTy(context), {word}, false),
          GlobalValue::ExternalLinkage, "access", module);
      IRBuilder<> builder(BasicBlock::Create(context,"entry",fn));
      Value *mask = form < 2 ? static_cast<Value *>(ConstantInt::get(word, form ? -1 : 1)) : fn->getArg(0);
      Value *memory = source;
      if (form == 10) memory = builder.CreateGEP(builder.getInt8Ty(), source, builder.getInt64(bits/8));
      if (form == 11) memory = builder.CreateGEP(builder.getInt8Ty(), source, fn->getArg(0));
      Value *duplicate = memory;
      if (form == 9) duplicate = new GlobalVariable(module,word,false,GlobalValue::ExternalLinkage,ConstantInt::get(word,0),"other");
      std::string suffix = bits == 8 ? "b" : bits == 16 ? "w" : bits == 32 ? "l" : "q";
      std::string segment = form == 4 ? "%fs:" : form == 15 ? "" : "%gs:";
      std::string text = (form == 3 ? "lock " : "") + (form == 8 ? "xor" : op.str()) + suffix + " $1," + segment + "$0";
      if (form == 12) text += "\n" + op.str() + suffix + " $1," + segment + "$0";
      auto *type = FunctionType::get(form == 14 ? builder.getInt8Ty() : builder.getVoidTy(),{builder.getPtrTy(),word,builder.getPtrTy()},false);
      std::string constraint = "=*m," + std::string(bits == 8 ? "qi" : bits == 64 ? "re" : "ri") + ",*m,~{dirflag},~{fpsr},~{flags}";
      if (form == 13) constraint += ",~{ax}";
      if (form == 14) constraint = "={@ccz}," + constraint;
      auto *call = builder.CreateCall(type,InlineAsm::get(type,text,constraint,true),{memory,mask,duplicate});
      call->addParamAttr(0,Attribute::get(context,Attribute::ElementType,word));
      call->addParamAttr(2,Attribute::get(context,Attribute::ElementType,word));
      builder.CreateRetVoid();
      bool valid = form < 3 || form == 15;
      if (form == 7 && bits == 8) valid = true;
      if (form < 3) {
        x86_effects::analyzeCpuStorage(module);
        expect(source->getMetadata("ebpfos.percpu.gs-only"));
      }
      bool lowered = x86_effects::lowerLocalBits(*call);
      if (lowered != valid) std::fprintf(stderr,"bits=%u op=%s form=%u lowered=%d expected=%d\n",bits,op.str().c_str(),form,lowered,valid);
      expect(lowered == valid);
      expect(!verifyModule(module,&errs()));
      unsigned helpers = 0, operations = 0;
      for(auto &block:*fn)for(auto &i:block)if(auto *c=dyn_cast<CallBase>(&i)) {
        if(auto*a=dyn_cast<InlineAsm>(c->getCalledOperand())) operations += StringRef(a->getAsmString()).starts_with(".byte");
        else ++helpers;
      }
      expect(operations == unsigned(valid)); expect(helpers == unsigned(valid && form != 15));
    }
  std::printf("CPU_LOCAL_BITS_CHECKS %u\n",checks);
}
