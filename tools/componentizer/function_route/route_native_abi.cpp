// SPDX-License-Identifier: GPL-2.0-only
// Ask the normal native C frontend to lower exact BTF declarations. This
// compiler pass emits declarations, never Linux bodies or handwritten stubs.
#include "route_btf.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/MemoryBuffer.h"
#include <cstdarg>
#include <cstdlib>
using namespace llvm;
namespace {
static void print(void *context,const char *format,va_list args) {
  va_list copy;va_copy(copy,args);int size=vsnprintf(nullptr,0,format,copy);va_end(copy);
  if(size<0)report_fatal_error("BTF declaration formatting failed");
  std::vector<char> buffer(size+1);vsnprintf(buffer.data(),buffer.size(),format,args);
  *static_cast<raw_ostream*>(context)<<StringRef(buffer.data(),size);
}
struct NativeABI : PassInfoMixin<NativeABI> {
  PreservedAnalyses run(Module &,ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_ROUTE_BTF"),*names=std::getenv("EBPFOS_ROUTE_COHORT"),
      *target=std::getenv("EBPFOS_ROUTE_NATIVE_DECLARATIONS");
    if(!path || !names || !target)report_fatal_error("native ABI dictionary needs BTF, cohort and declaration output");
    ebpfos::BTF btf(path);if(!btf.data)report_fatal_error(Twine(btf.error));
    auto selection=MemoryBuffer::getFile(names);if(!selection)report_fatal_error("cannot read ABI cohort");
    std::error_code error;raw_fd_ostream out(target,error);
    if(error)report_fatal_error(Twine(error.message()));
    auto *dump=btf_dump__new(btf.data,print,&out,nullptr);
    if(libbpf_get_error(dump))report_fatal_error("cannot create BTF declaration emitter");
    out<<"/* BTF declarations only; the native frontend owns ABI lowering. */\n";
    // Emit the dictionary first: pointer-only typedefs can otherwise be
    // referenced without a definition. The API handles anonymous types,
    // arrays, unions, bitfields, tags and function pointers recursively.
    for(unsigned i=1;i<btf__type_cnt(btf.data);i++)
      if(btf_dump__dump_type(dump,i))report_fatal_error("cannot emit BTF type dictionary");
    SmallVector<StringRef> lines;(*selection)->getBuffer().split(lines,'\n');
    std::vector<std::string> functions;json::Object report;
    for(auto line:lines) {
      auto name=line.trim();if(name.empty())continue;
      auto ids=btf.find(BTF_KIND_FUNC,name);
      if(ids.size()!=1 || !ebpfos::identifier(name)) {report[name]="native_btf_function_unavailable";continue;}
      struct btf_dump_emit_type_decl_opts options{};
      options.sz=sizeof(options);std::string field=name.str();options.field_name=field.c_str();
      out<<"extern ";
      if(btf_dump__emit_type_decl(dump,btf.type(ids.front())->type,&options))
        report_fatal_error("cannot emit native BTF prototype");
      out<<";\n";functions.push_back(field);report[name]="declared";
    }
    // Force declarations into LLVM, without function bodies or invocation.
    out<<"void *ebpfos_native_abi_dictionary[] = {\n";
    for(auto &name:functions)out<<"(void *)&"<<name<<",\n";
    out<<"};\n";
    btf_dump__free(dump);outs()<<json::Value(std::move(report))<<'\n';
    return PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-route-native-abi",LLVM_VERSION_STRING,
    [](PassBuilder &builder){builder.registerPipelineParsingCallback(
      [](StringRef name,ModulePassManager &pm,ArrayRef<PassBuilder::PipelineElement>){
        if(name!="ebpfos-route-native-abi")return false;pm.addPass(NativeABI{});return true;
      });}};
}
