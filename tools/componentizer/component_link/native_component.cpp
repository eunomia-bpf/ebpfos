// SPDX-License-Identifier: GPL-2.0-only
// Package compiler-selected resident bodies as one ordinary libbpf object.
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/raw_ostream.h"
#include <linux/bpf.h>
#include <map>
#include <set>
using namespace llvm;
static json::Value read(const char *path) {
  auto bytes = MemoryBuffer::getFile(path);
  if (!bytes) report_fatal_error("cannot read native component input");
  auto value = json::parse((*bytes)->getBuffer());
  if (!value) report_fatal_error("invalid native component JSON");
  return std::move(*value);
}
static std::string text(const json::Object &object, StringRef key) {
  auto value = object.getString(key);
  if (!value || value->empty()) report_fatal_error("missing native component name");
  return value->str();
}
int main(int argc, char **argv) {
  if (argc != 4) {errs() << "native-component COMPONENT_JSON VERSIONS_JSON OUTPUT_BC\n";return 2;}
  auto componentValue = read(argv[1]), versionsValue = read(argv[2]);
  auto *component = componentValue.getAsObject(), *versions = versionsValue.getAsObject();
  if (!component || !versions) return 2;
  auto moduleName = text(*versions,"module");
  auto *generations = versions->getArray("versions");
  if (!generations || generations->size() != 1) {errs() << "one component generation required\n";return 2;}
  auto *generation = (*generations)[0].getAsObject();
  auto *entries = generation ? generation->getArray("entries") : nullptr;
  if (!entries) return 2;
  std::map<std::string,std::string> targets;
  for (auto &value : *entries) {
    auto *entry = value.getAsObject();if (!entry) return 2;
    if (!targets.emplace(text(*entry,"source"),text(*entry,"target")).second) {
      errs() << "duplicate native source member\n";return 2;
    }
  }
  std::set<std::string> members;
  for (auto key : {"members","entry_points"}) {
    auto *names = component->getArray(key);if (!names) return 2;
    for (auto &name : *names) {auto value = name.getAsString();if (!value) return 2;members.insert(value->str());}
  }
  std::set<std::string> supplied;for (auto &[name,target] : targets) supplied.insert(name);
  if (members.empty() || supplied != members) {errs() << "incomplete native component member set\n";return 2;}
  LLVMContext context;Module module("native component",context);
  module.setTargetTriple("bpfel");module.setDataLayout("e-m:e-p:64:64-i64:64-n32:64-S128");
  module.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  DIBuilder debug(module);auto *file = debug.createFile("native-component",".");
  debug.createCompileUnit(dwarf::DW_LANG_C11,file,"LLVM native component packager",false,"",0);
  auto *integer = debug.createBasicType("int",32,dwarf::DW_ATE_signed);
  auto *pointer = PointerType::getUnqual(context);
  auto *signature = FunctionType::get(Type::getInt32Ty(context),{pointer},false);
  unsigned index = 0;
  for (auto &[name,target] : targets) {
    auto *function = Function::Create(signature,GlobalValue::ExternalLinkage,"member"+std::to_string(index++),module);
    function->setSection("component.native/"+name+"/"+moduleName+":"+target);
    // Native libbpf loads zero instructions. This ELF root is a descriptor,
    // never an adapter to, or substitute for, the source-built native body.
    auto *contextType = debug.createPointerType(nullptr,64);
    auto *scope = debug.createFunction(file,function->getName(),function->getName(),file,1,
      debug.createSubroutineType(debug.getOrCreateTypeArray({integer,contextType})),
      1,DINode::FlagZero,DISubprogram::SPFlagDefinition);
    function->setSubprogram(scope);
    debug.createParameterVariable(scope,"ctx",1,file,1,contextType,true);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
    builder.SetCurrentDebugLocation(DILocation::get(context,1,1,scope));
    builder.CreateRet(builder.getInt32(0));
  }
  // A standard BTF map definition is sufficient: the loader obtains the real
  // operations layout from the native VAR, never from this placeholder.
  auto *mapType = StructType::create(context,{pointer,pointer,pointer,pointer},"component_operations_map");
  SmallVector<Metadata *,4> fields;
  unsigned fieldIndex = 0;
  for (auto [name,value] : {std::pair<const char *,unsigned>{"type",BPF_MAP_TYPE_OPERATIONS},
                           {"key_size",4},{"value_size",1},{"max_entries",1}}) {
    auto *array = debug.createArrayType(uint64_t(value)*32,32,integer,
      debug.getOrCreateArray({debug.getOrCreateSubrange(0,value)}));
    auto *member = debug.createMemberType(file,name,file,1,64,64,64*fieldIndex++,DINode::FlagZero,
      debug.createPointerType(array,64));fields.push_back(member);
  }
  auto *mapDebug = debug.createStructType(file,"component_operations_map",file,1,256,64,
    DINode::FlagZero,nullptr,debug.getOrCreateArray(fields));
  if (auto *tables = component->getArray("operations_tables")) for (auto &value : *tables) {
    auto *table = value.getAsObject();if (!table) return 2;
    auto path = table->getString("path");
    if (!path || !path->empty()) {errs() << "nested operations table needs native BTF support\n";return 2;}
    auto name = text(*table,"symbol");
    auto *global = new GlobalVariable(module,mapType,false,GlobalValue::ExternalLinkage,
      ConstantAggregateZero::get(mapType),name);
    global->setSection(".maps");global->setAlignment(Align(8));
    global->addDebugInfo(debug.createGlobalVariableExpression(file,name,name,file,1,mapDebug,false));
  }
  auto *license = ConstantDataArray::getString(context,"GPL");
  auto *global = new GlobalVariable(module,license->getType(),false,GlobalValue::ExternalLinkage,license,"LICENSE");
  global->setSection("license");debug.finalize();
  if (verifyModule(module,&errs())) return 2;
  std::error_code error;raw_fd_ostream output(argv[3],error);if (error) return 2;
  WriteBitcodeToFile(module,output);
}
