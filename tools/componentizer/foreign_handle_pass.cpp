// SPDX-License-Identifier: GPL-2.0
/* Lower accesses to non-owned objects to explicitly contracted L1 effects. */
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Module.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"

#include <cstdlib>
#include <fstream>
#include <map>
#include <set>
#include <sstream>
#include <vector>

using namespace llvm;

namespace {
struct Rule {
  std::string effect;
  bool returnsForeign = false;
};

struct Contract {
  std::map<std::pair<std::string, unsigned>, std::string> roots;
  std::map<std::tuple<std::string, std::string, std::string>, Rule> fields;
  std::map<std::string, Rule> calls;
  std::map<std::string, Rule> indices;
};

static Contract readContract(const char *path) {
  std::ifstream input(path);
  if (!input) report_fatal_error(Twine("cannot open foreign contract: ") + path);
  Contract contract;
  for (std::string line; std::getline(input, line);) {
    if (line.empty() || line[0] == '#') continue;
    SmallVector<StringRef, 6> cols;
    StringRef(line).split(cols, '\t');
    if (cols[0] == "root" && cols.size() == 4) {
      unsigned index;
      if (cols[2].getAsInteger(10, index))
        report_fatal_error("invalid foreign root argument index");
      contract.roots[{cols[1].str(), index}] = cols[3].str();
    } else if (cols[0] == "field" && (cols.size() == 5 || cols.size() == 6)) {
      contract.fields[{cols[1].str(), cols[2].str(), cols[3].str()}] =
          {cols[4].str(), cols.size() == 6 && cols[5] == "foreign"};
    } else if (cols[0] == "call" && (cols.size() == 3 || cols.size() == 4)) {
      contract.calls[cols[1].str()] =
          {cols[2].str(), cols.size() == 4 && cols[3] == "foreign"};
    } else if (cols[0] == "index" && cols.size() == 3) {
      contract.indices[cols[1].str()] = {cols[2].str(), true};
    } else {
      report_fatal_error(Twine("invalid foreign contract row: ") + line);
    }
  }
  return contract;
}

static StringRef className(Type *type) {
  auto *record = dyn_cast<StructType>(type);
  if (!record || !record->hasName()) return {};
  StringRef name = record->getName();
  if (name.starts_with("struct.")) name = name.drop_front(7);
  return name.take_until([](char c) { return c == '.'; });
}

static std::map<std::pair<std::string, unsigned>, std::string>
fieldNames(Module &module) {
  std::map<std::pair<std::string, unsigned>, std::string> names;
  DebugInfoFinder finder;
  finder.processModule(module);
  for (DIType *type : finder.types()) {
    auto *record = dyn_cast<DICompositeType>(type);
    if (!record || record->getTag() != dwarf::DW_TAG_structure_type) continue;
    StructType *irType = nullptr;
    for (StructType *candidate : module.getIdentifiedStructTypes())
      if (className(candidate) == record->getName() && !candidate->isOpaque()) {
        irType = candidate;
        break;
      }
    if (!irType) continue;
    const StructLayout *layout = module.getDataLayout().getStructLayout(irType);
    for (DINode *element : record->getElements()) {
      auto *member = dyn_cast<DIDerivedType>(element);
      if (!member || member->getTag() != dwarf::DW_TAG_member ||
          member->isBitField() ||
          member->getOffsetInBits() % 8 || member->getName().empty())
        continue;
      for (unsigned index = 0; index < irType->getNumElements(); ++index)
        if (layout->getElementOffset(index) == member->getOffsetInBits() / 8)
          names[{record->getName().str(), index}] = member->getName().str();
    }
  }
  return names;
}

static Value *asHandle(IRBuilder<> &builder, Value *value) {
  Type *i64 = builder.getInt64Ty();
  if (value->getType()->isPointerTy()) return builder.CreatePtrToInt(value, i64);
  if (value->getType()->isIntegerTy())
    return builder.CreateZExtOrTrunc(value, i64);
  report_fatal_error("foreign effect requires a scalar handle/value");
}

static Value *fromEffect(IRBuilder<> &builder, Value *value, Type *type) {
  if (type->isPointerTy()) return builder.CreateIntToPtr(value, type);
  if (type->isIntegerTy()) return builder.CreateTruncOrBitCast(value, type);
  report_fatal_error("foreign effect cannot return an aggregate");
}

class ForeignHandles : public PassInfoMixin<ForeignHandles> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_FOREIGN_CONTRACT");
    if (!path) return PreservedAnalyses::all();
    Contract contract = readContract(path);
    auto names = fieldNames(module);
    LLVMContext &ctx = module.getContext();
    Type *i64 = Type::getInt64Ty(ctx);
    std::set<Value *> foreign;
    for (Function &function : module)
      for (Argument &arg : function.args())
        if (contract.roots.count({function.getName().str(), arg.getArgNo()}))
          foreign.insert(&arg);

