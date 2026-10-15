#pragma once
// SPDX-License-Identifier: GPL-2.0-only
// Inline generated C ABI codecs before the ordinary matching-image importer.
#include "../btf_image_types.h"
#include "declarations.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <fstream>
using namespace llvm;
namespace {
bool abiAttributes(AttributeList a,AttributeList b,unsigned count,const DataLayout &layout) {
  for(unsigned i=0;i<=count;++i) {
    auto x=i ? a.getParamAttrs(i-1):a.getRetAttrs();
    auto y=i ? b.getParamAttrs(i-1):b.getRetAttrs();
    for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::InReg,Attribute::ByVal,
        Attribute::ByRef,Attribute::StructRet,Attribute::InAlloca,Attribute::Preallocated,
        Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError}) {
      if(x.hasAttribute(kind)!=y.hasAttribute(kind))return false;
      if(x.hasAttribute(kind) && x.getAttribute(kind).isTypeAttribute()) {
        auto *p=x.getAttribute(kind).getValueAsType(),*q=y.getAttribute(kind).getValueAsType();
        if(!p->isSized() || !q->isSized() || layout.getTypeAllocSize(p)!=layout.getTypeAllocSize(q) ||
            layout.getABITypeAlign(p)!=layout.getABITypeAlign(q))return false;
      }
    }
    if((x.hasAttribute(Attribute::ByVal) || x.hasAttribute(Attribute::StructRet)) &&
        x.getAlignment()!=y.getAlignment())return false;
  }
  return true;
}
bool logical(Function &function,ebpfos::ImageTypes &image,unsigned prototype,bool generated=false) {
  auto *scope=function.getSubprogram();auto *type=scope ? scope->getType():nullptr;
  if(generated && type) {
    // The generator adds exactly one C typedef around each logical value to
    // share anonymous record identities. Remove only that generated wrapper;
    // the original typedefs, qualifiers and complete graphs still match.
    SmallVector<Metadata *,16> values;
    for(auto value:type->getTypeArray()) {
      auto *alias=dyn_cast_or_null<DIDerivedType>(value);
      if(alias && alias->getTag()==dwarf::DW_TAG_typedef && alias->getName().starts_with("__ebpfos_value_"))
        values.push_back(alias->getBaseType());
      else values.push_back(value);
    }
    type=DISubroutineType::get(function.getContext(),type->getFlags(),type->getCC(),
        MDTuple::get(function.getContext(),values));
  }
  std::set<std::pair<unsigned,DIType *>> seen;
  return type && image.describes(prototype,type,seen,true,true);
}
bool nativeDeclaration(Function &function,ebpfos::ImageTypes &image,
                       const ebpfos::native_set::List &list) {
  if(!function.isDeclaration() || function.getSection()!=".ksyms" ||
      function.getCallingConv()!=CallingConv::C || function.isVarArg())return false;
  auto name=function.getName();auto ids=image.image.find(BTF_KIND_FUNC,name);
  if(ids.size()!=1 || (name!="bpf_ebpfos_kop_ud2_terminal" && !list.entries.count(name.str())))return false;
  unsigned prototype=image.image.type(ids[0])->type;auto *p=image.image.type(prototype);
  if(!p || !btf_is_func_proto(p) || btf_vlen(p)!=function.arg_size())return false;
  if(name=="bpf_ebpfos_kop_ud2_terminal") {
    // The existing zero-argument terminal operation has no data/ownership
    // argument to repackage. Its registry supplies the terminal effect.
    if(p->type || function.arg_size())return false;
  } else if(!logical(function,image,prototype))return false;
  auto physical=[&](Type *type,unsigned id) {
    if(type->isVoidTy())return id==0;
    auto *t=image.image.type(image.image.strip(id));if(!t)return false;
    if(type->isPointerTy())return !type->getPointerAddressSpace() && btf_is_ptr(t);
    return type->isIntegerTy() && type->getIntegerBitWidth()<=64 &&
        (btf_is_int(t) || btf_is_enum(t) || btf_is_enum64(t)) &&
        (type->getIntegerBitWidth()==t->size*8 || (type->isIntegerTy(1) &&
         btf_is_int(t) && (btf_int_encoding(t)&BTF_INT_BOOL)));
  };
  if(!physical(function.getReturnType(),p->type))return false;
  for(auto &a:function.args())if(!physical(a.getType(),btf_params(p)[a.getArgNo()].type))return false;
  return true;
}
}

