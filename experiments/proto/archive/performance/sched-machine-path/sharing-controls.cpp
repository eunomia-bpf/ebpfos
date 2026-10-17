// SPDX-License-Identifier: GPL-2.0-only
#include "tools/componentizer/idioms/shared_scalar_calls.h"
#include <llvm/IRReader/IRReader.h>
#include <llvm/Transforms/Utils/Cloning.h>
#include <llvm/Support/SourceMgr.h>
using namespace llvm;
using namespace ebpfos::shared_scalar_detail;
#include <llvm/Support/ModRef.h>
int main(int argc,char **argv){
 if(argc!=2)return 2;LLVMContext c;SMDiagnostic error;auto source=parseIRFile(argv[1],error,c);if(!source)return 3;unsigned total=0;
 auto run=[&](const char *name,auto edit,unsigned expected){auto m=CloneModule(*source);edit(*m);unsigned n=find(*m).size();outs()<<name<<','<<(n==expected)<<','<<n<<'\n';total++;if(n!=expected)exit(4);};
 auto index=[](Module &m){return m.getFunction("__ebpfos_scalar_computation.nr_running.1");};
 auto next=[](Module &m){return m.getFunction("__ebpfos_scalar_computation.nr_running");};
 outs()<<"control,passed,pairs\n";
 run("original_five_pairs",[](Module &){},5);
 run("effectful_function_refuses",[&](Module &m){index(m)->setMemoryEffects(MemoryEffects::unknown());},4);
 run("throwing_function_refuses",[&](Module &m){index(m)->removeFnAttr(Attribute::NoUnwind);},4);
 run("possibly_nonterminating_refuses",[&](Module &m){next(m)->removeFnAttr(Attribute::WillReturn);},4);
 run("different_increment_refuses",[&](Module &m){auto *r=cast<ReturnInst>(next(m)->front().getTerminator());cast<Instruction>(r->getReturnValue())->setOperand(1,ConstantInt::get(Type::getInt64Ty(c),2));},4);
 run("different_expression_refuses",[&](Module &m){for(auto &i:instructions(next(m)))if(i.getOpcode()==Instruction::Xor){i.setOperand(1,ConstantInt::get(Type::getInt64Ty(c),3));break;}},4);
 run("different_overflow_flags_refuse",[&](Module &m){for(auto &i:instructions(next(m)))if(i.getOpcode()==Instruction::LShr){cast<BinaryOperator>(&i)->setIsExact(true);break;}},4);
 run("wide_intermediate_refuses",[&](Module &m){auto *r=cast<ReturnInst>(index(m)->front().getTerminator());cast<Instruction>(r->getReturnValue())->setOperand(0,index(m)->getArg(0));r=cast<ReturnInst>(next(m)->front().getTerminator());cast<Instruction>(r->getReturnValue())->setOperand(0,next(m)->getArg(0));},4);
 run("different_arguments_refuse",[&](Module &m){for(auto &i:instructions(m.getFunction("nr_running")))if(auto *call=dyn_cast<CallInst>(&i))if(call->getCalledFunction()==next(m))call->setArgOperand(0,ConstantInt::get(Type::getInt64Ty(c),255));},4);
 outs()<<"total,"<<total<<'\n';return 0;
}