    // Propagate handle provenance through local aliases and helper calls.
    bool changed;
    do {
      changed = false;
      for (Function &function : module) {
        if (function.isDeclaration()) continue;
        for (Instruction &instruction : instructions(function)) {
          if (auto *gep = dyn_cast<GetElementPtrInst>(&instruction)) {
            if (foreign.count(gep->getPointerOperand()))
              changed |= foreign.insert(gep).second;
          } else if (auto *cast = dyn_cast<CastInst>(&instruction)) {
            if (foreign.count(cast->getOperand(0)))
              changed |= foreign.insert(cast).second;
          } else if (auto *load = dyn_cast<LoadInst>(&instruction)) {
            if (!load->getType()->isPointerTy()) continue;
            Value *ptr = load->getPointerOperand();
            if (foreign.count(ptr)) changed |= foreign.insert(load).second;
            if (isa<AllocaInst>(ptr))
              for (User *user : ptr->users())
                if (auto *store = dyn_cast<StoreInst>(user))
                  if (foreign.count(store->getValueOperand()))
                    changed |= foreign.insert(load).second;
          } else if (auto *call = dyn_cast<CallBase>(&instruction)) {
            Function *target = call->getCalledFunction();
            if (!target) continue;
            if (contract.calls.count(target->getName().str()) &&
                contract.calls.at(target->getName().str()).returnsForeign)
              changed |= foreign.insert(call).second;
            if (!target->isDeclaration())
              for (unsigned i = 0; i < call->arg_size() && i < target->arg_size(); ++i)
                if (foreign.count(call->getArgOperand(i)))
                  changed |= foreign.insert(target->getArg(i)).second;
          } else if (auto *phi = dyn_cast<PHINode>(&instruction)) {
            for (Value *incoming : phi->incoming_values())
              if (foreign.count(incoming))
                changed |= foreign.insert(phi).second;
          } else if (auto *select = dyn_cast<SelectInst>(&instruction)) {
            if (foreign.count(select->getTrueValue()) ||
                foreign.count(select->getFalseValue()))
              changed |= foreign.insert(select).second;
          }
        }
      }
    } while (changed);

