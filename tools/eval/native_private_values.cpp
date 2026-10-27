// SPDX-License-Identifier: GPL-2.0-only
// Conditional private initializer inventory; this does not grant an alias.
#include "../componentizer/native_set/native_public_initializer.h"
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
using namespace llvm;
using namespace ebpfos::native_set;
int main(int argc,char **argv) {
 if(argc!=4){errs()<<"native-private-values SOURCE_IR ORIGINAL_IR REPORT\n";return 2;}
 LLVMContext context;SMDiagnostic error;
 auto source=parseIRFile(argv[1],error,context),original=parseIRFile(argv[2],error,context);
 if(!source||!original){error.print(argv[0],errs());return 1;}
 json::Array rows;
 for(auto &global:source->globals()) {
  if(!nativeDataSource(global)||!nativeDataStorage(global))continue;
  auto *bound=original->getGlobalVariable(global.getName(),true);
  bool present=bound&&bound->hasInitializer();
  bool oldValue=present&&sameNativeConstant(global.getInitializer(),bound->getInitializer());
  bool candidate=present&&sameNativePublicConstant(global.getInitializer(),bound->getInitializer(),global,*bound);
  rows.push_back(json::Object{{"variable",global.getName().str()},
   {"local",global.hasLocalLinkage()},{"readonly",global.isConstant()},
   {"original_present",present},{"old_value",oldValue},{"candidate_value",candidate}});
 }
 std::error_code ec;raw_fd_ostream out(argv[3],ec,sys::fs::OF_Text);
 if(ec){errs()<<ec.message()<<"\n";return 1;}
 out<<formatv("{0:2}\n",json::Value(std::move(rows)));
}
