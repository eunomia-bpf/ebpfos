// SPDX-License-Identifier: GPL-2.0-only
// Read-only phase inventory; a section/use census never promotes a read.
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Operator.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include <set>
using namespace llvm;
int main(int argc,char**argv){
 if(argc<3)return 2;LLVMContext c;SMDiagnostic d;auto m=parseIRFile(argv[1],d,c);if(!m){d.print(argv[0],errs());return 1;}
 std::set<std::string>wanted;for(int i=2;i<argc;++i)wanted.insert(argv[i]);
 json::Array globals;unsigned memoryWrites=0;DenseMap<const Instruction *,unsigned>positions;
 for(auto&f:*m){unsigned site=0;for(auto&i:instructions(f)){positions[&i]=site++;if(isa<StoreInst>(i)||isa<AtomicRMWInst>(i)||isa<AtomicCmpXchgInst>(i)||isa<MemIntrinsic>(i))++memoryWrites;}}
 for(auto&global:m->globals()){
  if(!wanted.count(global.getName().str()))continue;
  json::Array terminals,writes;SmallVector<Value *,16>pending{&global};SmallPtrSet<Value *,32>seen;unsigned reads=0;bool limit=false;
  while(!pending.empty()){
   if(seen.size()>=10000){limit=true;break;}
   auto*v=pending.pop_back_val();if(!seen.insert(v).second)continue;
   for(auto*u:v->users()){
    if(auto*l=dyn_cast<LoadInst>(u);l&&l->getPointerOperand()==v){++reads;continue;}
    if(auto*s=dyn_cast<StoreInst>(u);s&&s->getPointerOperand()==v&&s->getValueOperand()!=v){
     auto*f=s->getFunction();writes.push_back(json::Object{{"function",f->getName().str()},{"instruction",positions[s]},{"kind","store"},{"section",f->getSection().str()},{"before_publication_proved",false}});continue;
    }
    if(isa<GEPOperator>(u)||isa<BitCastOperator>(u)||isa<PtrToIntOperator>(u)||isa<IntToPtrInst>(u)||isa<BinaryOperator>(u)||isa<PHINode>(u)||isa<SelectInst>(u)||(isa<ConstantExpr>(u)&&cast<ConstantExpr>(u)->getOpcode()==Instruction::IntToPtr)){pending.push_back(cast<Value>(u));continue;}
    if(isa<DbgInfoIntrinsic>(u)||isa<ICmpInst>(u))continue;
    json::Object terminal{{"reason","address_effect_or_publication_needs_proof"}};
    if(auto*i=dyn_cast<Instruction>(u)){terminal["function"]=i->getFunction()->getName().str();terminal["instruction"]=positions[i];terminal["opcode"]=i->getOpcodeName();terminal["section"]=i->getFunction()->getSection().str();if(auto*call=dyn_cast<CallBase>(i))if(auto*callee=call->getCalledFunction())terminal["callee"]=callee->getName().str();}
    else if(auto*g=dyn_cast<GlobalValue>(u))terminal["global"]=g->getName().str();
    else terminal["constant_user"]=isa<Constant>(u);
    terminals.push_back(std::move(terminal));
   }
  }
  globals.push_back(json::Object{{"global",global.getName().str()},{"constant",global.isConstant()},{"local",global.hasLocalLinkage()},{"section",global.getSection().str()},{"direct_reads",reads},{"direct_source_writes",std::move(writes)},{"address_terminals",std::move(terminals)},{"analysis_limit",limit},{"closed_read_fact",false}});
 }
 outs()<<json::Value(json::Object{{"selected",std::move(globals)},{"all_explicit_memory_writes",memoryWrites},{"module_assembly_bytes",m->getModuleInlineAsm().size()},{"read_promotions",0}})<<'\n';
}