namespace ebpfos::native_set {
inline json::Object bindRecordCalls(Module &source,std::unique_ptr<Module> model,
    ImageTypes &image,const List &list,const char *manifest) {
  auto *module=&source;
  if(module->getDataLayout()!=model->getDataLayout())report_fatal_error("record caller data layouts differ");
  auto input=MemoryBuffer::getFile(manifest);if(!input)report_fatal_error("cannot read native record manifest");
  auto document=json::parse((*input)->getBuffer());if(!document)report_fatal_error("invalid native record manifest JSON");
  auto *object=document->getAsObject();auto *entries=object ? object->getArray("entries"):nullptr;
  if(!entries)report_fatal_error("native record manifest has no entries");
  std::map<std::string,Function *> codecs;json::Array codecRows;
  for(auto &value:*entries) {
    auto *entry=value.getAsObject();if(!entry)continue;
    auto native=entry->getString("native"),caller=entry->getString("caller");
    if(!native || !caller)continue;
    bool needs=entry->getInteger("arguments").value_or(0)>5 ||
        entry->getInteger("value_record_arguments").value_or(0)>0 ||
        entry->getBoolean("record_result").value_or(false);
    if(!needs)continue;
    auto *f=model->getFunction(*caller);if(!f || f->isDeclaration())continue;
    auto ids=image.image.find(BTF_KIND_FUNC,*native);
    if(ids.size()!=1 || !logical(*f,image,image.image.type(ids[0])->type,true)) {
      codecRows.push_back(json::Object{{"native",*native},{"reason","codec logical prototype differs from image"}});continue;
    }
    bool okay=true;
    for(auto &instruction:instructions(f))if(auto *call=dyn_cast<CallBase>(&instruction)) {
      auto *target=call->getCalledFunction();
      if(!target || (!target->isIntrinsic() && !nativeDeclaration(*target,image,list))) {
        okay=false;codecRows.push_back(json::Object{{"native",*native},
          {"reason","codec helper declaration differs from image/registration"},
          {"helper",target ? target->getName():StringRef("indirect")}});
      }
    }
    if(okay)codecs[native->str()]=f;
  }
  struct Pending {CallInst *old;Function *source;std::string forward;};
  SmallVector<Pending,32> pending;json::Array rows;
  for(auto &[source,native]:list.sources) {
    auto *f=module->getFunction(source);auto codec=codecs.find(native);
    if(!f || codec==codecs.end())continue;
    auto *forward=codec->second;auto ids=image.image.find(BTF_KIND_FUNC,native);
    std::string reason;
    if(f->getFunctionType()!=forward->getFunctionType())reason="physical source ABI differs from generated C codec";
    else if(!logical(*f,image,image.image.type(ids[0])->type))reason="source logical prototype differs from matching image";
    else if(!abiAttributes(f->getAttributes(),forward->getAttributes(),f->arg_size(),module->getDataLayout()))
      reason="source ABI attributes differ from generated C codec";
    else if(f->getAddressSpace() || (f->getCallingConv()!=CallingConv::C && f->getCallingConv()!=CallingConv::Fast))
      reason="unsupported source calling convention";
    for(auto &caller:*module)for(auto &instruction:instructions(caller)) {
      auto *old=dyn_cast<CallInst>(&instruction);
      if(!old || old->getCalledOperand()->stripPointerCasts()!=f)continue;
      auto why=reason;
      if(why.empty() && (old->isMustTailCall() || old->hasOperandBundles() ||
          old->getCallingConv()!=f->getCallingConv() || old->getFunctionType()!=f->getFunctionType() ||
          !abiAttributes(old->getAttributes(),forward->getAttributes(),old->arg_size(),module->getDataLayout())))
        why="callsite ABI or control transfer differs from generated C codec";
      rows.push_back(json::Object{{"function",caller.getName()},{"source",source},{"native",native},
          {"status",why.empty() ? "record codec":"refused"},{"reason",why}});
      if(why.empty())pending.push_back({old,f,forward->getName().str()});
    }
  }
  if(pending.empty())return json::Object{{"advanced_calls",0},{"codec_refusals",std::move(codecRows)},{"calls",std::move(rows)}};
  // The model's retention attributes are for producing codec IR. Import only
  // codecs referenced by these calls; retain no unused model bodies in BPF.
  for(auto name:{"llvm.used","llvm.compiler.used"})if(auto *used=model->getNamedGlobal(name))used->eraseFromParent();
  SmallVector<CallInst *,32> replacements;SmallPtrSet<Function *,16> sources;
  std::set<std::string> imported;
  for(auto &[old,source,name]:pending) {
    if(!imported.insert(name).second)continue;
    auto *forward=model->getFunction(name);
    if(auto *prior=module->getNamedValue(name);prior)report_fatal_error("record caller codec symbol collision");
    // Several sites may share the same codec declaration.
    Function::Create(forward->getFunctionType(),GlobalValue::ExternalLinkage,name,*module);
  }
  // Repeated codecs share one declaration rather than LLVM's name suffixes.
  for(auto &[old,source,name]:pending) {
    auto *f=module->getFunction(name);auto *forward=model->getFunction(name);
    IRBuilder<> builder(old);SmallVector<Value *,16> args;
    for(auto &a:old->args())args.push_back(a.get());
    auto *call=builder.CreateCall(f,args);call->setAttributes(forward->getAttributes());
    call->setDebugLoc(old->getDebugLoc());old->replaceAllUsesWith(call);old->eraseFromParent();
    replacements.push_back(call);sources.insert(source);
  }
  if(Linker::linkModules(*module,std::move(model),Linker::Flags::LinkOnlyNeeded))report_fatal_error("cannot link native record codecs");
  for(auto *call:replacements) {
    InlineFunctionInfo information;auto result=InlineFunction(*call,information);
    if(!result.isSuccess())report_fatal_error(Twine("cannot inline record codec: ")+result.getFailureReason());
  }
  for(auto *f:sources)if(f->use_empty())f->eraseFromParent();
  SmallVector<Function *,16> unused;
  for(auto &f:*module)if(f.getName().starts_with("__ebpfos_record_forward_") && f.use_empty())unused.push_back(&f);
  for(auto *f:unused)f->eraseFromParent();
  if(verifyModule(*module,&errs()))report_fatal_error("native record lowering produced invalid IR");
  return json::Object{{"advanced_calls",replacements.size()},
      {"codec_refusals",std::move(codecRows)},{"calls",std::move(rows)}};
}
} // namespace ebpfos::native_set
