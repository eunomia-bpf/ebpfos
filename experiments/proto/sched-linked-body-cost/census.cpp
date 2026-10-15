// SPDX-License-Identifier: GPL-2.0-only
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Dominators.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <fstream>
#include <set>
#include <string>
using namespace llvm;
static std::string clean(std::string s){for(char &c:s)if(c==','||c=='\n')c=';';return s;}
int main(int argc,char **argv){
 if(argc!=3)return 2;std::ifstream list(argv[2]);std::string name,id;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m){error.print(argv[0],errs());return 3;}
 outs()<<"id,function,signature,instructions,loads,stores,nonintrinsic_calls,loops,pointer_args,used_pointer_args,used_scalar_args,global_refs,callees,indirect_calls,declared_calls,native_boundary_calls,iterator_calls,inline_asm,inserted_null_checks,divisions,wide_muls,switch_cases,branches\n";
 while(list>>id>>name){auto *f=m->getFunction(name);if(!f||f->isDeclaration())return 4;
  unsigned n=0,loads=0,stores=0,calls=0,pointers=0,usedpointers=0,usedscalars=0,helpers=0,declared=0,native=0,iterators=0,assembly=0,nulls=0,divs=0,wide=0,cases=0,branches=0;std::set<std::string> callees,globals;
  for(auto &a:f->args()){if(a.getType()->isPointerTy()){pointers++;usedpointers+=!a.use_empty();}else usedscalars+=!a.use_empty();}
  for(auto &b:*f)for(auto &i:b){if(isa<DbgInfoIntrinsic>(i))continue;n++;loads+=isa<LoadInst>(i);stores+=isa<StoreInst>(i);nulls+=i.getName().starts_with("null.use");divs+=i.getOpcode()==Instruction::UDiv||i.getOpcode()==Instruction::SDiv||i.getOpcode()==Instruction::URem||i.getOpcode()==Instruction::SRem;wide+=i.getOpcode()==Instruction::Mul&&i.getType()->isIntegerTy(128);branches+=isa<BranchInst>(i);if(auto *s=dyn_cast<SwitchInst>(&i))cases+=s->getNumCases();
   if(auto *call=dyn_cast<CallBase>(&i)){if(call->isInlineAsm()){calls++;assembly++;callees.insert("inline_asm");}else if(auto *callee=call->getCalledFunction()){if(!callee->isIntrinsic()){calls++;declared+=callee->isDeclaration();native+=callee->getMetadata("ebpfos.native.entry")!=nullptr;iterators+=callee->isDeclaration()&&callee->getName().starts_with("bpf_iter_");callees.insert(callee->getName().str());}}else {calls++;helpers++;callees.insert("helper");}}
   for(Value *operand:i.operands())if(operand->getType()->isPointerTy())if(auto *g=dyn_cast<GlobalVariable>(getUnderlyingObject(operand)))globals.insert(g->getName().str());
  }
  DominatorTree dom(*f);LoopInfo loops(dom);std::string signature;raw_string_ostream s(signature);f->getFunctionType()->print(s);
  auto join=[](const std::set<std::string>&a){std::string r;for(const auto &v:a){if(!r.empty())r+=';';r+=v;}return r;};
  outs()<<id<<','<<name<<','<<clean(signature)<<','<<n<<','<<loads<<','<<stores<<','<<calls<<','<<loops.getLoopsInPreorder().size()<<','<<pointers<<','<<usedpointers<<','<<usedscalars<<','<<clean(join(globals))<<','<<clean(join(callees))<<','<<helpers<<','<<declared<<','<<native<<','<<iterators<<','<<assembly<<','<<nulls<<','<<divs<<','<<wide<<','<<cases<<','<<branches<<'\n';
 }
}
