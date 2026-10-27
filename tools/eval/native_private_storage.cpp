// SPDX-License-Identifier: GPL-2.0-only
// Source storage-shape diagnostic. No alias, initializer or binding is granted.
#include "../componentizer/native_set/native_data.h"
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
using namespace llvm;
using namespace ebpfos::native_set;
int main(int argc,char **argv) {
 if(argc!=3){errs()<<"native-private-storage SOURCE_IR REPORT\n";return 2;}
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module){error.print(argv[0],errs());return 1;}
 json::Array rows;
 for(auto &global:module->globals()) {
  auto *source=nativeDataSource(global);if(!source)continue;
  auto before=nativeDataStorage(global),padding=nativeDataRecordPadding(global);
  rows.push_back(json::Object{{"variable",global.getName().str()},
   {"local",global.hasLocalLinkage()},{"readonly",global.isConstant()},
   {"storage",bool(before)},{"record_padding",bool(padding)},
   {"description",before?*before:""},{"padding_description",padding?*padding:""}});
 }
 std::error_code ec;raw_fd_ostream out(argv[2],ec,sys::fs::OF_Text);
 if(ec){errs()<<ec.message()<<"\n";return 1;}
 out<<formatv("{0:2}\n",json::Value(std::move(rows)));
}
