// SPDX-License-Identifier: GPL-2.0-only
#include "../../tools/componentizer/idioms/image_nonnull_contracts.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc, char **argv) {
    if (argc != 3) return 2;
    LLVMContext context; SMDiagnostic error;
    auto module = parseIRFile(argv[1], error, context);
    if (!module) {error.print(argv[0], errs()); return 3;}
    ebpfos::ImageNonnullOptions options; options.completeImage = true;
    auto facts = ebpfos::inferImageNonnullArguments(*module, options);
    auto tags = ebpfos::describeImageNonnullArguments(*module, true);
    if (facts.inferred != 1 || tags != 1 || verifyModule(*module, &errs())) return 4;
    std::error_code failure; raw_fd_ostream output(argv[2], failure);
    if (failure) return 5;
    WriteBitcodeToFile(*module, output);
    outs() << "FIXTURE_IMAGE_NONNULL arguments=" << facts.inferred << " tags=" << tags << '\n';
}
