// SPDX-License-Identifier: GPL-2.0-only
// Test the whole-image preparation contract without changing executable IR.
#include "address_value_arguments.h"
#include "writable_source_record_arguments.h"
#include "../component_link/scalar_object_writers.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 2;}
  // Distinguish the compiler's inferred role from an explicit source object
  // contract. Owned fields remain excluded under either incoming role.
  for(StringRef name:{"inferred_copy","inferred_owned"})
    if(auto *function=module->getFunction(name))
      function->getArg(0)->addAttr(Attribute::get(context,"ebpfos.typed.object"));
  ebpfos::lowerAddressValueArguments(*module,true);
  ebpfos::markRecordWriterContracts(*module);
  // The normal object pass repeats inference after describing an output.
  // Adding a checked memory ABI must not invalidate the exact user-slot proof.
  auto *copy=module->getFunction("copy");
  if(!copy || !component_link::lowerScalarObjectWriters(*module))return 3;
  auto *destination=copy->getArg(0);
  auto *source=dyn_cast_or_null<DIType>(copy->getSubprogram()->getType()->getTypeArray()[1]);
  if(!ebpfos::writableSourceRecordArgument(*destination,source,true,{},true,true))return 3;
  if(ebpfos::lowerAddressValueArguments(*module,true))return 2;
  auto *function=module->getFunction("copy");
  if(!function || !function->getArg(1)->getType()->isPointerTy() ||
      function->getAttributes().getParamAttr(1,"ebpfos.address.value").getValueAsString()!="user" ||
      !function->getAttributes().hasParamAttr(0,"ebpfos.record.writer.extent"))return 2;
  if(verifyModule(*module,&errs()))return 2;
  std::error_code ec;raw_fd_ostream output(argv[2],ec,sys::fs::OF_None);
  if(ec)return 2;WriteBitcodeToFile(*module,output);return 0;
}
