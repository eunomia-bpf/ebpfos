// SPDX-License-Identifier: GPL-2.0-only
// Import the fixture's original native getter after source range analysis.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdlib>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 2;}
 auto *getter=module->getFunction("bpf_field_fixture_get");if(!getter)return 2;
 auto *source=getter->getSubprogram();if(!source)return 2;
 auto *signature=source->getType();auto *file=source->getFile();auto line=source->getLine();
 getter->deleteBody();getter->setLinkage(GlobalValue::ExternalLinkage);
 getter->setVisibility(GlobalValue::DefaultVisibility);
 getter->setSection(".ksyms");getter->setDSOLocal(false);
 DIBuilder debug(*module,true);
 getter->setSubprogram(debug.createFunction(file,getter->getName(),getter->getName(),file,
  line,signature,line,DINode::FlagPrototyped,DISubprogram::SPFlagZero));
 debug.finalize();
 if(!std::atoi(argv[3]))if(auto *facts=module->getNamedMetadata("ebpfos.field.ranges"))module->eraseNamedMetadata(facts);
 if(verifyModule(*module,&errs()))return 2;
 std::error_code error;raw_fd_ostream out(argv[2],error);if(error)return 2;
 WriteBitcodeToFile(*module,out);return 0;
}
