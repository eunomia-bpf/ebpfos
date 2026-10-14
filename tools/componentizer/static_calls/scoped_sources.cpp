// SPDX-License-Identifier: GPL-2.0-only
// Scoped source diagnostics; unread bodies cannot establish image completeness.
#include "pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/ModuleSlotTracker.h"
#include <fstream>
int main(int argc,char **argv) {
 if(argc!=4)return 2;LLVMContext context;SMDiagnostic error;auto module=getLazyIRFileModule(argv[1],error,context);if(!module)return 2;
 if(auto e=module->materializeMetadata()){errs()<<toString(std::move(e));return 2;}
 std::ifstream input(argv[3]);if(!input)return 2;std::vector<std::string> names;std::set<std::string> selected;std::string name;
 while(std::getline(input,name)){if(name.empty() || !selected.insert(name).second)return 2;names.push_back(name);if(auto *f=module->getFunction(name))if(auto e=f->materialize()){errs()<<toString(std::move(e));return 2;}}
 std::vector<std::pair<Instruction *,SmallVector<Value *,8>>> originals;
 for(auto &name:names)if(auto*f=module->getFunction(name))for(auto &i:instructions(f))originals.push_back({&i,SmallVector<Value *,8>(i.operands())});
 Analysis analysis(*module,argv[2],false);IndirectAnalysis effects(analysis);json::Array functions,calls;ModuleSlotTracker slots(module.get());
 for(auto &name:names){auto *f=module->getFunction(name);if(!f || f->isDeclaration()){functions.push_back(json::Object{{"function",name},{"available",false}});continue;}
  if(verifyFunction(*f,&errs()))return 1;slots.incorporateFunction(*f);unsigned count=0,ordinal=0;
  for(auto &i:instructions(f)){++ordinal;auto *call=dyn_cast<CallBase>(&i);if(!call || call->isInlineAsm() || isa<Function>(call->getCalledOperand()->stripPointerCastsAndAliases()) || ebpfos::cpuSelectionSource(*call) || ebpfos::stockScalarHelperRead(*call))continue;
   auto *callee=call->getCalledOperand();
   ++count;auto row=analysis.site(call);row["callee"]=analysis.operand(callee);row["prototype"]=spelling(call->getFunctionType());
   if(auto *load=dyn_cast<LoadInst>(callee->stripPointerCastsAndAliases())){
    auto *root=getUnderlyingObject(load->getPointerOperand());row["kind"]="load";row["address"]=analysis.operand(load->getPointerOperand());row["root"]=analysis.operand(root);
    row["immutable"]=effects.immutableLoad(load);row["btf_object"]=analysis.objectType(load->getPointerOperand());
    if(auto *g=dyn_cast<GlobalVariable>(root)){row["root_kind"]="global";row["constant"]=g->isConstant();row["local"]=g->hasLocalLinkage();if(auto t=analysis.callbackTables.find(g);t!=analysis.callbackTables.end()){row["indexed_storage"]=t->second.indexedStorage;row["closed_storage"]=t->second.closedStorage;row["targets"]=int64_t(t->second.values.targets.size());}}
    else row["root_kind"]=isa<Argument>(root)?"argument":isa<CallBase>(root)?"call":isa<LoadInst>(root)?"load":isa<AllocaInst>(root)?"alloca":"other";
   }else row["kind"]=isa<Argument>(callee)?"argument":isa<PHINode>(callee)?"phi":isa<SelectInst>(callee)?"select":isa<CallBase>(callee)?"call":"other";
   std::set<IndirectAnalysis::Field> fields;std::set<Value *> active;effects.locate(callee,fields,active);json::Array origin;for(auto field:fields)origin.push_back(effects.name(field));row["fields"]=std::move(origin);
   if(fields.empty()) {json::Array nodes;std::set<Value *> seen;SmallVector<Value *,32> pending{callee};unsigned next=0;while(next<pending.size() && seen.size()<12){auto *v=pending[next++];if(!seen.insert(v).second)continue;std::string text;raw_string_ostream out(text);if(auto*i=dyn_cast<Instruction>(v))i->print(out,slots);else v->printAsOperand(out,false,slots);auto node=json::Object{{"value",analysis.operand(v)},{"definition",text}};for(auto entry:{std::pair<const char *,decltype(analysis.sourceViews)*>{"source_views",&analysis.sourceViews},{"effect_views",&analysis.effectSourceViews}}){json::Array views;auto found=entry.second->find(v);if(found!=entry.second->end())for(auto &view:found->second)views.push_back(json::Object{{"record",view.record},{"name",analysis.btf.name(view.record)},{"offset",view.offset}});node[entry.first]=std::move(views);}if(v->getType()->isPointerTy())node["object"]=analysis.objectType(v);if(auto*g=dyn_cast<GEPOperator>(v)){unsigned record=analysis.objectType(g->getPointerOperand());node["source_record"]=record;node["source_record_name"]=analysis.btf.name(record);node["safe"]=analysis.recordAddressSafe(v);if(!analysis.sourceTypes)analysis.sourceTypes=std::make_unique<ImageTypes>(argv[2],module->getDataLayout());node["storage_matches"]=record && matchesStorage(*analysis.sourceTypes,g->getSourceElementType(),record);}nodes.push_back(std::move(node));if(auto*i=dyn_cast<Instruction>(v))for(auto &op:i->operands())if(isa<Instruction>(op.get()) || isa<Argument>(op.get()))pending.push_back(op.get());}row["value_graph_truncated"]=next<pending.size();row["value_graph"]=std::move(nodes);}
   Flow flow;std::set<Value *> path;analysis.flow(callee,flow,path);row["flow_unknown"]=strings(flow.unknown);json::Array targets;for(auto *t:flow.targets)targets.push_back(t->getName());row["flow_targets"]=std::move(targets);calls.push_back(std::move(row));
  }
  functions.push_back(json::Object{{"function",name},{"available",true},{"calls",count}});
 }
 for(auto &entry:originals){if(entry.first->getNumOperands()!=entry.second.size())return 1;for(unsigned n=0;n<entry.second.size();++n)if(entry.first->getOperand(n)!=entry.second[n])return 1;}
 json::Array incomplete;for(auto*f:analysis.incompleteSourceInputs)incomplete.push_back(f->getName());
 outs()<<formatv("{0:2}\n",json::Value(json::Object{{"ir_operands_identical",true},{"incomplete_source_inputs",std::move(incomplete)},{"group_size",int64_t(names.size())},{"scope","selected group only; other bodies remain lazy; no completeness claim"},{"functions",std::move(functions)},{"calls",std::move(calls)}}));
}
