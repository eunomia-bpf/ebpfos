// SPDX-License-Identifier: GPL-2.0-only
// Read three actual canonical caller bodies; never materialize the full image.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
static std::string value(const Value &v){std::string s;raw_string_ostream out(s);v.print(out);return s;}
int main(int argc,char **argv){if(argc!=2)return 2;LLVMContext c;SMDiagnostic error;auto m=getLazyIRFileModule(argv[1],error,c,true);if(!m)return 3;json::Array rows;
 for(auto *name:{"vfs_read","vfs_llseek","vfs_fsync_range"}){auto *f=m->getFunction(name);if(!f)return 4;if(auto error=f->materialize()){errs()<<toString(std::move(error));return 5;}unsigned block=0;for(auto &bb:*f){unsigned instruction=0;for(auto &i:bb){if(auto *call=dyn_cast<CallBase>(&i);call && !call->isInlineAsm() && !isa<Function>(call->getCalledOperand()->stripPointerCasts())){json::Array args;for(auto *t:call->getFunctionType()->params()){std::string text;raw_string_ostream out(text);t->print(out);args.push_back(text);}auto *load=dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCasts());rows.push_back(json::Object{{"caller",name},{"block",int64_t(block)},{"instruction",int64_t(instruction)},{"calling_convention",int64_t(call->getCallingConv())},{"return_bits",int64_t(call->getType()->getIntegerBitWidth())},{"parameters",std::move(args)},{"called_value",value(*call->getCalledOperand())},{"field_address",load?value(*load->getPointerOperand()):""}});}instruction++;}block++;}}
 outs()<<formatv("{0:2}\n",json::Value(std::move(rows)));return 0;}
