#include "../../../tools/componentizer/component_link/unreachable_exits.h"
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/SourceMgr.h>

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    llvm::LLVMContext context;
    llvm::SMDiagnostic diagnostic;
    auto module = llvm::parseIRFile(argv[1], diagnostic, context);
    if (!module) { diagnostic.print(argv[0], llvm::errs()); return 3; }
    llvm::outs() << "UNREACHABLE_EXITS " << component_link::materializeUnreachableExits(*module) << '\n';
    if (llvm::verifyModule(*module, &llvm::errs())) return 4;
    std::error_code error;
    llvm::raw_fd_ostream output(argv[2], error);
    if (error) return 5;
    llvm::WriteBitcodeToFile(*module, output);
    return 0;
}
