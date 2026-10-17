// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "formatted_list_words.h"
#include "formatted_list_name.h"
#include "string_contract_types.h"
#include "call_witness.h"
#include "declarations.h"
#include "../btf_image_types.h"
#include "formatted_list_composition.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
namespace ebpfos::native_set {
// Only a matching registered interface can consume recovered original values.
// Pointer words stay typed arguments; the ordinary verifier checks every one.
template<class Match>
inline unsigned bindDirectFormattedListCalls(llvm::Module &module,const List &list,ImageTypes &image,Match match) {
 using namespace llvm;unsigned changed=0;DIBuilder debug(module,true);
 auto *word=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
 for(auto &[symbol,registration]:list.entries) {
  StringRef original;unsigned fmt=0,va=0;std::string profile,format,savedPrefix;
  if(!formattedListName(symbol,original,fmt,va,profile,format,savedPrefix))continue;
  auto base=list.entries.find(original.str());auto marker=list.sources.find(symbol+".source-list");
  if(base==list.entries.end() || marker==list.sources.end() || marker->second!=symbol ||
      base->second.arguments.back()!=registration.arguments.back())continue;
  auto before=image.image.find(BTF_KIND_FUNC,original),after=image.image.find(BTF_KIND_FUNC,symbol);
  if(before.size()!=1 || after.size()!=1 || image.functionSignatureTags.count(before[0]) || image.functionSignatureTags.count(after[0]))continue;
  auto *p=image.image.type(image.image.type(before[0])->type),*q=image.image.type(image.image.type(after[0])->type);
  if(!p || !q || !btf_is_func_proto(p) || !btf_is_func_proto(q) || fmt>=btf_vlen(p) || va>=btf_vlen(p) ||
      !image.equivalent(p->type,q->type) || !kernelStringParameter(image.image,btf_params(p)[fmt].type))continue;
  bool clean=true;for(auto &contract:list.contracts)if(contract.arguments[0]==original || contract.arguments[0]==symbol)clean=false;
  for(unsigned i=0;i<btf_vlen(p);++i)if(StringRef(btf__name_by_offset(image.image.data,btf_params(p)[i].name_off)).contains("__"))clean=false;
  if(!clean || !variadicFormatMatches(format,profile))continue;
  for(auto &[sourceName,native]:list.sources) {
   if(native!=original)continue;auto *source=module.getFunction(sourceName);
   if(!source || !source->isDeclaration() || source->getCallingConv()!=CallingConv::C || source->getAddressSpace() || !match(image,*source,p))continue;
   auto *scope=source->getSubprogram();auto sig=scope && scope->getType()?scope->getType()->getTypeArray():DITypeRefArray();
   if(!scope || sig.size()!=source->arg_size()+1)continue;
   SmallVector<Type *,16> logical;SmallVector<Metadata *,16> descriptions;SmallVector<unsigned,16> nativeTypes;SmallVector<std::string,16> names;
   for(unsigned i=0;i<source->arg_size();++i)if(i!=fmt && i!=va){logical.push_back(source->getArg(i)->getType());descriptions.push_back(sig[i+1]);nativeTypes.push_back(btf_params(p)[i].type);names.push_back(btf__name_by_offset(image.image.data,btf_params(p)[i].name_off));}
   for(unsigned i=0;i<profile.size();++i){bool string=profile[i]=='s';logical.push_back(string?static_cast<Type *>(PointerType::get(module.getContext(),0)):Type::getInt64Ty(module.getContext()));descriptions.push_back(string?sig[fmt+1]:word);nativeTypes.push_back(string?btf_params(p)[fmt].type:0);names.push_back("value"+std::to_string(i)+(string?"__str":""));}
   auto order=formattedListOrder(logical);if(order.size()!=logical.size() || logical.size()>16)continue;
   unsigned direct=logical.size()>5?4:logical.size(),tail=logical.size()-direct;
   bool valid=btf_vlen(q)==direct+bool(tail);
   auto unsignedWord=[&](unsigned id){auto *t=image.image.type(image.image.strip(id,false));return t && btf_is_int(t) && t->size==8 && btf_int_bits(t)==64 && !btf_int_offset(t) && !btf_int_encoding(t);};
   for(unsigned i=0;valid && i<direct;++i){unsigned j=order[i];valid &= nativeTypes[j]?image.equivalent(nativeTypes[j],btf_params(q)[i].type):unsignedWord(btf_params(q)[i].type);valid &= StringRef(btf__name_by_offset(image.image.data,btf_params(q)[i].name_off))==names[j];}
   SmallVector<Type *,5> physical;SmallVector<Metadata *,6> signature{sig[0]};
   for(unsigned i=0;i<direct;++i){physical.push_back(logical[order[i]]);signature.push_back(descriptions[order[i]]);}
   if(valid && tail) {
    auto *pointer=image.image.type(image.image.strip(btf_params(q)[direct].type,false));auto *record=pointer && btf_is_ptr(pointer)?image.image.type(image.image.strip(pointer->type,false)):nullptr;
    valid=record && btf_is_struct(record) && record->size==tail*8 && btf_vlen(record)==tail && StringRef(btf__name_by_offset(image.image.data,btf_params(q)[direct].name_off))=="tail";
    SmallVector<Metadata *,16> members;
    for(unsigned i=0;valid && i<tail;++i) {
     auto field=btf_members(record)[i];std::string name="slot"+std::to_string(i);
     valid=logical[order[direct+i]]->isIntegerTy() && unsignedWord(field.type) && btf_member_bit_offset(record,i)==i*64 && !btf_member_bitfield_size(record,i) && StringRef(btf__name_by_offset(image.image.data,field.name_off))==name;
     members.push_back(debug.createMemberType(scope->getScope(),name,scope->getFile(),0,64,64,i*64,DINode::FlagZero,word));
    }
    if(valid){auto *description=debug.createStructType(scope->getScope(),image.image.name(image.image.strip(pointer->type,false)),scope->getFile(),0,tail*64,64,DINode::FlagZero,nullptr,debug.getOrCreateArray(members));physical.push_back(PointerType::get(module.getContext(),0));signature.push_back(debug.createPointerType(description,64));}
   }
   if(!valid)continue;SmallVector<std::pair<CallInst *,FormattedListWords>,16> calls;
   for(User *user:source->users())if(auto *call=dyn_cast<CallInst>(user);call && call->getCalledFunction()==source && call->getFunctionType()==source->getFunctionType()) {
    auto words=recoverFormattedListWords(*call,fmt,va);
    if(words.reason.empty() && words.profile==profile && words.format==format && words.savedPrefix==savedPrefix)calls.push_back({call,std::move(words)});
   }
   if(calls.empty())continue;
   auto *type=FunctionType::get(source->getReturnType(),physical,false);auto *entry=module.getFunction(marker->first);
   if(entry && (!entry->isDeclaration() || entry->getFunctionType()!=type || entry->getCallingConv()!=CallingConv::C))continue;
   if(!entry){entry=Function::Create(type,GlobalValue::ExternalLinkage,marker->first,module);entry->setCallingConv(CallingConv::C);auto *description=debug.createSubroutineType(debug.getOrCreateTypeArray(signature));auto *named=DISubprogram::get(module.getContext(),scope->getScope(),marker->first,marker->first,scope->getFile(),scope->getLine(),description,scope->getScopeLine(),nullptr,0,0,DINode::FlagPrototyped,DISubprogram::SPFlagZero,nullptr);entry->setSubprogram(named);entry->setMetadata("ebpfos.source.value-abi",MDNode::get(module.getContext(),{description}));}
   for(auto &[call,words]:calls) {
    SmallVector<Value *,16> values;for(unsigned i=0;i<call->arg_size();++i)if(i!=fmt && i!=va)values.push_back(call->getArgOperand(i));values.append(words.words);
    IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());SmallVector<Value *,5> args;
    for(unsigned i=0;i<direct;++i)args.push_back(values[order[i]]);
    AllocaInst *buffer=nullptr;
    if(tail){auto *storage=ArrayType::get(builder.getInt64Ty(),tail);IRBuilder<> allocate(&*call->getFunction()->getEntryBlock().getFirstInsertionPt());buffer=allocate.CreateAlloca(storage,nullptr,"native.format.tail");buffer->setAlignment(Align(8));builder.CreateLifetimeStart(buffer,builder.getInt64(tail*8));for(unsigned i=0;i<tail;++i)builder.CreateStore(builder.CreateZExtOrTrunc(values[order[direct+i]],builder.getInt64Ty()),builder.CreateConstGEP1_64(builder.getInt64Ty(),buffer,i));args.push_back(buffer);}
    auto *next=builder.CreateCall(entry,args);next->setCallingConv(CallingConv::C);next->setDebugLoc(call->getDebugLoc());markNativeCall(*next,nullptr);
    if(buffer)builder.CreateLifetimeEnd(buffer,builder.getInt64(tail*8));call->replaceAllUsesWith(next);call->eraseFromParent();eraseFormattedListFrame(words);++changed;
   }
  }
 }
 debug.finalize();return changed;
}
template<class Match>
inline unsigned bindFormattedListCalls(llvm::Module &module,const List &list,ImageTypes &image,Match match) {
  auto composed=list;
  auto views=composeFormattedListCalls(module,composed,image,match);
  unsigned changed=bindDirectFormattedListCalls(module,composed,image,match);
  views.finish();return changed;
}
}
