// Read source initialization and binding properties; no IR is rewritten.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 1;}
  std::error_code ec;raw_fd_ostream out(argv[2],ec);if(ec)return 1;
  out<<"global\tconstant\thas_initializer\tunique_initializer\tdeclaration_for_linker\tweak_for_linker\tinterposable\texternally_initialized\ttype\n";
  unsigned missing=0,open=0;
  for(auto &global:module->globals()) {
    bool absent=global.isConstant() && !global.hasInitializer();
    bool binding=global.hasInitializer() && (global.isDeclarationForLinker() || global.isWeakForLinker() ||
        global.isInterposable() || global.isExternallyInitialized());
    if(!absent && !binding)continue;
    missing+=absent;open+=binding;
    out<<global.getName()<<'\t'<<global.isConstant()<<'\t'<<global.hasInitializer()<<'\t'
        <<global.hasUniqueInitializer()<<'\t'<<global.isDeclarationForLinker()<<'\t'<<global.isWeakForLinker()<<'\t'
        <<global.isInterposable()<<'\t'<<global.isExternallyInitialized()<<'\t';
    global.getValueType()->print(out);out<<'\n';
  }
  outs()<<"missing_constant_initializers="<<missing<<" open_initializer_bindings="<<open<<'\n';return 0;
}
