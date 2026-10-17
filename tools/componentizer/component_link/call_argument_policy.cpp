// SPDX-License-Identifier: GPL-2.0-only
// Compose a pure scalar policy with one existing checked stateful boundary.
// This checks the added code's effect shape; it is not a BPF verifier or a
// proof of the native boundary's semantic domain or shared-state invariants.
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/Operator.h"
#include "llvm/ADT/SmallPtrSet.h"
#include <functional>
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=9&&argc!=10){errs()<<"base.bc policy.bc root boundary argument output.bc report.json policy-name [--or-mask=MASK]\n";return 2;}
 LLVMContext c;SMDiagnostic diag;
 auto base=parseIRFile(argv[1],diag,c),policy=parseIRFile(argv[2],diag,c);
 if(!base||!policy){diag.print(argv[0],errs());return 1;}
 StripDebugInfo(*policy);
 auto *root=base->getFunction(argv[3]),*p=policy->getFunction(argv[8]);
 std::string refusal;unsigned index=0;StringRef arg(argv[5]);
 uint64_t allowed=0;bool bounded=argc==10;
 if(bounded){StringRef option(argv[9]);
  if(!option.consume_front("--or-mask=")||option.getAsInteger(0,allowed)||!allowed)
   refusal="invalid bounded bit mask";
 }
 if(arg.getAsInteger(10,index))refusal="invalid argument";
 if(!root||root->isDeclaration()||!p||p->isDeclaration())refusal="missing body";
 // Permit only total scalar SSA expressions and acyclic control flow. No
 // loads, stores, globals, calls, inline asm, division, poison, allocations,
 // synchronization, callbacks or pointer-valued operands enter the policy.
 unsigned instructions=0;
 if(p&&!p->isDeclaration()) {
  if(!p->getReturnType()->isIntegerTy())refusal="noninteger result";
  for(auto &a:p->args())if(!a.getType()->isIntegerTy())refusal="noninteger argument";
  SmallPtrSet<BasicBlock*,32> visiting,done;
  std::function<bool(BasicBlock*)> acyclic=[&](BasicBlock *b){
   if(visiting.contains(b))return false;if(done.contains(b))return true;
   visiting.insert(b);for(auto *s:successors(b))if(!acyclic(s))return false;
   visiting.erase(b);done.insert(b);return true;
  };
  if(!acyclic(&p->getEntryBlock()))refusal="policy loop";
  for(auto &b:*p)for(auto &i:b) {
   if(isa<DbgInfoIntrinsic>(i))continue;++instructions;
   bool good=isa<ReturnInst>(i)||isa<BranchInst>(i)||isa<SwitchInst>(i)||
    isa<PHINode>(i)||isa<SelectInst>(i)||isa<ICmpInst>(i)||
    isa<TruncInst>(i)||isa<ZExtInst>(i)||isa<SExtInst>(i);
   if(auto *binary=dyn_cast<BinaryOperator>(&i)) {
    unsigned op=binary->getOpcode();
    good=op==Instruction::Add||op==Instruction::Sub||op==Instruction::Mul||
     op==Instruction::And||op==Instruction::Or||op==Instruction::Xor;
    if(op==Instruction::Shl||op==Instruction::LShr||op==Instruction::AShr) {
     auto *shift=dyn_cast<ConstantInt>(binary->getOperand(1));
     good=shift&&shift->getZExtValue()<binary->getType()->getIntegerBitWidth();
    }
    if(auto *overflow=dyn_cast<OverflowingBinaryOperator>(binary))
     if(overflow->hasNoSignedWrap()||overflow->hasNoUnsignedWrap())good=false;
    if(auto *exact=dyn_cast<PossiblyExactOperator>(binary))if(exact->isExact())good=false;
   }
   if(!good)refusal="effectful or unsupported policy instruction";
   for(auto &operand:i.operands())
    if(!(isa<Instruction>(operand)||isa<Argument>(operand)||
         isa<ConstantInt>(operand)||isa<BasicBlock>(operand))||operand->getType()->isPointerTy())
     refusal="policy pointer/global/undefined operand";
  }
 }
 // A bounded-bit policy produces a constant from a declared set, not a
 // replacement argument. Select/PHI leaves must all fit the bit mask.
 // No symbolic evaluator or alternate BPF analysis is introduced here.
 if(bounded&&p&&!p->isDeclaration()){
  SmallPtrSet<Value*,32> active;
  std::function<bool(Value*)> fits=[&](Value *v){
   if(auto *k=dyn_cast<ConstantInt>(v))return k->getBitWidth()<=64&&!(k->getZExtValue()&~allowed);
   if(!active.insert(v).second)return false;
   bool okay=false;
   if(auto *s=dyn_cast<SelectInst>(v))okay=fits(s->getTrueValue())&&fits(s->getFalseValue());
   else if(auto *phi=dyn_cast<PHINode>(v)){
    okay=true;for(auto &incoming:phi->incoming_values())okay&=fits(incoming.get());
   }
   active.erase(v);return okay;
  };
  for(auto &block:*p)if(auto *ret=dyn_cast<ReturnInst>(block.getTerminator()))
   if(!ret->getReturnValue()||!fits(ret->getReturnValue()))refusal="policy output outside bounded bit mask";
 }
 CallBase *site=nullptr;unsigned matches=0;
 if(root)for(auto &b:*root)for(auto &i:b)if(auto *call=dyn_cast<CallBase>(&i))
  if(call->getCalledFunction()&&call->getCalledFunction()->getName()==argv[4]){site=call;++matches;}
 if(matches!=1)refusal="boundary must occur once in root";
 if(site&&p) {
  if(index>=site->arg_size()||p->arg_size()>site->arg_size()||p->getReturnType()!=site->getArgOperand(index)->getType())refusal="policy signature";
  else for(unsigned n=0;n<p->arg_size();++n)if(p->getArg(n)->getType()!=site->getArgOperand(n)->getType())refusal="policy signature";
 }
 // A pointer transport packet may be present in the native ABI. It cannot
 // enter a policy: callers must project scalar arguments before composition.
 std::error_code ec;raw_fd_ostream report(argv[7],ec);if(ec)return 1;
 json::Object row{{"root",argv[3]},{"boundary",argv[4]},{"argument",(int64_t)index},
  {"policy",argv[8]},{"policy_instructions",(int64_t)instructions},
  {"composition",bounded?"or-bounded-constant-bits":"replace-argument"},
  {"allowed_bits",std::to_string(allowed)},
  {"accepted",refusal.empty()},{"refusal",refusal},
  {"representation","root signature, types and existing instructions retained"},
  {"synchronization","policy has no state, locks, atomics or calls"},
  {"ownership_lifetimes","policy has no pointers or escaping values"},
  {"callbacks","policy has no calls, addresses or pointer values"},
  {"in_flight","existing task-entry quiescence and graph leases required"},
  {"migration_rollback","no representation change; existing task-view restore required"},
  {"unproved","native boundary acceptance of changed scalar and cross-version invariants"}};
 if(!refusal.empty()){report<<json::Value(std::move(row))<<'\n';errs()<<refusal<<'\n';return 1;}
 // Copy only this checked scalar body. Linking the whole input module could
 // otherwise introduce an unrelated definition or override a weak symbol.
 auto *copy=Function::Create(p->getFunctionType(),GlobalValue::InternalLinkage,
                            "__ebpfos_policy."+p->getName(),base.get());
 ValueToValueMapTy values;
 for(unsigned n=0;n<p->arg_size();++n)values[p->getArg(n)]=copy->getArg(n);
 SmallVector<ReturnInst*,8> returns;
 CloneFunctionInto(copy,p,values,CloneFunctionChangeType::DifferentModule,returns);
 copy->setDSOLocal(true);
 IRBuilder<> builder(site);SmallVector<Value*,8> args;
 for(unsigned n=0;n<copy->arg_size();++n)args.push_back(site->getArgOperand(n));
 auto *invoke=builder.CreateCall(copy,args,"component.policy");
 auto *original=site->getArgOperand(index);
 site->setArgOperand(index,bounded?builder.CreateOr(original,invoke,"component.policy.bits"):invoke);
 InlineFunctionInfo inlineInfo;auto result=InlineFunction(*invoke,inlineInfo);
 if(!result.isSuccess()||verifyModule(*base,&errs()))return 1;
 copy->eraseFromParent();raw_fd_ostream output(argv[6],ec,sys::fs::OF_None);if(ec)return 1;
 WriteBitcodeToFile(*base,output);report<<json::Value(std::move(row))<<'\n';return 0;
}
