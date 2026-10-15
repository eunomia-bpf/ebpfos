// SPDX-License-Identifier: GPL-2.0-only
// Describe actual argument producers and allocations; never changes the IR.
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/Module.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/Instructions.h>
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
using namespace llvm;
static std::string quoted(StringRef value){std::string s="\"";for(char c:value){if(c=='\"')s+='\"';s+=c;}return s+'\"';}
static std::string render(Value *v){std::string s;raw_string_ostream out(s);v->print(out);return s;}
int main(int argc,char **argv){if(argc!=4)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m){e.print(argv[0],errs());return 3;}std::error_code ec;raw_fd_ostream globals(argv[2],ec);if(ec)return 4;raw_fd_ostream calls(argv[3],ec);if(ec)return 4;
 globals<<"name,declaration,constant,section,type\n";for(auto &g:m->globals()){std::string type;raw_string_ostream text(type);g.getValueType()->print(text);globals<<quoted(g.getName())<<','<<g.isDeclaration()<<','<<g.isConstant()<<','<<quoted(g.getSection())<<','<<quoted(type)<<'\n';}
 calls<<"caller,callee,argument,producer,base,base_kind\n";
 for(auto &f:*m)if(!f.isDeclaration())for(auto &i:instructions(f))if(auto *call=dyn_cast<CallBase>(&i))if(auto *target=call->getCalledFunction())if(!target->isIntrinsic())for(unsigned n=0;n<call->arg_size();n++)if(call->getArgOperand(n)->getType()->isPointerTy()){
  auto *arg=call->getArgOperand(n);auto *base=getUnderlyingObject(arg);calls<<quoted(f.getName())<<','<<quoted(target->getName())<<','<<n<<','<<quoted(render(arg))<<','<<quoted(render(base))<<','<<quoted(isa<GlobalVariable>(base)?"global":isa<CallBase>(base)?"call":isa<Argument>(base)?"formal":"other")<<'\n';
 }
 return 0;
}
