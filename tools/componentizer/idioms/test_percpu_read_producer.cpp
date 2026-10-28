// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic controls for capability-producing reads versus writable storage.
#include "percpu_symbol_types.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 LLVMContext c;SMDiagnostic diagnostic;
 auto source=parseIRFile(argv[1],diagnostic,c);assert(source);
 unsigned checks=0;
 auto inspect=[&](const char *name,auto mutate,bool producer){
  auto m=CloneModule(*source);auto *g=m->getNamedGlobal("current_task");assert(g);
  mutate(*m,*g);x86_effects::bindCpuSymbols(*m,argv[2],/*pointerSlots=*/true);
  g=m->getNamedGlobal("current_task");
  if(!g)g=m->getNamedGlobal("unregistered_current_task");assert(g);
  assert(bool(g->getMetadata("ebpfos.percpu.pointer-producer"))==producer);
  // A source declaration/NULL initializer cannot establish native field rights.
  assert(!g->getMetadata("ebpfos.percpu.symbol"));
  assert(!g->getMetadata("ebpfos.percpu.area"));
  ++checks;outs()<<name<<",1\n";
 };
 outs()<<"case,passed\n";
 inspect("checked-read-no-template-initializer",[](Module&,GlobalVariable&g){g.setInitializer(nullptr);},true);
 inspect("checked-read-null-template",[](Module&,GlobalVariable&g){g.setInitializer(Constant::getNullValue(g.getValueType()));},true);
 inspect("missing-source-type-refuses",[](Module&,GlobalVariable&g){g.eraseMetadata(LLVMContext::MD_dbg);},false);
 inspect("constant-source-refuses",[](Module&,GlobalVariable&g){g.setConstant(true);},false);
 inspect("thread-local-source-refuses",[](Module&,GlobalVariable&g){g.setThreadLocalMode(GlobalVariable::GeneralDynamicTLSModel);},false);
 inspect("unrelated-section-refuses",[](Module&,GlobalVariable&g){g.setSection(".data");},false);
 inspect("forged-metadata-unrelated-symbol-refuses",[](Module&,GlobalVariable&g){
  g.setName("unregistered_current_task");
  g.setMetadata("ebpfos.percpu.pointer-producer",MDNode::get(g.getContext(),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(g.getContext()),1))));
 },false);
 inspect("wrong-storage-type-refuses",[](Module&m,GlobalVariable&g){
  auto *replacement=new GlobalVariable(m,Type::getInt64Ty(m.getContext()),false,GlobalValue::ExternalLinkage,nullptr,"changed");
  replacement->setSection(g.getSection());SmallVector<std::pair<unsigned,MDNode*>,8> nodes;g.getAllMetadata(nodes);
  for(auto [kind,node]:nodes)replacement->setMetadata(kind,node);
  g.replaceAllUsesWith(replacement);replacement->takeName(&g);g.eraseFromParent();
 },false);
 inspect("producer-repeat-revalidated",[&](Module&m,GlobalVariable&g){
  g.setInitializer(nullptr);x86_effects::bindCpuSymbols(m,argv[2],/*pointerSlots=*/true);g.setSection(".ksyms");
 },true);
 // Storage and field-authority consumers retain the original full-object
 // comparison. The assembly selection mode cannot weaken those callers.
 auto storage=CloneModule(*source);auto *global=storage->getNamedGlobal("current_task");assert(global);
 global->setInitializer(nullptr);x86_effects::bindCpuSymbols(*storage,argv[2]);
 assert(!global->getMetadata("ebpfos.percpu.pointer-producer"));
 assert(!global->getMetadata("ebpfos.percpu.symbol"));
 assert(!global->getMetadata("ebpfos.percpu.area"));
 ++checks;outs()<<"storage-import-keeps-full-target-comparison,1\n";
 assert(checks==10);return 0;
}
