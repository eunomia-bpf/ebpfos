// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/ModRef.h"
#include <cstdint>
#include <cstdlib>
namespace ebpfos::native_set {
// An exact stock source wrapper establishes the primitive's semantics. Bind
// only that actual static-inline source definition, before optimization can
// erase its scope. The ordinary kfunc checker still checks every emitted call.
inline unsigned lowerStockSourceScopes(llvm::Module &module) {
 using namespace llvm;
 const char *path=std::getenv("EBPFOS_STOCK_SOURCE_SCOPES");if(!path)return 0;
 auto bytes=MemoryBuffer::getFile(path);if(!bytes)report_fatal_error("missing stock source scopes");
 auto input=json::parse((*bytes)->getBuffer());auto *object=input?input->getAsObject():nullptr;
 auto *aliases=object?object->getArray("aliases"):nullptr;
 if(!aliases)report_fatal_error("invalid stock source scopes");
 struct Alias {std::string source,target,digest,body;unsigned line;bool macro;};SmallVector<Alias,4> rules;
 for(auto &value:*aliases) {
  auto *a=value.getAsObject();auto source=a?a->getString("source_function"):std::nullopt;
  auto target=a?a->getString("stock_function"):std::nullopt;
  auto digest=a?a->getString("source_md5"):std::nullopt;
  auto body=a?a->getString("source_body_sha256"):std::nullopt;
  auto line=a?a->getInteger("source_line"):std::nullopt;
  if(!source || !target || !digest || !line || source->empty() || target->empty() ||
     *source==*target || digest->size()!=32 || *line<=0 || *line>UINT32_MAX ||
     digest->find_first_not_of("0123456789abcdef")!=StringRef::npos)
   report_fatal_error("invalid stock source scope identity");
  // Old inventories remain usable for other work but cannot authorize a
  // configured scope substitution. Regenerate them with the source producer.
  if(!body || body->size()!=64 || body->find_first_not_of("0123456789abcdef")!=StringRef::npos)continue;
  rules.push_back({source->str(),target->str(),digest->str(),body->str(),unsigned(*line),a->getString("source_kind")=="macro"});
 }
 unsigned lowered=0;SmallPtrSet<Function *,16> affected;
 for(auto &rule:rules) {
  SmallVector<Function *,8> sources;
  if(rule.macro) {for(Function &function:module)sources.push_back(&function);}
  else if(auto *function=module.getFunction(rule.source))sources.push_back(function);
  for(auto *source:sources) {
  if(!source || source->isDeclaration() || !source->hasLocalLinkage() ||
     source->getCallingConv()!=CallingConv::C || source->isVarArg() ||
     source->arg_size() || !source->getReturnType()->isVoidTy())continue;
  auto *scope=source->getSubprogram();auto checksum=scope && scope->getFile()?scope->getFile()->getChecksum():std::nullopt;
  if(!scope)continue;
  if(!rule.macro && (scope->getName()!=rule.source || scope->getLine()!=rule.line ||
     !checksum || checksum->Kind!=DIFile::CSK_MD5 || checksum->Value!=rule.digest))continue;
  bool configured=false,macro=false;
  if(auto *annotations=scope->getAnnotations().get())for(auto &annotation:annotations->operands())if(auto *tuple=dyn_cast_or_null<MDTuple>(annotation.get());tuple && tuple->getNumOperands()==2) {
   auto *kind=dyn_cast<MDString>(tuple->getOperand(0)),*value=dyn_cast<MDString>(tuple->getOperand(1));
   configured |= kind && value && kind->getString()=="btf_decl_tag" &&
       value->getString()=="ebpfos.source.body.sha256:"+rule.body;
   macro |= kind && value && kind->getString()=="btf_decl_tag" &&
       value->getString()=="ebpfos.source.macro:"+rule.source+":"+rule.digest+":"+std::to_string(rule.line);
  }
  if(!configured || (rule.macro && !macro))continue;
  SmallVector<CallInst *,8> calls;bool direct=true;
  for(User *user:source->users()) {
   auto *call=dyn_cast<CallInst>(user);
   if(!call || call->getCalledFunction()!=source || call->getFunctionType()!=source->getFunctionType() ||
      call->getCallingConv()!=CallingConv::C || call->hasOperandBundles() || call->isMustTailCall()) {direct=false;break;}
   calls.push_back(call);
  }
  if(!direct || calls.empty())continue;
  Function *target=nullptr;
  if(auto *value=module.getNamedValue(rule.target)) {
   target=dyn_cast<Function>(value);
   if(!target || !target->isDeclaration() || target->getFunctionType()!=source->getFunctionType() ||
      target->getCallingConv()!=CallingConv::C || target->getSection()!=".ksyms")continue;
  } else {
   target=Function::Create(source->getFunctionType(),GlobalValue::ExternalLinkage,rule.target,module);
   target->setSection(".ksyms");target->setDSOLocal(false);
   DIBuilder debug(module,true);
   target->setSubprogram(debug.createFunction(scope->getFile(),rule.target,rule.target,scope->getFile(),
       scope->getLine(),scope->getType(),scope->getLine(),DINode::FlagPrototyped,DISubprogram::SPFlagZero));
   debug.finalize();
  }
  affected.insert(target);
  for(auto *call:calls) {
   call->setCalledFunction(target);call->setAttributes(AttributeList());call->setTailCallKind(CallInst::TCK_None);
   affected.insert(call->getFunction());++lowered;
   errs()<<"stock-source-scope: "<<rule.source<<" -> "<<rule.target<<" in "<<call->getFunction()->getName()<<'\n';
  }
  }
 }
 // Scope operations synchronize and touch current-task state. Revoke inferred
 // promises on callers too; do not let optimization erase or move the scope.
 auto invalidate=[](auto &value) {
  value.setMemoryEffects(MemoryEffects::unknown());value.removeFnAttr(Attribute::NoSync);
  value.removeFnAttr(Attribute::Speculatable);
  value.removeFnAttr(Attribute::NoFree);value.removeFnAttr(Attribute::WillReturn);
  value.removeFnAttr(Attribute::NoCallback);value.removeFnAttr(Attribute::NoRecurse);
 };
 for(auto *f:affected)invalidate(*f);
 bool changed=true;
 while(changed) {
  changed=false;
  for(Function &f:module)for(Instruction &i:instructions(f))if(auto *call=dyn_cast<CallBase>(&i)) {
   auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
   if(callee && affected.contains(callee)) {invalidate(*call);invalidate(f);changed|=affected.insert(&f).second;}
  }
 }
 return lowered;
}
} // namespace ebpfos::native_set