    // Report the whole missing boundary before changing any IR. A contract
    // cannot silently turn an unreviewed kernel object access into a load.
    std::set<std::string> missing;
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      for (Instruction &instruction : instructions(function)) {
        if (auto *gep = dyn_cast<GetElementPtrInst>(&instruction)) {
          if (!foreign.count(gep->getPointerOperand())) continue;
          StringRef cls = className(gep->getSourceElementType());
          if (gep->getNumIndices() == 1) {
            auto *index = dyn_cast<ConstantInt>(gep->getOperand(1));
            if (index && index->isZero()) continue;
            if (cls.empty() || !contract.indices.count(cls.str()))
              missing.insert("index " + cls.str());
          } else if (gep->getNumIndices() == 2 &&
                     isa<ConstantInt>(gep->getOperand(2))) {
            bool nested = false;
            for (User *user : gep->users()) nested |= isa<GetElementPtrInst>(user);
            if (!nested) continue;
            unsigned index = cast<ConstantInt>(gep->getOperand(2))->getZExtValue();
            auto name = names.find({cls.str(), index});
            if (name == names.end() ||
                !contract.fields.count({cls.str(), name->second, "subobject"}))
              missing.insert("subobject " + cls.str() + "." +
                             (name == names.end() ? std::to_string(index) :
                                                    name->second));
          } else {
            missing.insert("gep " + cls.str());
          }
        } else if (auto *asCast = dyn_cast<CastInst>(&instruction)) {
          if (foreign.count(asCast->getOperand(0)) &&
              (isa<PtrToIntInst>(asCast) || isa<AddrSpaceCastInst>(asCast)))
            missing.insert("pointer cast " + function.getName().str());
        } else if (auto *load = dyn_cast<LoadInst>(&instruction)) {
          Value *ptr = load->getPointerOperand();
          if (!foreign.count(ptr)) continue;
          while (auto *cast = dyn_cast<CastInst>(ptr)) ptr = cast->getOperand(0);
          auto *gep = dyn_cast<GetElementPtrInst>(ptr);
          if (!gep || gep->getNumIndices() != 2 ||
              !isa<ConstantInt>(gep->getOperand(2))) {
            missing.insert("memory " + function.getName().str());
            continue;
          }
          StringRef cls = className(gep->getSourceElementType());
          unsigned index = cast<ConstantInt>(gep->getOperand(2))->getZExtValue();
          auto name = names.find({cls.str(), index});
          if (name == names.end())
            missing.insert("field " + cls.str() + ".#" +
                           std::to_string(index) + " read");
          else if (!contract.fields.count({cls.str(), name->second, "read"}))
            missing.insert("field " + cls.str() + "." + name->second + " read");
        } else if (auto *store = dyn_cast<StoreInst>(&instruction)) {
          Value *ptr = store->getPointerOperand();
          if (!foreign.count(ptr)) continue;
          while (auto *cast = dyn_cast<CastInst>(ptr)) ptr = cast->getOperand(0);
          auto *gep = dyn_cast<GetElementPtrInst>(ptr);
          if (!gep || gep->getNumIndices() != 2 ||
              !isa<ConstantInt>(gep->getOperand(2))) {
            missing.insert("memory " + function.getName().str());
            continue;
          }
          StringRef cls = className(gep->getSourceElementType());
          unsigned index = cast<ConstantInt>(gep->getOperand(2))->getZExtValue();
          auto name = names.find({cls.str(), index});
          if (name == names.end())
            missing.insert("field " + cls.str() + ".#" +
                           std::to_string(index) + " write");
          else if (!contract.fields.count({cls.str(), name->second, "write"}))
            missing.insert("field " + cls.str() + "." + name->second + " write");
        } else if (auto *call = dyn_cast<CallBase>(&instruction)) {
          bool crosses = false;
          for (Value *arg : call->args()) crosses |= foreign.count(arg);
          Function *target = call->getCalledFunction();
          if (!target) {
            if (crosses) missing.insert("indirect call " + function.getName().str());
          } else if (target->isDeclaration() && !target->isIntrinsic()) {
            if (crosses && !contract.calls.count(target->getName().str()))
              missing.insert("call " + target->getName().str());
          } else if (target->isIntrinsic() && crosses &&
                     !target->getName().starts_with("llvm.dbg.")) {
            missing.insert("intrinsic " + target->getName().str());
          }
        }
      }
    }
    if (!missing.empty()) {
      for (const std::string &site : missing)
        errs() << "foreign-handles: unmapped " << site << '\n';
      report_fatal_error(Twine("foreign contract is incomplete: ") +
                         Twine(missing.size()) + " kinds");
    }

    std::vector<Instruction *> erase;
    unsigned lowered = 0;
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      for (Instruction &instruction : instructions(function)) {
        IRBuilder<> builder(&instruction);
        if (auto *gep = dyn_cast<GetElementPtrInst>(&instruction)) {
          if (!foreign.count(gep->getPointerOperand())) continue;
          StringRef cls = className(gep->getSourceElementType());
          if (cls.empty()) report_fatal_error("foreign GEP lacks a record type");
          if (gep->getNumIndices() == 2 &&
              isa<ConstantInt>(gep->getOperand(2))) {
            bool nested = false;
            for (User *user : gep->users()) nested |= isa<GetElementPtrInst>(user);
            if (nested) {
              unsigned index = cast<ConstantInt>(gep->getOperand(2))->getZExtValue();
              auto name = names.find({cls.str(), index});
              auto rule = contract.fields.find(
                  {cls.str(), name->second, "subobject"});
              FunctionCallee effect = module.getOrInsertFunction(
                  rule->second.effect, i64, i64);
              cast<Function>(effect.getCallee())->setSection(".ksyms");
              Value *result = builder.CreateCall(
                  effect, {asHandle(builder, gep->getPointerOperand())});
              Value *replacement = builder.CreateIntToPtr(result, gep->getType());
              foreign.insert(replacement);
              gep->replaceAllUsesWith(replacement);
              erase.push_back(gep);
              ++lowered;
              continue;
            }
          }
          if (gep->getNumIndices() == 1) {
            if (auto *index = dyn_cast<ConstantInt>(gep->getOperand(1));
                index && index->isZero()) {
              gep->replaceAllUsesWith(gep->getPointerOperand());
              erase.push_back(gep);
              continue;
            }
            auto rule = contract.indices.find(cls.str());
            if (rule == contract.indices.end())
              report_fatal_error(Twine("unmapped foreign index: ") + cls);
            FunctionCallee effect = module.getOrInsertFunction(
                rule->second.effect, i64, i64, i64);
            cast<Function>(effect.getCallee())->setSection(".ksyms");
            Value *result = builder.CreateCall(
                effect, {asHandle(builder, gep->getPointerOperand()),
                         asHandle(builder, gep->getOperand(1))});
            Value *replacement = builder.CreateIntToPtr(result, gep->getType());
            foreign.insert(replacement);
            gep->replaceAllUsesWith(replacement);
            erase.push_back(gep);
            ++lowered;
          }
          continue;
        }
        auto *load = dyn_cast<LoadInst>(&instruction);
        auto *store = dyn_cast<StoreInst>(&instruction);
        if (load || store) {
          Value *ptr = load ? load->getPointerOperand() : store->getPointerOperand();
          if (!foreign.count(ptr)) continue;
          while (auto *cast = dyn_cast<CastInst>(ptr))
            ptr = cast->getOperand(0);
          auto *gep = dyn_cast<GetElementPtrInst>(ptr);
          if (!gep || gep->getNumIndices() != 2 ||
              !isa<ConstantInt>(gep->getOperand(2))) {
            errs() << "foreign-handles: unsupported: " << instruction << '\n';
            report_fatal_error("unmapped foreign memory access");
          }
          StringRef cls = className(gep->getSourceElementType());
          unsigned index = cast<ConstantInt>(gep->getOperand(2))->getZExtValue();
          auto name = names.find({cls.str(), index});
          if (name == names.end())
            report_fatal_error(Twine("missing DWARF foreign field: ") + cls);
          auto rule = contract.fields.find(
              {cls.str(), name->second, load ? "read" : "write"});
          if (rule == contract.fields.end())
            report_fatal_error(Twine("unmapped foreign field: ") + cls + "." +
                               name->second);
          Value *handle = asHandle(builder, gep->getPointerOperand());
          FunctionCallee effect;
          if (load) {
            effect = module.getOrInsertFunction(rule->second.effect, i64, i64);
            cast<Function>(effect.getCallee())->setSection(".ksyms");
            Value *result = builder.CreateCall(effect, {handle});
            load->replaceAllUsesWith(fromEffect(builder, result, load->getType()));
          } else {
            effect = module.getOrInsertFunction(rule->second.effect, i64, i64, i64);
            cast<Function>(effect.getCallee())->setSection(".ksyms");
            builder.CreateCall(effect, {handle,
                asHandle(builder, store->getValueOperand())});
          }
          erase.push_back(&instruction);
          ++lowered;
        } else if (auto *call = dyn_cast<CallInst>(&instruction)) {
          Function *target = call->getCalledFunction();
          bool crosses = false;
          for (Value *arg : call->args()) crosses |= foreign.count(arg);
          if (!target) {
            if (crosses) report_fatal_error("indirect foreign call is unmapped");
            continue;
          }
          if (!target->isDeclaration())
            continue;
          if (target->isIntrinsic()) {
            if (crosses && !target->getName().starts_with("llvm.dbg."))
              report_fatal_error("foreign intrinsic is unmapped");
            continue;
          }
          crosses |= contract.calls.count(target->getName().str());
          if (!crosses) continue;
          auto rule = contract.calls.find(target->getName().str());
          if (rule == contract.calls.end())
            report_fatal_error(Twine("unmapped foreign call: ") + target->getName());
          SmallVector<Value *, 8> args;
          SmallVector<Type *, 8> types;
          for (Value *arg : call->args()) {
            if (arg->getType()->isPointerTy() && foreign.count(arg))
              arg = asHandle(builder, arg);
            args.push_back(arg);
            types.push_back(arg->getType());
          }
          Type *ret = call->getType()->isVoidTy() ? i64 : call->getType();
          if (ret->isPointerTy()) ret = i64;
          FunctionCallee effect = module.getOrInsertFunction(
              rule->second.effect, FunctionType::get(ret, types, false));
          cast<Function>(effect.getCallee())->setSection(".ksyms");
          Value *result = builder.CreateCall(effect, args);
          if (!call->getType()->isVoidTy())
            call->replaceAllUsesWith(fromEffect(builder, result, call->getType()));
          erase.push_back(call);
          ++lowered;
        }
      }
    }
    for (Instruction *instruction : erase) instruction->eraseFromParent();
    do {
      changed = false;
      for (Function &function : module) {
        if (function.isDeclaration()) continue;
        std::vector<GetElementPtrInst *> dead;
        for (Instruction &instruction : instructions(function))
          if (auto *gep = dyn_cast<GetElementPtrInst>(&instruction))
            if (foreign.count(gep) && gep->use_empty()) dead.push_back(gep);
        for (GetElementPtrInst *gep : dead) {
          gep->eraseFromParent();
          changed = true;
        }
      }
    } while (changed);
    errs() << "foreign-handles: lowered " << lowered << " sites\n";
    return lowered ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-foreign-handles", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "ebpfos-foreign-handles") return false;
                  passes.addPass(ForeignHandles());
                  return true;
                });
          }};
}
