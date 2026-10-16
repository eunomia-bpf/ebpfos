// SPDX-License-Identifier: GPL-2.0-only
// One host-only import cohort, derived from every published getter and the
// original source register interfaces. No original body or kernel is executed.
#include "../static_calls/pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include <fstream>
int main(int argc,char **argv) {
 if(argc!=7)return 2;
 LLVMContext context;SMDiagnostic error;auto original=getLazyIRFileModule(argv[1],error,context,true);if(!original)return 3;
 if(auto e=original->materializeMetadata())return 3;
 ebpfos::BTF types(argv[2]);if(!types.data)return 4;
 auto registry=checkedRegistrations(argv[4]);StringRef mode=argv[6];
 if(mode!="baseline" && mode!="arity" && mode!="contract" && mode!="layout")return 2;
 struct Item {std::string name;Function *source;unsigned id;};std::vector<Item> selected;json::Array skipped;
 for(auto &[name,entry]:registry.entries) {
  StringRef symbol=name;if(!symbol.consume_front("__ebpfos_function_ref_"))continue;
  auto *source=original->getFunction(symbol);auto ids=types.find(BTF_KIND_FUNC,symbol);
  if(!source || ids.size()!=1){skipped.push_back(json::Object{{"symbol",symbol},{"source_present",bool(source)},{"source_FUNC_count",ids.size()}});continue;}
  selected.push_back({symbol.str(),source,ids[0]});
 }
 std::set<unsigned> changedRecords;unsigned mutated=0;
 if(mode!="baseline")for(auto &item:selected) {
  auto id=types.type(item.id)->type;auto *p=types.type(id);if(!p || !btf_is_func_proto(p))return 5;
  unsigned result=p->type;std::vector<std::pair<std::string,unsigned>> params;
  for(unsigned i=0;i<btf_vlen(p);++i)params.push_back({btf__name_by_offset(types.data,btf_params(p)[i].name_off),btf_params(p)[i].type});
  if(mode=="layout") {
   bool changed=false;
   auto record=[&](unsigned type) {
    type=types.strip(type);auto *t=types.type(type);if(!t || !btf_is_ptr(t))return;
    type=types.strip(t->type);t=types.type(type);if(!t || (!btf_is_struct(t)&&!btf_is_union(t)))return;
    if(changedRecords.insert(type).second)const_cast<btf_type *>(t)->size+=8;changed=true;
   };
   record(result);for(auto &[name,type]:params)record(type);mutated+=changed;continue;
  }
  if(mode=="contract" && params.empty())continue;
  if(mode=="contract")params[0].first+="__sz";
  int next=btf__add_func_proto(types.data,result);if(next<1)return 5;
  for(auto &[name,type]:params)if(btf__add_func_param(types.data,name.c_str(),type))return 5;
  if(mode=="arity") {
   int word=btf__find_by_name_kind(types.data,"unsigned long long",BTF_KIND_INT);if(word<1)return 5;
   if(btf__add_func_param(types.data,"extra_source_argument",word))return 5;
  }
  const_cast<btf_type *>(types.type(item.id))->type=next;++mutated;
 }
 std::string sourcePath=argv[2];
 if(mode!="baseline") {
  sourcePath=std::string(argv[5])+".source.btf";unsigned bytes;auto *raw=btf__raw_data(types.data,&bytes);
  std::error_code ec;raw_fd_ostream out(sourcePath,ec);if(ec)return 6;out.write(static_cast<const char *>(raw),bytes);
 }
 Module module("complete-published-reference-imports",context);module.setDataLayout(original->getDataLayout());module.setTargetTriple(original->getTargetTriple());
 unsigned count=0;std::map<std::string,std::pair<StoreInst *,Function *>> uses;
 for(auto &item:selected) {
  auto *shape=item.source->getFunctionType();SmallVector<Type *> args(shape->params());
  if(mode=="arity")args.push_back(Type::getInt64Ty(context));
  auto *target=Function::Create(FunctionType::get(shape->getReturnType(),args,shape->isVarArg()),GlobalValue::ExternalLinkage,item.name,module);
  target->setCallingConv(item.source->getCallingConv());target->setAttributes(item.source->getAttributes());
  auto *caller=Function::Create(FunctionType::get(Type::getVoidTy(context),{PointerType::getUnqual(context)},false),GlobalValue::ExternalLinkage,"reference_case_"+std::to_string(count++),module);
  IRBuilder<> b(BasicBlock::Create(context,"entry",caller));
  uses[caller->getName().str()]={b.CreateStore(target,caller->getArg(0)),target};b.CreateRetVoid();
 }
 if(verifyModule(module,&errs()))return 7;
 CheckedIndirectLower lower;auto report=lower.lower(module,sourcePath.c_str(),argv[3],argv[4]);
 auto *rows=report.getArray("references");if(!rows || rows->size()!=uses.size())return 8;
 unsigned rewritten=0;
 for(auto &value:*rows) {
  auto *row=value.getAsObject();if(!row)return 8;
  auto name=row->getString("function"),status=row->getString("status");if(!name || !status)return 8;
  auto found=uses.find(name->str());if(found==uses.end())return 8;
  auto [store,target]=found->second;
  if(*status=="unchanged") {if(store->getValueOperand()!=target)return 8;}
  else if(*status=="typed_function_reference") {
   auto *pointer=dyn_cast<IntToPtrInst>(store->getValueOperand());
   auto *call=pointer ? dyn_cast<CallInst>(pointer->getOperand(0)):nullptr;
   if(!call || !call->getCalledFunction() ||
      call->getCalledFunction()->getName()!="__ebpfos_function_ref_"+target->getName().str())return 8;
   ++rewritten;
  } else return 8;
  uses.erase(found);
 }
 if(!uses.empty() || report.getInteger("advanced_addresses")!=rewritten)return 8;
 report["mode"]=mode;report["published_getters"]=count;report["mutated_source_contracts"]=mutated;
 report["operand_integrity_checks"]=count;
 report["skipped"]=std::move(skipped);report["original_bodies_executed"]=0;report["kvm"]=false;
 if(verifyModule(module,&errs()))return 7;
 std::error_code ec;raw_fd_ostream out(argv[5],ec);if(ec)return 6;out<<json::Value(std::move(report))<<'\n';return 0;
}
