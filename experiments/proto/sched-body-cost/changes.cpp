// SPDX-License-Identifier: GPL-2.0-only
// Two prototype compiler changes, selected only after measuring the baseline.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Transforms/Utils/Local.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Linker/Linker.h"
#include <set>
using namespace llvm;
static void renameScalar(Function &f,StringRef name){
 stripDebugInfo(f);f.setName(name);auto &m=*f.getParent();DIBuilder d(m);auto *file=d.createFile("paired-scheduler-body",".");d.createCompileUnit(dwarf::DW_LANG_C,file,"Compiler body comparison",false,"",0);auto *u64=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);SmallVector<Metadata*,5> types(5,u64);auto *sp=d.createFunction(file,name,name,file,1,d.createSubroutineType(d.getOrCreateTypeArray(types)),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);f.setSubprogram(sp);unsigned n=1;for(auto &a:f.args())d.createParameterVariable(sp,a.getName(),n++,file,1,u64,true);d.finalize();for(auto &bb:f)for(auto &i:bb)i.setDebugLoc(DILocation::get(f.getContext(),1,1,sp));
}
static bool pair(Module &base,std::unique_ptr<Module> candidate){
 auto *left=base.getFunction("body"),*right=candidate->getFunction("body");if(!left||!right)return false;renameScalar(*left,"body_base");renameScalar(*right,"body_opt");
 if(auto *used=candidate->getGlobalVariable("llvm.used"))used->eraseFromParent();if(auto *root=candidate->getFunction("root"))root->eraseFromParent();if(auto *g=candidate->getGlobalVariable("sched_license"))g->eraseFromParent();
 if(Linker::linkModules(base,std::move(candidate)))return false;auto *root=base.getFunction("root");root->deleteBody();IRBuilder<> b(BasicBlock::Create(base.getContext(),"entry",root));auto *first=BasicBlock::Create(base.getContext(),"baseline",root),*second=BasicBlock::Create(base.getContext(),"candidate",root);SmallVector<Value*,4> args;for(unsigned i=0;i<4;i++)args.push_back(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),root->getArg(0),i)));auto *which=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),root->getArg(0),4));b.CreateCondBr(b.CreateICmpEQ(which,b.getInt64(0)),first,second);b.SetInsertPoint(first);b.CreateRet(b.CreateTrunc(b.CreateCall(base.getFunction("body_base"),args),b.getInt32Ty()));b.SetInsertPoint(second);b.CreateRet(b.CreateTrunc(b.CreateCall(base.getFunction("body_opt"),args),b.getInt32Ty()));
 DIBuilder d(base);auto *file=d.createFile("paired-root",".");d.createCompileUnit(dwarf::DW_LANG_C,file,"Paired admission root",false,"",0);auto *u64=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned),*u32=d.createBasicType("unsigned",32,dwarf::DW_ATE_unsigned);auto *ptr=d.createPointerType(u64,64);auto *sp=d.createFunction(file,"root","root",file,1,d.createSubroutineType(d.getOrCreateTypeArray({u32,ptr})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);root->setSubprogram(sp);d.createParameterVariable(sp,"ctx",1,file,1,ptr,true);d.finalize();for(auto &bb:*root)for(auto &i:bb)i.setDebugLoc(DILocation::get(base.getContext(),1,1,sp));return true;
}
static BasicBlock *destination(BasicBlock *b){if(b->size()!=1)return nullptr;auto *br=dyn_cast<BranchInst>(b->getTerminator());return br&&br->isUnconditional()?br->getSuccessor(0):nullptr;}
static unsigned tables(Module &m){
 unsigned changed=0;SmallVector<SwitchInst*,8> sites;
 for(auto &f:m)for(auto &bb:f)if(auto *sw=dyn_cast<SwitchInst>(bb.getTerminator()))sites.push_back(sw);
 for(auto *sw:sites){unsigned count=sw->getNumCases();if(count<4||count>256)continue;auto *def=sw->getDefaultDest(),*join=destination(def);if(!join)continue;auto *phi=dyn_cast<PHINode>(&join->front());if(!phi||!phi->getType()->isIntegerTy()||phi->getNumIncomingValues()!=count+1)continue;
  if(isa<PHINode>(*std::next(phi->getIterator())))continue;
  unsigned keybits=sw->getCondition()->getType()->getIntegerBitWidth(),valuebits=phi->getType()->getIntegerBitWidth();
  if((keybits<64&&count>=(1ULL<<keybits))||(valuebits!=32&&valuebits!=64))continue;
  SmallVector<Constant*,64> values(count,nullptr);std::set<BasicBlock*> blocks;bool valid=true;
  for(auto entry:sw->cases()){auto *block=entry.getCaseSuccessor();auto *key=entry.getCaseValue();if(key->getValue().getActiveBits()>64||key->getZExtValue()>=count||block==def||!blocks.insert(block).second||destination(block)!=join||!block->getSinglePredecessor()||block->getSinglePredecessor()!=sw->getParent()){valid=false;break;}int index=phi->getBasicBlockIndex(block);auto *value=index>=0?dyn_cast<ConstantInt>(phi->getIncomingValue(index)):nullptr;if(!value){valid=false;break;}values[key->getZExtValue()]=value;}
  if(!valid||llvm::any_of(values,[](Constant *v){return !v;}))continue;
  auto *array=ConstantArray::get(ArrayType::get(phi->getType(),count),values);GlobalVariable *data=nullptr;
  for(auto &g:m.globals())if(g.isConstant()&&g.hasInitializer()&&g.getInitializer()==array&&g.hasLocalLinkage()){data=&g;break;}
  if(!data){data=new GlobalVariable(m,array->getType(),true,GlobalValue::InternalLinkage,array,"sched_constant_table");data->setAlignment(Align(phi->getType()->getIntegerBitWidth()/8));
   DIBuilder d(m);auto *file=d.createFile("constant-table-recovery",".");d.createCompileUnit(dwarf::DW_LANG_C,file,"Compiler constant-table recovery",false,"",0);unsigned bits=phi->getType()->getIntegerBitWidth();auto *element=d.createBasicType("unsigned_table_element",bits,dwarf::DW_ATE_unsigned);auto *range=d.getOrCreateSubrange(0,count);auto *type=d.createArrayType(count*bits,bits,element,d.getOrCreateArray({range}));data->addDebugInfo(d.createGlobalVariableExpression(file,data->getName(),data->getName(),file,1,type,true,true));d.finalize();
  }
  auto *f=sw->getFunction();auto *load_block=BasicBlock::Create(m.getContext(),"constant.lookup",f,join);IRBuilder<> b(load_block);b.SetCurrentDebugLocation(sw->getDebugLoc());auto *index=sw->getCondition();auto *ptr=b.CreateInBoundsGEP(array->getType(),data,{b.getInt32(0),index});auto *value=b.CreateLoad(phi->getType(),ptr);b.CreateBr(join);phi->addIncoming(value,load_block);
  b.SetInsertPoint(sw);auto *inside=b.CreateICmpULT(index,ConstantInt::get(index->getType(),count));b.CreateCondBr(inside,load_block,def);sw->eraseFromParent();removeUnreachableBlocks(*f);changed++;
 }
 return changed;
}
static unsigned shiftedUsers(Function &f){
 DominatorTree dom(f);SmallVector<BinaryOperator*,8> shifts;for(auto &bb:f)for(auto &i:bb)if(i.getOpcode()==Instruction::LShr)shifts.push_back(cast<BinaryOperator>(&i));unsigned changed=0;
 for(auto *shift:shifts){if(!shift->getType()->isIntegerTy())continue;auto *amount=dyn_cast<ConstantInt>(shift->getOperand(1));if(!amount||!amount->getZExtValue()||amount->getZExtValue()>=shift->getType()->getIntegerBitWidth())continue;unsigned bits=shift->getType()->getIntegerBitWidth(),n=amount->getZExtValue();APInt low=APInt::getLowBitsSet(bits,n);auto *old=shift->getOperand(0);SmallVector<Instruction*,16> users;
  for(auto *u:old->users())if(auto *i=dyn_cast<Instruction>(u))if(i!=shift&&dom.dominates(shift,i))users.push_back(i);
  for(auto *i:users){if(auto *cmp=dyn_cast<ICmpInst>(i)){auto *limit=dyn_cast<ConstantInt>(cmp->getOperand(1));if(cmp->getPredicate()!=ICmpInst::ICMP_ULT||cmp->getOperand(0)!=old||!limit||!(limit->getValue()&low).isZero())continue;cmp->setOperand(0,shift);cmp->setOperand(1,ConstantInt::get(f.getContext(),limit->getValue().lshr(n)));changed++;
   }else if(auto *mask=dyn_cast<BinaryOperator>(i)){if(mask->getOpcode()!=Instruction::And||mask->getOperand(0)!=old)continue;auto *value=dyn_cast<ConstantInt>(mask->getOperand(1));if(!value||!(value->getValue()&low).isZero())continue;bool zero_only=true;for(auto *u:mask->users()){auto *cmp=dyn_cast<ICmpInst>(u);if(!cmp||!cmp->isEquality()||!isa<ConstantInt>(cmp->getOperand(1))||!cast<ConstantInt>(cmp->getOperand(1))->isZero()){zero_only=false;break;}}if(!zero_only)continue;mask->setOperand(0,shift);mask->setOperand(1,ConstantInt::get(f.getContext(),value->getValue().lshr(n)));changed++;
   }
  }
 }
 return changed;
}
static unsigned factorWeightedSum(Function &f){
 SmallVector<WeakTrackingVH,16> sums;for(auto &bb:f)for(auto &i:bb)if(i.getOpcode()==Instruction::Add&&i.getType()->isIntegerTy())sums.push_back(&i);unsigned changed=0;
 for(auto &handle:sums){auto *sum=dyn_cast_or_null<BinaryOperator>(static_cast<Value*>(handle));if(!sum)continue;bool done=false;
  for(unsigned order=0;order<2&&!done;order++){auto *left=dyn_cast<BinaryOperator>(sum->getOperand(order)),*right=dyn_cast<BinaryOperator>(sum->getOperand(order^1));if(!left||!right||left==right||left->getOpcode()!=Instruction::Mul||right->getOpcode()!=Instruction::Mul)continue;
   for(unsigned side=0;side<2&&!done;side++){auto *difference=dyn_cast<BinaryOperator>(right->getOperand(side));if(!difference||difference->getOpcode()!=Instruction::Sub)continue;auto *constant=dyn_cast<ConstantInt>(difference->getOperand(0));if(!constant||!constant->getValue().isPowerOf2())continue;auto *x=difference->getOperand(1);Value *a=left->getOperand(0)==x?left->getOperand(1):left->getOperand(1)==x?left->getOperand(0):nullptr;if(!a)continue;auto *b=right->getOperand(side^1);IRBuilder<> at(sum);at.SetCurrentDebugLocation(sum->getDebugLoc());auto *delta=at.CreateSub(a,b,"weighted.difference");auto *scaled=at.CreateMul(x,delta);auto *shifted=at.CreateShl(b,ConstantInt::get(b->getType(),constant->getValue().logBase2()));auto *result=at.CreateAdd(scaled,shifted);sum->replaceAllUsesWith(result);sum->eraseFromParent();RecursivelyDeleteTriviallyDeadInstructions(left);RecursivelyDeleteTriviallyDeadInstructions(right);changed++;done=true;
   }
  }
 }
 return changed;
}
int main(int argc,char **argv){if(argc!=4&&argc!=5)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m){e.print(argv[0],errs());return 3;}unsigned changed=0;const char *output=argv[3];if(argc==5&&StringRef(argv[2])=="pair"){auto candidate=parseIRFile(argv[3],e,c);if(!candidate||!pair(*m,std::move(candidate)))return 4;changed=1;output=argv[4];}else if(StringRef(argv[2])=="table")changed=tables(*m);else if(StringRef(argv[2])=="shift"){for(auto &f:*m)if(!f.isDeclaration())changed+=shiftedUsers(f);}else if(StringRef(argv[2])=="factor"){for(auto &f:*m)if(!f.isDeclaration())changed+=factorWeightedSum(f);}else return 4;
 outs()<<"changed,"<<changed<<'\n';if(!changed)return 5;if(verifyModule(*m,&errs()))return 6;std::error_code ec;raw_fd_ostream out(output,ec);if(ec)return 7;WriteBitcodeToFile(*m,out);return 0;}
