// SPDX-License-Identifier: GPL-2.0-only
// Discover component entry holders from original LLVM IR; describe their
// native attachment prototypes from the execution image's BTF. Read-only.
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/IR/Constants.h>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/Module.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/raw_ostream.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <fstream>
#include <map>
#include <set>
using namespace llvm;
struct Plan {
 Module &module; struct btf *types;
 std::set<std::string> members;
 std::map<std::string,int> variables;
 std::map<const Constant *,bool> membership;
 bool containsMember(const Constant *constant) {
  auto known=membership.find(constant);if(known!=membership.end())return known->second;
  bool found=false;
  if(auto *f=dyn_cast<Function>(constant->stripPointerCasts()))
   found=members.count(f->getName().str());
  else if(constant->getType()->isAggregateType())
   for(const auto &use:constant->operands())
    if(auto *child=dyn_cast<Constant>(use.get()))if(containsMember(child)){found=true;break;}
  membership[constant]=found;return found;
 }
 void emit(json::Object record) { outs()<<json::Value(std::move(record))<<'\n'; }
 void entry(const Function &function,StringRef origin,StringRef holder,
            StringRef slot,uint64_t offset) {
  if(!members.count(function.getName().str()))return;
  int id=btf__find_by_name_kind(types,function.getName().str().c_str(),BTF_KIND_FUNC);
  const btf_type *f=id>0?btf__type_by_id(types,id):nullptr;
  const btf_type *p=f?btf__type_by_id(types,f->type):nullptr;
  int result=p&&btf_is_func_proto(p)?(p->type?btf__resolve_type(types,p->type):0):-1;
  const btf_type *r=result>0?btf__type_by_id(types,result):nullptr;
  std::string kind=result==0?"void":r&&btf_is_int(r)?"integer":
                   r&&btf_is_enum(r)?"enum":r&&btf_is_enum64(r)?"enum64":r&&btf_is_ptr(r)?"pointer":"unresolved";
  emit(json::Object{{"kind","entry"},{"function",function.getName().str()},
   {"origin",origin.str()},{"holder",holder.str()},{"slot",slot.str()},
   {"byte_offset",int64_t(offset)},{"btf_function",id},
   {"btf_prototype",f?int64_t(f->type):0},
   {"arguments",p&&btf_is_func_proto(p)?int(btf_vlen(p)):-1},
   {"result",kind},{"replacement_result_supported",kind=="void"||
    ((kind=="integer"||kind=="enum"||kind=="enum64")&&r->size&&r->size<=8)}});
 }
 std::string field(StructType *structure,unsigned index,int id) {
  const auto *type=id>0?btf__type_by_id(types,id):nullptr;
  // LLVM and BTF must describe the same configured layout. Do not name a
  // slot from a different image's member ordinal.
  auto *layout=module.getDataLayout().getStructLayout(structure);
  bool matches=type&&btf_is_struct(type)&&btf_vlen(type)==structure->getNumElements()&&type->size==layout->getSizeInBytes();
  if(matches)for(unsigned i=0;i<btf_vlen(type);++i)
   if(btf_member_bit_offset(type,i)!=8*layout->getElementOffset(i)){matches=false;break;}
  if(matches)
   return btf__name_by_offset(types,btf_members(type)[index].name_off);
  return "index:"+std::to_string(index);
 }
 void initializer(const Constant *constant,StringRef holder,std::string path,uint64_t offset,int typeId=0) {
  if(auto *function=dyn_cast<Function>(constant->stripPointerCasts())) {
   entry(*function,"initializer",holder,path,offset);return;
  }
  // Follow only aggregate contents. A pointer to a second global is a holder
  // reference, not that global's embedded callback table.
  if(!constant->getType()->isAggregateType())return;
  auto *structure=dyn_cast<StructType>(constant->getType());
  const auto *type=typeId>0?btf__type_by_id(types,typeId):nullptr;
  for(unsigned i=0;i<constant->getNumOperands();++i) {
   auto *child=dyn_cast<Constant>(constant->getOperand(i));if(!child)continue;
   std::string name=structure?field(structure,i,typeId):std::to_string(i);
   uint64_t delta=structure?module.getDataLayout().getStructLayout(structure)->getElementOffset(i):
    i*module.getDataLayout().getTypeAllocSize(child->getType()).getFixedValue();
   int childId=0;
   if(type&&structure&&btf_is_struct(type)&&name.rfind("index:",0)!=0)childId=btf_members(type)[i].type;
   else if(type&&btf_is_array(type))childId=btf_array(type)->type;
   if(childId>0)childId=btf__resolve_type(types,childId);
   initializer(child,holder,path.empty()?name:path+"."+name,offset+delta,childId);
  }
 }
 void run() {
  errs()<<"entry plan: scan image variables and selected holders\n";
  // LLVM may merge unrelated structs having the same representation. Its
  // struct name cannot identify an operation table. Start from the unique
  // image variable's BTF type and carry that type through aggregate members.
  for(unsigned i=1;i<btf__type_cnt(types);++i) {
   auto *type=btf__type_by_id(types,i);if(!btf_is_var(type))continue;
   std::string name=btf__name_by_offset(types,type->name_off);
   if(variables.count(name))variables[name]=0;else variables[name]=i;
  }
  for(auto &global:module.globals())if(global.hasInitializer()&&containsMember(global.getInitializer()))
   initializer(global.getInitializer(),global.getName(),"",0,
    variables[global.getName().str()]>0?btf__resolve_type(types,btf__type_by_id(types,variables[global.getName().str()])->type):0);
  // Outside bodies are deliberately left lazy. This plan describes holders
  // and registrations, not closure or quiescence of every outside caller.
  emit(json::Object{{"kind","outside_callers_unscanned"},{"caller","outside component"}});
  errs()<<"entry plan: scan selected registrations and calls\n";
  for(auto &function:module)if(!function.isDeclaration()&&members.count(function.getName().str()))
   for(auto &block:function)for(auto &instruction:block) {
    if(auto *store=dyn_cast<StoreInst>(&instruction)) {
     auto *target=dyn_cast<Function>(store->getValueOperand()->stripPointerCasts());
     std::string destination;raw_string_ostream stream(destination);store->getPointerOperand()->printAsOperand(stream,false);
     if(target)entry(*target,"store",function.getName(),destination,0);
     auto *table=dyn_cast<GlobalVariable>(store->getValueOperand()->stripPointerCasts());
     if(table&&table->hasInitializer()&&containsMember(table->getInitializer()))
      emit(json::Object{{"kind","table_reference"},{"caller",function.getName().str()},
       {"source",table->getName().str()},{"destination",destination}});
    }
    auto *call=dyn_cast<CallBase>(&instruction);if(!call)continue;
    auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
    if(!callee) {
     if(members.count(function.getName().str())&&!call->isInlineAsm()) {
      std::string operand;raw_string_ostream stream(operand);call->getCalledOperand()->printAsOperand(stream,false);
      emit(json::Object{{"kind","unresolved_call"},{"caller",function.getName().str()},{"operand",operand}});
     }
     continue;
    }
    for(unsigned i=0;i<call->arg_size();++i)
     if(auto *target=dyn_cast<Function>(call->getArgOperand(i)->stripPointerCasts()))
      entry(*target,"callback_argument",function.getName(),callee->getName().str()+":"+std::to_string(i),0);
    // A copied operation table acquires another holder. Preserve this edge
    // even when the destination is a dynamically selected port.
    if(callee->getName().starts_with("llvm.memcpy")&&call->arg_size()>=2) {
     auto *source=dyn_cast<GlobalVariable>(getUnderlyingObject(call->getArgOperand(1)));
     bool known=source&&source->hasInitializer()&&containsMember(source->getInitializer());
     if(!known&&!members.count(function.getName().str()))continue;
     std::string destination;raw_string_ostream stream(destination);call->getArgOperand(0)->printAsOperand(stream,false);
     std::string from;raw_string_ostream fromStream(from);call->getArgOperand(1)->printAsOperand(fromStream,false);
     emit(json::Object{{"kind",known?"table_copy":"unresolved_copy"},{"caller",function.getName().str()},
      {"source",known?source->getName().str():from},{"destination",destination}});
    }
   }
 }
};
int main(int argc,char **argv) {
 if(argc!=4){errs()<<"usage: entry-plan original.bc execution-vmlinux members.txt\n";return 2;}
 LLVMContext context;SMDiagnostic error;
 auto module=getLazyIRFileModule(argv[1],error,context,true);
 if(!module){error.print(argv[0],errs());return 3;}
 auto *types=btf__parse(argv[2],nullptr);if(libbpf_get_error(types))return 4;
 Plan plan{*module,types,{}};std::ifstream names(argv[3]);std::string name;
 if(!names){btf__free(types);return 5;}
 while(std::getline(names,name))if(!name.empty())plan.members.insert(name);
 errs()<<"entry plan: materialize "<<plan.members.size()<<" selected functions\n";
 for(auto &function:*module)if(plan.members.count(function.getName().str()))
  if(auto failure=function.materialize()){errs()<<toString(std::move(failure))<<'\n';btf__free(types);return 6;}
 plan.run();btf__free(types);return 0;
}
