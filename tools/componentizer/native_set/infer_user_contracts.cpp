// SPDX-License-Identifier: GPL-2.0-only
// Infer native address contracts from image source bodies and checked leaves.
// No executable IR, image type ID, prototype or native binding is changed.
#include "declarations.h"
#include "forwarded_user_contracts.h"
#include "../btf/btf_object_layout.h"
#include "../idioms/user_address_values.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/JSON.h"
#include <fstream>
using namespace llvm;
using namespace ebpfos;
namespace {
bool userPointer(ImageTypes &types,unsigned id) {
 const auto *t=types.image.type(types.image.strip(id));
 if(!t || !btf_is_ptr(t))return false;
 bool user=false;std::set<unsigned> seen;id=t->type;
 while(id && seen.insert(id).second) {
  t=types.image.type(id);if(!t)return false;
  if(btf_is_type_tag(t)) {
   if(StringRef(btf__name_by_offset(types.image.data,t->name_off))!="user")return false;
   user=true;
  } else if(!btf_is_typedef(t) && !btf_is_mod(t))break;
  id=t->type;
 }
 return user;
}
struct Parameter {Function *function;unsigned functionId,index,round=0;bool seed=false;};
}
int main(int argc,char **argv) {
 if(argc!=6){errs()<<"usage: infer-user-contracts NATIVE_IR IMAGE_BTF REGISTRY OUTPUT_PREFIX REPORT.json\n";return 2;}
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module){error.print(argv[0],errs());return 3;}
 ImageTypes types(argv[2],module->getDataLayout());if(!types.image.data)return 3;
 if(types.layout.getPointerSizeInBits(0)!=64 || types.layout.isNonIntegralAddressSpace(0))return 3;
 auto list=native_set::read(argv[3],false);
 std::map<std::pair<unsigned,unsigned>,std::set<std::string>> tags;
 for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
  auto *t=types.image.type(id);if(!btf_is_decl_tag(t))continue;
  auto *tag=btf_decl_tag(t);if(tag->component_idx>=0)
   tags[{t->type,unsigned(tag->component_idx)}].insert(btf__name_by_offset(types.image.data,t->name_off));
 }
 std::map<Function *,unsigned> checked;std::vector<Parameter> candidates;
 std::map<Function *,std::set<unsigned>> addresses;
 for(auto &[name,entry]:list.entries) {
  auto ids=types.image.find(BTF_KIND_FUNC,name);if(ids.size()!=1)continue;
  unsigned id=ids[0];auto *proto=types.image.type(types.image.type(id)->type);
  if(!proto || !btf_is_func_proto(proto))continue;
  auto *f=module->getFunction(name);
  if(!f || f->isVarArg() || f->getAddressSpace() ||
      (f->getCallingConv()!=CallingConv::C && f->getCallingConv()!=CallingConv::Fast) ||
      f->arg_size()!=btf_vlen(proto))continue;
  auto *scope=f->getSubprogram();auto *sig=scope?scope->getType():nullptr;
  if(!sig || sig->getTypeArray().size()!=f->arg_size()+1)continue;
  auto source=sig->getTypeArray();bool complete=objectParameterLayout(types,proto->type,dyn_cast_or_null<DIType>(source[0]));
  for(unsigned n=0;n<f->arg_size();++n)
   complete &= objectParameterLayout(types,btf_params(proto)[n].type,dyn_cast_or_null<DIType>(source[n+1]));
  if(!complete)continue;
  checked[f]=id;
  for(unsigned n=0;n<f->arg_size();++n) {
   if(!userPointer(types,btf_params(proto)[n].type) ||
       !userAddressType(dyn_cast_or_null<DIType>(source[n+1])))continue;
   auto existing=tags[{id,n}];
   bool seed=existing.count("arg:address"),conflict=false;
   for(auto &tag:existing)if(StringRef(tag).starts_with("arg:") && tag!="arg:address")conflict=true;
   if(conflict)continue;
   const auto *argument=f->getArg(n);
   if(!seed && (f->isDeclarationForLinker() || f->isInterposable() ||
       argument->hasNonNullAttr() || argument->getDereferenceableBytes() ||
       argument->getDereferenceableOrNullBytes() || argument->hasByValAttr() ||
       argument->hasStructRetAttr() || argument->hasInAllocaAttr() ||
       argument->hasPreallocatedAttr() || argument->hasAttribute(Attribute::ByRef)))continue;
   if(seed)addresses[f].insert(n);
   if(seed || !f->isDeclaration())candidates.push_back({f,id,n,0,seed});
  }
 }
 bool changed=true;unsigned round=0;
 while(changed) {
  changed=false;++round;
  for(auto &p:candidates) {
   if(p.seed || addresses[p.function].count(p.index))continue;
   auto supported=[&](const CallBase &call,unsigned argument) {
    auto *callee=call.getCalledFunction();
    return callee && checked.count(callee) && addresses[callee].count(argument) &&
      call.getFunctionType()==callee->getFunctionType() && call.getCallingConv()==callee->getCallingConv();
   };
   if(!native_set::forwardsUserAddress(*p.function->getArg(p.index),supported))continue;
   addresses[p.function].insert(p.index);p.round=round;changed=true;
  }
 }
 std::ofstream fragment(std::string(argv[4])+".def");json::Array rows;unsigned inferred=0;
 for(auto &p:candidates) {
  bool found=addresses[p.function].count(p.index);
  rows.push_back(json::Object{{"function",p.function->getName()},{"native_btf_id",int(p.functionId)},
    {"argument",int(p.index)},{"seed",p.seed},{"inferred",found && !p.seed},{"round",int(p.round)}});
  if(!found || p.seed)continue;
  fragment<<"NATIVE_ARG("<<p.function->getName().str()<<", "<<p.index<<", \"arg:address\")\n";
  if(btf__add_decl_tag(types.image.data,"arg:address",p.functionId,p.index)<0)return 4;
  ++inferred;
 }
 fragment.close();unsigned bytes=0;const void *raw=btf__raw_data(types.image.data,&bytes);if(!raw)return 4;
 std::ofstream output(std::string(argv[4])+".btf",std::ios::binary);output.write(static_cast<const char *>(raw),bytes);output.close();
 std::error_code ec;raw_fd_ostream report(argv[5],ec);if(ec)return 4;
 report<<json::Value(json::Object{{"inferred",int(inferred)},{"parameters",std::move(rows)},
   {"executable_changes",0},{"prototype_changes",0},{"binding_changes",0}})<<'\n';return 0;
}
