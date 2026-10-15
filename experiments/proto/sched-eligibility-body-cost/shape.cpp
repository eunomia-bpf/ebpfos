// SPDX-License-Identifier: GPL-2.0-only
// Recover a lowered signed product/compare; retain the complete wide path.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/IR/PatternMatch.h>
#include <llvm/Passes/PassBuilder.h>
#include <llvm/Transforms/InstCombine/InstCombine.h>
#include <llvm/Transforms/Scalar/ADCE.h>
#include <llvm/Transforms/Utils/ValueMapper.h>
#include <llvm/IR/DIBuilder.h>
using namespace llvm;
using namespace llvm::PatternMatch;

// Structural equality of pure, wrapping integer expressions. No algebraic
// assumption about a product-looking low half grants facts about its high half.
static bool equal(Value *a, Value *b, unsigned depth=0) {
 if(a==b)return true;
 if(depth>80||a->getType()!=b->getType())return false;
 auto *x=dyn_cast<Instruction>(a),*y=dyn_cast<Instruction>(b);
 if(!x||!y||x->getOpcode()!=y->getOpcode()||x->getNumOperands()!=y->getNumOperands())return false;
 if(x->mayReadOrWriteMemory()||y->mayReadOrWriteMemory()||isa<CallBase>(x)||isa<PHINode>(x))return false;
 // Overflow/exact flags would change the expression's definedness.
 if(auto *p=dyn_cast<OverflowingBinaryOperator>(x))if(p->hasNoSignedWrap()||p->hasNoUnsignedWrap())return false;
 if(auto *p=dyn_cast<OverflowingBinaryOperator>(y))if(p->hasNoSignedWrap()||p->hasNoUnsignedWrap())return false;
 bool same=true;for(unsigned i=0;i<x->getNumOperands();i++)same&=equal(x->getOperand(i),y->getOperand(i),depth+1);
 if(same)return true;
 return x->isCommutative()&&x->getNumOperands()==2&&equal(x->getOperand(0),y->getOperand(1),depth+1)&&equal(x->getOperand(1),y->getOperand(0),depth+1);
}
struct Product {ICmpInst *compare;Value *a,*b,*average;Instruction *first,*high;Value *low;};
static bool recognize(ICmpInst &cmp,Product &p) {
 if(cmp.getPredicate()!=ICmpInst::ICMP_SLE||!cmp.getOperand(0)->getType()->isIntegerTy(128))return false;
 Value *lo=nullptr,*hi=nullptr,*avg=nullptr;
 if(!match(cmp.getOperand(0),m_c_Or(m_ZExt(m_Value(lo)),m_Shl(m_ZExt(m_Value(hi)),m_SpecificInt(64))))||!match(cmp.getOperand(1),m_SExt(m_Value(avg)))||!avg->getType()->isIntegerTy(64))return false;
 Value *a=nullptr,*b=nullptr;if(!match(lo,m_Mul(m_Value(a),m_Value(b))))return false;
 Value *fa=nullptr,*fb=nullptr,*aa=nullptr,*bb=nullptr;
 if(!match(a,m_Trunc(m_Value(fa)))||!match(b,m_Trunc(m_Value(fb)))||!match(fa,m_Freeze(m_SExt(m_Value(aa))))||!match(fb,m_Freeze(m_SExt(m_Value(bb))))||!aa->getType()->isIntegerTy(64)||!bb->getType()->isIntegerTy(64))return false;
 // Reconstruct the compiler's entire four-part unsigned high product and
 // signed high-word correction, then match every node, operand and constant.
 auto *block=BasicBlock::Create(cmp.getContext(),"recognition.only",cmp.getFunction());IRBuilder<> ir(block);
 auto *al=ir.CreateAnd(a,ir.getInt64(0xffffffffULL)),*ah=ir.CreateLShr(a,32);
 auto *bl=ir.CreateAnd(b,ir.getInt64(0xffffffffULL)),*bh=ir.CreateLShr(b,32);
 auto *ll=ir.CreateMul(al,bl),*lh=ir.CreateMul(al,bh),*hl=ir.CreateMul(ah,bl),*hh=ir.CreateMul(ah,bh);
 auto *middle=ir.CreateAdd(ir.CreateLShr(ll,32),ir.CreateAdd(ir.CreateAnd(lh,ir.getInt64(0xffffffffULL)),ir.CreateAnd(hl,ir.getInt64(0xffffffffULL))));
 auto *unsignedHigh=ir.CreateAdd(hh,ir.CreateAdd(ir.CreateLShr(lh,32),ir.CreateAdd(ir.CreateLShr(hl,32),ir.CreateLShr(middle,32))));
 auto *signA=ir.CreateTrunc(ir.CreateLShr(fa,64),ir.getInt64Ty()),*signB=ir.CreateTrunc(ir.CreateLShr(fb,64),ir.getInt64Ty());
 auto *expected=ir.CreateAdd(unsignedHigh,ir.CreateAdd(ir.CreateMul(signA,b),ir.CreateMul(a,signB)));
 bool ok=equal(hi,expected);block->dropAllReferences();block->eraseFromParent();if(!ok)return false;
 // All partial products must be in one arithmetic-only suffix. These source
 // operands dominate that suffix; memory operations remain before the split.
 auto *first=dyn_cast<Instruction>(cmp.getOperand(1));if(!first||first->getParent()!=cmp.getParent())return false;
 for(auto &i:make_range(first->getIterator(),cmp.getIterator()))if(!isa<DbgInfoIntrinsic>(i)&&(i.mayReadOrWriteMemory()||isa<CallBase>(i)))return false;
 p={&cmp,aa,bb,avg,first,cast<Instruction>(hi),lo};return true;
}
// Sequence the two carry calculations so fewer partial products are live.
// Let B=2^32, a=a1*B+a0, b=b1*B+b0. Both t and w below fit u64:
// t=a1*b0+floor(a0*b0/B), w=(t mod B)+a0*b1.
// high(a*b)=a1*b1+floor(t/B)+floor(w/B), modulo 2^64.
static void reassociate(Product &p){
 auto *mul=cast<BinaryOperator>(p.low);auto *a=mul->getOperand(0),*d=mul->getOperand(1);
 auto *fa=cast<TruncInst>(a)->getOperand(0),*fd=cast<TruncInst>(d)->getOperand(0);
 IRBuilder<> b(p.high);b.SetCurrentDebugLocation(p.high->getDebugLoc());auto *mask=b.getInt64(0xffffffffULL);
 auto *al=b.CreateAnd(a,mask),*ah=b.CreateLShr(a,32),*dl=b.CreateAnd(d,mask),*dh=b.CreateLShr(d,32);
 auto *t=b.CreateAdd(b.CreateMul(ah,dl),b.CreateLShr(b.CreateMul(al,dl),32));
 auto *w=b.CreateAdd(b.CreateAnd(t,mask),b.CreateMul(al,dh));
 auto *high=b.CreateAdd(b.CreateMul(ah,dh),b.CreateAdd(b.CreateLShr(t,32),b.CreateLShr(w,32)));
 // Retain the actual source high words, including their existing freezes.
 auto *ha=b.CreateTrunc(b.CreateLShr(fa,64),b.getInt64Ty()),*hd=b.CreateTrunc(b.CreateLShr(fd,64),b.getInt64Ty());
 high=b.CreateAdd(high,b.CreateAdd(b.CreateMul(ha,d),b.CreateMul(a,hd)));p.high->replaceAllUsesWith(high);
}
static void fast(Product &p) {
 auto &f=*p.compare->getFunction();auto &c=f.getContext();auto *entry=p.first->getParent();
 auto *wide=entry->splitBasicBlock(p.first,"product.full.width");
 auto *merge=wide->splitBasicBlock(p.compare->getNextNode(),"product.result");
 IRBuilder<> guard(entry->getTerminator());guard.SetCurrentDebugLocation(p.compare->getDebugLoc());
 auto *a=guard.CreateFreeze(p.a),*d=guard.CreateFreeze(p.b);
 auto *shortBlock=BasicBlock::Create(c,"product.signed32",&f,wide);IRBuilder<> b(shortBlock);b.SetCurrentDebugLocation(p.compare->getDebugLoc());
 // A signed32 by signed32 product always fits signed64, including INT32_MIN
 // squared. This path uses exactly the same mathematical signed comparison.
 auto *result=b.CreateICmpSGE(p.average,b.CreateMul(a,d));b.CreateBr(merge);
 auto *phi=PHINode::Create(b.getInt1Ty(),2,"product.comparison",&*merge->begin());
 SmallVector<Use*,4> uses;for(auto &u:p.compare->uses())if(u.getUser()!=phi)uses.push_back(&u);for(auto *u:uses)u->set(phi);
 phi->addIncoming(p.compare,wide);phi->addIncoming(result,shortBlock);
 auto *old=entry->getTerminator();b.SetInsertPoint(old);
 auto *fitsA=b.CreateICmpEQ(a,b.CreateSExt(b.CreateTrunc(a,b.getInt32Ty()),b.getInt64Ty()));
 auto *fitsB=b.CreateICmpEQ(d,b.CreateSExt(b.CreateTrunc(d,b.getInt32Ty()),b.getInt64Ty()));
 b.CreateCondBr(b.CreateAnd(fitsA,fitsB),shortBlock,wide);old->eraseFromParent();
}
static Function *outline(Product &p) {
 auto &f=*p.compare->getFunction();auto &m=*f.getParent();auto &c=f.getContext();
 auto *helper=Function::Create(FunctionType::get(Type::getInt32Ty(c),{Type::getInt64Ty(c),Type::getInt64Ty(c),Type::getInt64Ty(c)},false),GlobalValue::ExternalLinkage,"__px2_signed_product_compare",m);
 helper->setSection(".text");helper->addFnAttr(Attribute::NoInline);
 ValueToValueMapTy map;map[p.average]=helper->getArg(0);map[p.a]=helper->getArg(1);map[p.b]=helper->getArg(2);
 auto *block=BasicBlock::Create(c,"entry",helper);IRBuilder<> b(block);SmallVector<Instruction*,64> region;
 for(auto i=p.first->getIterator();;i++){
  auto *old=&*i;if(!isa<DbgInfoIntrinsic>(old)){if(old->mayReadOrWriteMemory()||isa<CallBase>(old)||isa<PHINode>(old))report_fatal_error("non-arithmetic outline");auto *copy=old->clone();copy->setDebugLoc({});copy->dropDbgValues();b.Insert(copy);map[old]=copy;region.push_back(old);}
  if(old==p.compare)break;
 }
 for(auto &i:*block){for(auto &op:i.operands())if(!isa<Constant>(op.get())&&!map.count(op.get())&&!isa<Instruction>(op.get()))report_fatal_error("unexpected outline input");RemapInstruction(&i,map,RF_NoModuleLevelChanges|RF_IgnoreMissingLocals);}
 for(auto *old:region)for(auto *user:old->users())if(auto *use=dyn_cast<Instruction>(user))if(!isa<DbgInfoIntrinsic>(use)&&!is_contained(region,use)&&old!=p.compare)report_fatal_error("extra arithmetic live-out");
 b.CreateRet(b.CreateZExt(map[p.compare],b.getInt32Ty()));
 DIBuilder debug(m,true);auto *file=debug.createFile("signed-product-compare", ".");debug.createCompileUnit(dwarf::DW_LANG_C,file,"compiler arithmetic outlining prototype",false,"",0);
 auto *i64=debug.createBasicType("s64",64,dwarf::DW_ATE_signed),*i32=debug.createBasicType("int",32,dwarf::DW_ATE_signed);
 auto *sp=debug.createFunction(file,helper->getName(),helper->getName(),file,1,debug.createSubroutineType(debug.getOrCreateTypeArray({i32,i64,i64,i64})),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);helper->setSubprogram(sp);
 for(unsigned i=0;i<3;i++)debug.createParameterVariable(sp,"scalar"+Twine(i).str(),i+1,file,1,i64,true);debug.finalize();for(auto &i:*block)i.setDebugLoc(DILocation::get(c,1,1,sp));
 IRBuilder<> call(p.first);call.SetCurrentDebugLocation(p.compare->getDebugLoc());auto *value=call.CreateTrunc(call.CreateCall(helper,{p.average,p.a,p.b}),call.getInt1Ty());p.compare->replaceAllUsesWith(value);
 for(auto *old:reverse(region)){old->dropDbgValues();old->eraseFromParent();}return helper;
}
int main(int argc,char **argv) {
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m){error.print(argv[0],errs());return 3;}
 StringRef mode=argv[2];unsigned found=0;SmallVector<Function*,4> changed;SmallVector<Product,4> products;
 for(auto &f:*m)if(!f.isDeclaration()){
  SmallVector<ICmpInst*,4> comparisons;for(auto &i:instructions(f))if(auto *cmp=dyn_cast<ICmpInst>(&i))comparisons.push_back(cmp);
  for(auto *cmp:comparisons){Product p;if(!recognize(*cmp,p))continue;outs()<<f.getName()<<",signed64_product_compare\n";found++;products.push_back(p);changed.push_back(&f);}
 }
 if(found!=1)return 4;if(mode!="base"&&mode!="clean"&&mode!="fast"&&mode!="outlined"&&mode!="outline_control"&&mode!="reassoc"&&mode!="fast_reassoc")return 5;
 for(auto &p:products){if(mode=="reassoc"||mode=="fast_reassoc")reassociate(p);if(mode=="fast"||mode=="outlined"||mode=="fast_reassoc")fast(p);if(mode=="outlined"||mode=="outline_control")changed.push_back(outline(p));}
 if(mode!="base"){
  PassBuilder passes;LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;
  passes.registerLoopAnalyses(la);passes.registerFunctionAnalyses(fa);passes.registerCGSCCAnalyses(ca);passes.registerModuleAnalyses(ma);passes.crossRegisterProxies(la,fa,ca,ma);
  for(auto *f:changed){FunctionPassManager pm;pm.addPass(InstCombinePass());pm.addPass(ADCEPass());pm.run(*f,fa);}
 }
 if(verifyModule(*m,&errs()))return 6;std::error_code e;raw_fd_ostream out(argv[3],e);if(e)return 7;WriteBitcodeToFile(*m,out);return 0;
}
