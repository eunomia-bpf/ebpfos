// SPDX-License-Identifier: GPL-2.0-only
// Read-only module-cut audit, including ordinary external compiled calls.
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/JSON.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include <fstream>
#include <set>
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=3)return 2;LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);
 if(!m){error.print(argv[0],errs());return 3;}
 std::ifstream in(argv[2]);std::set<std::string> outside,bad;std::string name;
 while(std::getline(in,name))outside.insert(name);
 for(auto &f:*m){
  if(!f.isDeclaration()&&outside.count(f.getName().str()))bad.insert(f.getName().str());
  for(auto &i:instructions(f))for(Value *operand:i.operands())
   if(auto *target=dyn_cast<Function>(operand->stripPointerCastsAndAliases());target&&
      target->getSection()!=".ksyms"&&outside.count(target->getName().str()))bad.insert(target->getName().str());
 }
 json::Array names;for(auto &n:bad)names.push_back(n);
 outs()<<json::Value(json::Object{{"outside_bodies",std::move(names)}})<<'\n';return 0;
}
