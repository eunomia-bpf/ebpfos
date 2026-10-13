// SPDX-License-Identifier: GPL-2.0-only
#include "../../tools/componentizer/idioms/image_nonnull_contracts.h"
#include "../../tools/componentizer/idioms/image_global_pointer_cells.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdlib>
using namespace llvm;
int main(int argc, char **argv) {
    if (argc < 3 || argc > 5) return 2;
    unsigned expected = argc >= 4 ? std::strtoul(argv[3], nullptr, 10) : 1;
    unsigned expectedTags = argc == 5 ? std::strtoul(argv[4], nullptr, 10) : 1;
    LLVMContext context; SMDiagnostic error;
    auto module = parseIRFile(argv[1], error, context);
    if (!module) {error.print(argv[0], errs()); return 3;}
    ebpfos::ImageNonnullOptions options; options.completeImage = true;
    ebpfos::ImageGlobalCellOptions cellOptions; cellOptions.completeImage = true;
    auto cells = ebpfos::collectImageGlobalPointerCells(*module, cellOptions);
    options.nonnullGlobalLoad = [&](const LoadInst &load) {
        return ebpfos::globalCellNonnullAt(load, cells);
    };
    auto facts = ebpfos::inferImageNonnullArguments(*module, options);
    auto tags = ebpfos::describeImageNonnullArguments(*module, true);
    for (const auto &cell : cells.cells)
        outs() << "GLOBAL_CELL name=" << cell.cell->getName()
               << " inferred=" << cell.inferred << " reason=" << cell.reason << '\n';
    if (facts.inferred != expected || tags != expectedTags || verifyModule(*module, &errs())) return 4;
    std::error_code failure; raw_fd_ostream output(argv[2], failure);
    if (failure) return 5;
    WriteBitcodeToFile(*module, output);
    outs() << "FIXTURE_IMAGE_NONNULL arguments=" << facts.inferred << " tags=" << tags
           << " global_cell_loads=" << cells.nonnullLoads.size() << '\n';
}
