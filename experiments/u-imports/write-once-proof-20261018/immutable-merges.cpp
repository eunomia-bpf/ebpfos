// SPDX-License-Identifier: GPL-2.0-only
// Read-only inventory of exact immutable initializer reads behind SSA merges.
#include "llvm/ADT/ScopeExit.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Operator.h"
#include "llvm/Analysis/ConstantFolding.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include <set>
using namespace llvm;
static bool data(Constant *v,SmallPtrSetImpl<Constant *> &seen) {
 if(!seen.insert(v).second)return false;
 if(isa<ConstantPointerNull>(v)||isa<GlobalVariable>(v))return true;
 auto *e=dyn_cast<ConstantExpr>(v);return e&&(e->getOpcode()==Instruction::GetElementPtr||e->getOpcode()==Instruction::BitCast)&&data(cast<Constant>(e->getOperand(0)),seen);
}
static bool match(Value *v,APInt off,Type *type,const DataLayout &dl,SmallPtrSetImpl<Value *> &path,unsigned &budget,bool &merged,std::set<std::string>&globals) {
 if(!budget || !path.insert(v).second)return false;--budget;
 auto pop=make_scope_exit([&]{path.erase(v);});
 if(auto*g=dyn_cast<GlobalVariable>(v)) {
  if(!g->isConstant()||!g->hasDefinitiveInitializer()||g->isThreadLocal()||g->getAddressSpace())return false;
  auto*c=ConstantFoldLoadFromConstPtr(g,type,off,dl);SmallPtrSet<Constant *,8>seen;
  if(!c || (type->isPointerTy()?!data(c,seen):!isa<ConstantInt>(c)))return false;
  globals.insert(g->getName().str());return true;
 }
 if(auto*g=dyn_cast<GEPOperator>(v)){APInt delta(64,0);if(g->getPointerAddressSpace()||!g->accumulateConstantOffset(dl,delta))return false;return match(g->getPointerOperand(),off+delta,type,dl,path,budget,merged,globals);}
 if(auto*b=dyn_cast<BitCastOperator>(v))return match(b->getOperand(0),off,type,dl,path,budget,merged,globals);
 if(auto*s=dyn_cast<SelectInst>(v)){merged=true;return match(s->getTrueValue(),off,type,dl,path,budget,merged,globals)&&match(s->getFalseValue(),off,type,dl,path,budget,merged,globals);}
 if(auto*p=dyn_cast<PHINode>(v)){merged=true;for(auto&x:p->incoming_values())if(!match(x,off,type,dl,path,budget,merged,globals))return false;return p->getNumIncomingValues()!=0;}
 return false;
}
int main(int argc,char**argv){LLVMContext c;SMDiagnostic d;auto m=argc==2?parseIRFile(argv[1],d,c):nullptr;if(!m){d.print(argv[0],errs());return 1;}json::Array rows;unsigned loads=0;
 for(auto&f:*m){unsigned site=0;for(auto&i:instructions(f)){unsigned pc=site++;auto*l=dyn_cast<LoadInst>(&i);if(!l)continue;++loads;if(l->isVolatile()||l->isAtomic()||l->getPointerAddressSpace()||!(l->getType()->isPointerTy()||l->getType()->isIntegerTy()))continue;
  bool merged=false;unsigned budget=64;SmallPtrSet<Value *,16>path;std::set<std::string>globals;if(!match(l->getPointerOperand(),APInt(64,0),l->getType(),m->getDataLayout(),path,budget,merged,globals)||!merged)continue;
  json::Array names;for(auto&n:globals)names.push_back(n);std::string ir;raw_string_ostream out(ir);l->print(out);out.flush();rows.push_back(json::Object{{"function",f.getName().str()},{"instruction",pc},{"globals",std::move(names)},{"load",ir}});
 }}outs()<<json::Value(json::Object{{"loads",loads},{"matches",std::move(rows)}})<<'\n';}
