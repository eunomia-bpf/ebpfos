// SPDX-License-Identifier: GPL-2.0-only
// Read-only entry-context graph. Unknown callbacks remain possible global entries.
#include "llvm/IR/Constants.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
#include <set>
#include <string>
#include <vector>
using namespace llvm;
namespace {
using Names = std::set<std::string>;
enum Context { Syscall=1, Ops=2, Interrupt=4, Worker=8, Timer=16, Other=32 };
struct Edge { std::string from,to,kind; bool cut=false; };
std::string typeName(Type *type) {
  auto *record=dyn_cast<StructType>(type);
  if(!record || !record->hasName())return "";
  auto name=record->getName(); name.consume_front("struct.");
  auto pieces=name.rsplit('.');
  if(!pieces.second.empty() && llvm::all_of(pieces.second,[](char c){return c>='0'&&c<='9';}))
    name=pieces.first;
  return name.str();
}
const std::map<std::string,std::string> owners{
  {"file_operations","file.f_op"},{"inode_operations","inode.i_op"},
  {"dentry_operations","dentry.d_op"},{"super_operations","super_block.s_op"},
  {"address_space_operations","address_space.a_ops"},
  {"vm_operations_struct","vm_area_struct.vm_ops"},{"seq_operations","seq_file.op"},
  {"pipe_buf_operations","pipe_buffer.ops"},{"proto_ops","socket.ops"},
  {"net_device_ops","net_device.netdev_ops"},{"ethtool_ops","net_device.ethtool_ops"}};
unsigned recordContext(StringRef name) {
  if(name=="work_struct" || name=="delayed_work")return Worker;
  if(name=="timer_list" || name=="hrtimer" || name=="hrtimer_clock_base")return Timer;
  if(name=="tasklet_struct" || name=="irqaction" || name=="irq_chip" ||
     name=="softirq_action" || name=="rcu_head")return Interrupt;
  if(name=="clock_event_device")return Interrupt|Timer;
  if(owners.count(name.str()) || name.ends_with("_ops") || name.ends_with("_operations"))return Ops;
  return Other;
}
bool dispatcher(StringRef name) {
  return name=="do_syscall_64" || name=="do_int80_emulation" || name=="do_fast_syscall_32" ||
         name=="x64_sys_call" || name=="x32_sys_call" || name=="ia32_sys_call";
}
std::string signature(FunctionType *type) {
  std::string name;raw_string_ostream out(name);type->print(out);return name;
}
std::string slot(Value *pointer) {
  pointer=pointer->stripPointerCasts();
  Value *base=pointer;
  while(auto *gep=dyn_cast<GEPOperator>(base))base=gep->getPointerOperand()->stripPointerCasts();
  if(auto *global=dyn_cast<GlobalVariable>(base)) {
    auto name=global->getName();
    if(name=="sys_call_table" || name=="ia32_sys_call_table" || name=="x32_sys_call_table")
      return "syscall_table:"+name.str();
  }
  auto *gep=dyn_cast<GEPOperator>(pointer);
  if(!gep)return "";
  Type *type=gep->getSourceElementType();std::string answer;
  auto it=gep->idx_begin();
  if(it==gep->idx_end())return "";
  ++it;
  for(;it!=gep->idx_end();++it) {
    if(auto *structure=dyn_cast<StructType>(type)) {
      auto *index=dyn_cast<ConstantInt>(it->get());
      if(!index || index->getZExtValue()>=structure->getNumElements())return "";
      auto name=typeName(structure);
      if(!name.empty())answer=name+":"+std::to_string(index->getZExtValue());
      type=structure->getElementType(index->getZExtValue());
    }else if(auto *array=dyn_cast<ArrayType>(type))type=array->getElementType();
    else break;
  }
  return answer;
}
void functions(Value *value,Names &out,std::set<Value *> &seen) {
  if(!seen.insert(value).second)return;
  value=value->stripPointerCastsAndAliases();
  if(auto *function=dyn_cast<Function>(value)) {
    if(!function->isIntrinsic())out.insert(function->getName().str());return;
  }
  if(isa<ConstantExpr>(value) || isa<ConstantAggregate>(value) ||
     isa<SelectInst>(value) || isa<PHINode>(value))
    for(auto &operand:cast<User>(value)->operands())functions(operand.get(),out,seen);
}
Names functions(Value *value) { Names names;std::set<Value *> seen;functions(value,names,seen);return names; }
json::Array strings(const Names &items) { json::Array out;for(auto &s:items)out.push_back(s);return out; }
struct Graph {
  Module &module;std::map<std::string,unsigned> roots;
  Names globalRoots,addressTaken,openSlots,syscallTargets;
  std::map<std::string,Names> pools,types;
  std::vector<Edge> edges;
  json::Array witnesses;
  std::map<std::string,unsigned> unresolved,assembly;
  std::map<std::string,std::string> definitions;
  Graph(Module &m):module(m){}
  void root(const std::string &name,unsigned context,const std::string &why,bool global) {
    roots[name]|=context;if(global)globalRoots.insert(name);
    witnesses.push_back(json::Object{{"function",name},{"context",context},{"global",global},{"evidence",why}});
  }
  void reference(Value *value,const std::string &field,const std::string &why,unsigned forced=0) {
    auto names=functions(value);
    auto record=StringRef(field).split(':').first;
    unsigned context=forced?forced:recordContext(record);
    bool owned=owners.count(record.str());
    for(auto &name:names) {
      addressTaken.insert(name);
      if(forced==Syscall)syscallTargets.insert(name);
      if(!field.empty())pools[field].insert(name);
      root(name,context,why,(context&(Interrupt|Worker|Timer|Other)) || (context==Ops && !owned));
    }
  }
  void initializer(Constant *value,const std::string &field,const std::string &global,unsigned forced=0) {
    if(isa<Function>(value->stripPointerCastsAndAliases())) {
      auto key=forced==Syscall?"syscall_table:"+global:field;
      reference(value,key,"global:"+global+":"+key,forced);return;
    }
    if(auto *aggregate=dyn_cast<ConstantAggregate>(value)) {
      auto name=typeName(value->getType());
      for(unsigned i=0;i<aggregate->getNumOperands();++i) {
        auto next=name.empty()?field:name+":"+std::to_string(i);
        initializer(cast<Constant>(aggregate->getOperand(i)),next,global,forced);
      }
    }else if(isa<ConstantExpr>(value))reference(value,field,"constant:"+global+":"+field,forced);
  }
  void scan() {
    for(auto &global:module.globals())if(global.hasInitializer()) {
      auto n=global.getName();unsigned context=(n=="sys_call_table" || n=="ia32_sys_call_table" || n=="x32_sys_call_table")?Syscall:0;
      initializer(global.getInitializer(),"",n.str(),context);
    }
    for(auto &alias:module.aliases()) {
      auto *value=alias.getAliaseeObject();
      if(auto *function=dyn_cast_or_null<Function>(value))
        edges.push_back({alias.getName().str(),function->getName().str(),"alias",false});
    }
    for(auto &function:module) {
      if(function.isIntrinsic())continue;
      auto name=function.getName().str();definitions[name]=function.isDeclaration()?"declaration":"definition";
      if(dispatcher(name))root(name,Syscall,"syscall entry before task-table selection",true);
      if(name=="common_interrupt" || name=="__do_softirq" || name=="do_softirq_own_stack" ||
         StringRef(name).starts_with("sysvec_") ||
         name=="default_do_nmi" || name=="do_nmi")root(name,Interrupt,"architecture/softirq entry",true);
      if(name=="kthread" || name=="worker_thread" || name=="process_one_work")root(name,Worker,"kernel thread/workqueue dispatcher",true);
      if(name=="run_timer_softirq" || name=="hrtimer_interrupt" || name=="hrtimer_run_queues")root(name,Timer,"timer dispatcher",true);
      if(name=="start_kernel" || name=="secondary_startup_64" || name=="cpu_startup_entry")root(name,Other,"boot/idle entry",true);
      for(auto &instruction:instructions(function)) {
        if(auto *store=dyn_cast<StoreInst>(&instruction)) {
          reference(store->getValueOperand(),slot(store->getPointerOperand()),"store:"+name+":"+slot(store->getPointerOperand()));
          auto field=slot(store->getPointerOperand());
          if(!field.empty() && store->getValueOperand()->getType()->isPointerTy() &&
             !isa<ConstantPointerNull>(store->getValueOperand()) && functions(store->getValueOperand()).empty())openSlots.insert(field);
        }
        auto *call=dyn_cast<CallBase>(&instruction);if(!call)continue;
        if(call->isInlineAsm()){++assembly[name];continue;}
        auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
        if(callee) {
          if(!callee->isIntrinsic())edges.push_back({name,callee->getName().str(),"direct",dispatcher(name)&&syscallTargets.count(callee->getName().str())!=0});
          auto target=callee->getName();
          for(unsigned i=0;i<call->arg_size();++i) {
            auto names=functions(call->getArgOperand(i));if(names.empty())continue;
            unsigned context=0;
            if((target=="kthread_create_on_node" || target=="kthread_create_on_cpu" || target=="kthread_run")&&i==0)context=Worker;
            if((target=="request_threaded_irq" || target=="request_any_context_irq")&&(i==1||i==2))context=Interrupt;
            if(target=="devm_request_threaded_irq"&&(i==2||i==3))context=Interrupt;
            if(target=="open_softirq"&&i==1)context=Interrupt;
            if((target=="call_rcu" || target=="call_rcu_hurry" || target=="tasklet_init" || target=="timer_setup" || target=="hrtimer_setup")&&i==1)
              context=target.starts_with("call_rcu")||target=="tasklet_init"?Interrupt:Timer;
            reference(call->getArgOperand(i),"","callback-argument:"+name+"->"+target.str()+":"+std::to_string(i),context);
          }
        }else {
          {
            std::string field;
            if(auto *load=dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCasts()))field=slot(load->getPointerOperand());
            if(!field.empty())edges.push_back({name,"@slot:"+field,"slot",false});
            // Slot closure is checked after all stores and initializers are scanned.
            else edges.push_back({name,"@type:"+signature(call->getFunctionType()),"type",false});
            ++unresolved[name];
          }
        }
      }
    }
    for(auto &function:module)if(!function.isIntrinsic() && function.hasAddressTaken()) {
      auto name=function.getName().str();
      if(!addressTaken.count(name))root(name,Other,"unclassified escaped function address",true);
      addressTaken.insert(name);
    }
    for(auto &name:addressTaken)if(auto *function=module.getFunction(name))types[signature(function->getFunctionType())].insert(name);
    // An empty slot cannot close a target set. Fall back to every escaped target
    // of the call type, using a separate virtual node to avoid a quadratic graph.
    for(auto &function:module)for(auto &instruction:instructions(function)) {
      auto *call=dyn_cast<CallBase>(&instruction);if(!call || call->isInlineAsm())continue;
      auto *load=dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCasts());if(!load)continue;
      auto field=slot(load->getPointerOperand());
      if(!field.empty() && (pools[field].empty() || openSlots.count(field)))edges.push_back({"@slot:"+field,"@type:"+signature(call->getFunctionType()),"open-slot",false});
    }
    for(auto &[field,targets]:pools)for(auto &target:targets)
      edges.push_back({"@slot:"+field,target,"slot-target",owners.count(StringRef(field).split(':').first.str())!=0 || StringRef(field).starts_with("syscall_table:")});
    for(auto &[type,targets]:types)for(auto &target:targets)edges.push_back({"@type:"+type,target,"type-target",false});
  }
  json::Object report() {
    json::Array nodes,links;
    for(auto &[name,definition]:definitions)nodes.push_back(json::Object{{"function",name},{"definition",definition},
      {"roots",roots[name]},{"global_root",globalRoots.count(name)!=0},{"address_taken",addressTaken.count(name)!=0},
      {"syscall_target",syscallTargets.count(name)!=0},
      {"indirect_sites",unresolved[name]},{"assembly_sites",assembly[name]}});
    for(auto &edge:edges)links.push_back(json::Object{{"from",edge.from},{"to",edge.to},{"kind",edge.kind},{"binding_cut",edge.cut}});
    json::Object owned;for(auto &[table,owner]:owners)owned[table]=owner;
    return json::Object{{"nodes",std::move(nodes)},{"edges",std::move(links)},{"root_evidence",std::move(witnesses)},
      {"object_tables",std::move(owned)},{"scope","LLVM direct calls plus exact field pools and escaped-function signature candidates; not points-to or object-ownership proof"}};
  }
};
}
int main(int argc,char **argv) {
  if(argc!=2){errs()<<"usage: binding-domains IMAGE.bc\n";return 2;}
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 1;}
  Graph graph(*module);graph.scan();outs()<<json::Value(graph.report())<<'\n';
}
