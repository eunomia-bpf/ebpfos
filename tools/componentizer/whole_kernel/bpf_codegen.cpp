// SPDX-License-Identifier: GPL-2.0-only
#include "bpf_spill_layout.h"
#include "native_sequence_inputs.h"
#include "native_scalar_results.h"
#include "native_context_alignment.h"
#include "owned_types.h"
#include "field_ranges.h"
#include "readonly_results.h"
#include "null_results.h"
#include "typed_readonly_results.h"
#include "record_readonly_results.h"
#include "global_writes.h"
#include "../idioms/constant_copy_bytes.h"
#include "llvm/Analysis/TargetTransformInfo.h"
#include "llvm/CodeGen/MachineModuleInfo.h"
#include "llvm/CodeGen/Passes.h"
#include "llvm/CodeGen/TargetPassConfig.h"
#include "llvm/IR/LegacyPassManager.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/MC/TargetRegistry.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/TargetSelect.h"
#include "llvm/InitializePasses.h"
#include "llvm/IR/DiagnosticInfo.h"
#include "llvm/IR/DiagnosticPrinter.h"
#include "llvm/Support/ErrorHandling.h"
#include <cstdlib>
enum CodegenExit { InvocationFailure=2, InputFailure=3, TargetFailure=4,
                   OutputFailure=5, SelectionSetupFailure=6, PrinterSetupFailure=7,
                   BodyEmissionFailure=8 };
int main(int argc,char **argv) {
 if(argc==2 && (StringRef(argv[1])=="--version" || StringRef(argv[1])=="-version")) {
  cl::PrintVersionMessage();
  outs()<<"Target: bpf (modified upstream LLVM BPF target)\n";
  return 0;
 }
 StringRef input,outputPath,cpu="v4",stackLimit="32768";
 bool stackSizes=false;
 for(int i=1;i<argc;++i) {
  StringRef argument=argv[i];
  if(argument=="-mtriple=bpf" || argument=="-filetype=obj")continue;
  if(argument=="-stack-size-section"){stackSizes=true;continue;}
  if(argument.consume_front("-mcpu=")){cpu=argument;continue;}
  if(argument.consume_front("--bpf-stack-size=") || argument.consume_front("-bpf-stack-size=")) {
   stackLimit=argument;continue;
  }
  if(argument=="-o" && i+1<argc){outputPath=argv[++i];continue;}
  if(!argument.starts_with("-") && input.empty()){input=argument;continue;}
  errs()<<"unsupported codegen argument: "<<argv[i]<<'\n';return InvocationFailure;
 }
 if(input.empty() || outputPath.empty() || (cpu!="v3" && cpu!="v4")) {
  errs()<<"usage: bpf-codegen [-mtriple=bpf] [-mcpu=v3|v4] [-filetype=obj] [--bpf-stack-size=BYTES] INPUT.bc -o OUTPUT.o\n";return InvocationFailure;
 }
 LLVMInitializeBPFTargetInfo();LLVMInitializeBPFTarget();LLVMInitializeBPFTargetMC();
 LLVMInitializeBPFAsmPrinter();LLVMInitializeBPFAsmParser();
 // LLVM already supports larger frames. Its historical 512-byte policy
 // must not prevent emission of representable BPF stack offsets; the
 // receiving kernel enforces its configured per-frame and call-stack budget.
 auto *stackOption=cl::getRegisteredOptions().lookup("bpf-stack-size");
 if(!stackOption || stackOption->addOccurrence(0,"bpf-stack-size",stackLimit))return InvocationFailure;
 auto &registry=*PassRegistry::getPassRegistry();initializeCore(registry);initializeCodeGen(registry);
 bool failed=false;LLVMContext context;
 context.setDiagnosticHandlerCallBack([](const DiagnosticInfo &diagnostic,void *opaque){
  *static_cast<bool *>(opaque) |= diagnostic.getSeverity()==DS_Error;
  DiagnosticPrinterRawOStream printer(errs());diagnostic.print(printer);errs()<<'\n';
 },&failed,true);
 SMDiagnostic error;auto module=parseIRFile(input,error,context);
 if(!module){error.print(argv[0],errs());return InputFailure;}
 std::string message;auto *target=TargetRegistry::lookupTarget("bpf",message);
 if(!target){errs()<<message<<'\n';return TargetFailure;}
 TargetOptions options;
 options.EmitStackSizeSection=stackSizes;
 std::unique_ptr<TargetMachine> targetMachine(target->createTargetMachine("bpf",cpu,"",options,std::nullopt,std::nullopt,CodeGenOptLevel::Default));
 auto *machine=static_cast<LLVMTargetMachine *>(targetMachine.get());
 if(!Triple(module->getTargetTriple()).isBPF() || module->getDataLayout()!=machine->createDataLayout()) {
  errs()<<"BPF codegen requires the lowered target and data layout\n";return TargetFailure;
 }
 ebpfos::retainNativeContextSlotAlignment(*module);
 ebpfos::normalizeNarrowScalarResults(*module);
 ebpfos::markNativeSequenceInputs(*module);
 ebpfos::owned_types::emit(*module);
 ebpfos::field_ranges::emit(*module);
 for(Function &function:*module)if(!function.isDeclaration())
  ebpfos::lowerConstantByteCopies(function);
 ebpfos::describeReadonlyResults(*module);
 ebpfos::describeNullResults(*module);
 ebpfos::describeTypedReadonlyResults(*module);
 ebpfos::describeReadonlyRecordResults(*module);
 ebpfos::describeKernelGlobalWrites(*module);
 std::error_code ec;raw_fd_ostream output(outputPath,ec,sys::fs::OF_None);
 if(ec){errs()<<ec.message()<<'\n';return OutputFailure;}
 legacy::PassManager passes;passes.add(createTargetTransformInfoWrapperPass(machine->getTargetIRAnalysis()));
 auto *configuration=machine->createPassConfig(passes);
 configuration->setDisableVerify(false);
 configuration->insertPass(&StackSlotColoringID,new NaturalSpillAlignment());
 passes.add(configuration);
 auto *info=new MachineModuleInfoWrapperPass(machine);passes.add(info);
 if(configuration->addISelPasses())return SelectionSetupFailure;
 configuration->addMachinePasses();configuration->setInitialized();
 if(machine->addAsmPrinter(passes,output,nullptr,CodeGenFileType::ObjectFile,info->getMMI().getContext()))return PrinterSetupFailure;
 passes.add(createFreeMachineFunctionPass());
 // Expected backend rejections keep their diagnostic and normal body-error
 // status. Internal crashes remain crashes; output errors keep their status.
 ScopedFatalErrorHandler errors([](void *opaque,const char *reason,bool crash) {
  errs()<<"LLVM ERROR: "<<reason<<'\n';
  if(!crash)std::exit(static_cast<raw_fd_ostream *>(opaque)->has_error()?5:8);
 },&output);
 passes.run(*module);output.close();if(output.has_error()){sys::fs::remove(outputPath);return OutputFailure;}if(failed){sys::fs::remove(outputPath);return BodyEmissionFailure;}return 0;
}
