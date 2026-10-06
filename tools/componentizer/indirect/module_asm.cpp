// SPDX-License-Identifier: GPL-2.0-only
// Decode return and register-preserving assembly wrappers with MC before the cut.
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/PassManager.h"
#include "llvm/MC/MCAsmBackend.h"
#include "llvm/MC/MCAsmInfo.h"
#include "llvm/MC/MCCodeEmitter.h"
#include "llvm/MC/MCContext.h"
#include "llvm/MC/MCDisassembler/MCDisassembler.h"
#include "llvm/MC/MCInst.h"
#include "llvm/MC/MCInstrInfo.h"
#include "llvm/MC/MCObjectFileInfo.h"
#include "llvm/MC/MCObjectWriter.h"
#include "llvm/MC/MCParser/MCAsmParser.h"
#include "llvm/MC/MCParser/MCTargetAsmParser.h"
#include "llvm/MC/MCRegisterInfo.h"
#include "llvm/MC/MCStreamer.h"
#include "llvm/MC/MCSubtargetInfo.h"
#include "llvm/MC/TargetRegistry.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/TargetSelect.h"
#include "llvm/IR/InstIterator.h"
#include "runtime_constants.h"
#include "../plan/asm_stack_call.h"
#include <set>

using namespace llvm;

namespace {
// ELF relocations can modify an instruction even when their first byte is
// before the function. Decode only extents unaffected by any relocation.
static unsigned relocationBytes(uint64_t type) {
  switch (type) {
  case ELF::R_X86_64_NONE: return 0;
  case ELF::R_X86_64_8: case ELF::R_X86_64_PC8: return 1;
  case ELF::R_X86_64_16: case ELF::R_X86_64_PC16: return 2;
  case ELF::R_X86_64_PC32: case ELF::R_X86_64_GOT32:
  case ELF::R_X86_64_PLT32: case ELF::R_X86_64_GOTPCREL:
  case ELF::R_X86_64_32: case ELF::R_X86_64_32S:
  case ELF::R_X86_64_TLSGD: case ELF::R_X86_64_TLSLD:
  case ELF::R_X86_64_DTPOFF32: case ELF::R_X86_64_GOTTPOFF:
  case ELF::R_X86_64_TPOFF32: case ELF::R_X86_64_GOTPC32:
  case ELF::R_X86_64_SIZE32: case ELF::R_X86_64_GOTPC32_TLSDESC:
  case ELF::R_X86_64_GOTPCRELX: case ELF::R_X86_64_REX_GOTPCRELX: return 4;
  case ELF::R_X86_64_64: case ELF::R_X86_64_GLOB_DAT:
  case ELF::R_X86_64_JUMP_SLOT: case ELF::R_X86_64_RELATIVE:
  case ELF::R_X86_64_DTPMOD64: case ELF::R_X86_64_DTPOFF64:
  case ELF::R_X86_64_TPOFF64: case ELF::R_X86_64_PC64:
  case ELF::R_X86_64_GOTOFF64: case ELF::R_X86_64_GOT64:
  case ELF::R_X86_64_GOTPCREL64: case ELF::R_X86_64_GOTPC64:
  case ELF::R_X86_64_GOTPLT64: case ELF::R_X86_64_PLTOFF64:
  case ELF::R_X86_64_SIZE64: case ELF::R_X86_64_IRELATIVE: return 8;
  case ELF::R_X86_64_TLSDESC: return 16;
  // COPY has a symbol-dependent extent; TLSDESC_CALL may be relaxed by the
  // linker. Unknown or non-data effects cannot establish unchanged opcodes.
  default: return ~0u;
  }
}

// Execute the wrapper's register/stack effects symbolically. A C call may
// clobber caller-saved registers, but a save/restore wrapper must return every
// GPR and SP to its original value. Accept no other reachable machine effect.
static Function *preservedCall(Module &module, const object::ObjectFile &object,
    object::section_iterator section, uint64_t start, ArrayRef<uint8_t> code,
    MCDisassembler &decoder, const MCInstrInfo &instructions,
    const MCRegisterInfo &registers,
    const std::map<uint64_t, Function *> *nativeTargets = nullptr) {
  const char *names[] = {"RAX", "RCX", "RDX", "RSI", "RDI", "R8", "R9", "R10",
                        "R11", "RBX", "RBP", "R12", "R13", "R14", "R15", "RSP"};
  std::map<std::string, int> values;
  for (unsigned i = 0; i < std::size(names); ++i) values[names[i]] = i;
  SmallVector<int> stack;
  Function *callee = nullptr;
  unsigned usedRelocations = 0;
  for (uint64_t offset = 0; offset < code.size();) {
    MCInst inst;
    uint64_t length = 0;
    if (decoder.getInstruction(inst, length, code.drop_front(offset),
                               start + offset, nulls()) != MCDisassembler::Success ||
        !length || length > code.size() - offset || inst.getFlags()) return nullptr;
    StringRef opcode = instructions.getName(inst.getOpcode());
    auto reg = [&](unsigned operand) -> std::string {
      if (operand >= inst.getNumOperands() || !inst.getOperand(operand).isReg()) return "";
      return registers.getName(inst.getOperand(operand).getReg());
    };
    if (opcode == "CALL64pcrel32" && !callee && length == 5) {
      for (const auto &relocations : object.sections()) {
        auto relocated = relocations.getRelocatedSection();
        if (!relocated) { consumeError(relocated.takeError()); return nullptr; }
        if (*relocated != section) continue;
        for (const auto &relocation : relocations.relocations()) {
          if (relocation.getOffset() != start + offset + 1) continue;
          if (relocation.getType() != ELF::R_X86_64_PC32 &&
              relocation.getType() != ELF::R_X86_64_PLT32) return nullptr;
          auto addend = object::ELFRelocationRef(relocation).getAddend();
          if (!addend) { consumeError(addend.takeError()); return nullptr; }
          if (*addend != -4 || relocation.getSymbol() == object.symbol_end()) return nullptr;
          auto name = relocation.getSymbol()->getName();
          if (!name) { consumeError(name.takeError()); return nullptr; }
          callee = module.getFunction(*name);
          if (!asm_lifter::nullaryVoidCallee(callee) || ++usedRelocations != 1) return nullptr;
        }
      }
      if (!callee && nativeTargets && inst.getNumOperands() == 1 &&
          inst.getOperand(0).isImm()) {
        uint64_t address = section->getAddress() + start + offset + length +
                           inst.getOperand(0).getImm();
        auto found = nativeTargets->find(address);
        if (found != nativeTargets->end()) callee = found->second;
      }
      if (!callee) return nullptr;
      for (unsigned i = 0; i < 9; ++i) values[names[i]] = -1;
    } else if (opcode == "PUSH64r" && inst.getNumOperands() == 1 &&
               values.count(reg(0)) && reg(0) != "RSP") {
      stack.push_back(values[reg(0)]);
    } else if (opcode == "POP64r" && inst.getNumOperands() == 1 &&
               values.count(reg(0)) && reg(0) != "RSP" && !stack.empty()) {
      values[reg(0)] = stack.pop_back_val();
    } else if (opcode == "MOV64rr" && inst.getNumOperands() == 2 &&
               values.count(reg(0)) && values.count(reg(1)) && reg(0) != "RSP") {
      // RSP values encode the relative depth, not a numeric native address.
      values[reg(0)] = reg(1) == "RSP" ? -2 - int(stack.size()) : values[reg(1)];
    } else if (opcode == "RET64" && !inst.getNumOperands() && callee && stack.empty()) {
      for (unsigned i = 0; i < std::size(names); ++i)
        if (values[names[i]] != int(i)) return nullptr;
      // Only the call displacement may alter decoded instructions. Relocations
      // straddling an instruction or targeting unreachable padding are rejected.
      unsigned relocationsSeen = 0;
      for (const auto &relocations : object.sections()) {
        auto relocated = relocations.getRelocatedSection();
        if (!relocated) { consumeError(relocated.takeError()); return nullptr; }
        if (*relocated != section) continue;
        for (const auto &relocation : relocations.relocations()) {
          unsigned width = relocationBytes(relocation.getType());
          uint64_t position = relocation.getOffset();
          if (width == ~0u) return nullptr;
          if (width && position < start + code.size() &&
              (position >= start || start - position < width)) ++relocationsSeen;
        }
      }
      return relocationsSeen == usedRelocations ? callee : nullptr;
    } else return nullptr;
    offset += length;
  }
  return nullptr;
}

struct ModuleAssembly : PassInfoMixin<ModuleAssembly> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    Triple triple(module.getTargetTriple());
    if (triple.getArch() != Triple::x86_64) return PreservedAnalyses::all();
    unsigned lifted = runtime_constants::lower(module);
    std::set<std::string> calledWrappers;
    for (Function &function : module)
      for (Instruction &inst : llvm::instructions(function))
        if (auto *call = dyn_cast<CallInst>(&inst)) {
          std::string target;
          if (asm_lifter::stackCallTarget(call, target)) calledWrappers.insert(target);
        }
    const char *nativePath = std::getenv("EBPFOS_ROUTE_RUNTIME_BTF");
    if (!nativePath) nativePath = std::getenv("EBPFOS_TYPE_BTF");
    if (module.getModuleInlineAsm().empty() && (!nativePath || calledWrappers.empty()))
      return lifted ? PreservedAnalyses::none() : PreservedAnalyses::all();
    auto *keys = module.getNamedMetadata("ebpfos.static.calls");
    if (!keys)
      report_fatal_error("module assembly requires static-call candidate discovery first");
    static bool initialized = [] {
      InitializeAllTargetInfos();
      InitializeAllTargetMCs();
      InitializeAllAsmParsers();
      InitializeAllDisassemblers();
      return true;
    }();
    (void)initialized;
    std::string error;
    const Target *target = TargetRegistry::lookupTarget(triple.str(), error);
    if (!target) report_fatal_error(Twine(error));
    MCTargetOptions options;
    std::unique_ptr<MCRegisterInfo> registers(target->createMCRegInfo(triple.str()));
    std::unique_ptr<MCAsmInfo> assembly(target->createMCAsmInfo(*registers, triple.str(), options));
    std::unique_ptr<MCInstrInfo> instructions(target->createMCInstrInfo());
    std::unique_ptr<MCSubtargetInfo> subtarget(target->createMCSubtargetInfo(triple.str(), "x86-64", ""));
    SourceMgr source;
    source.AddNewSourceBuffer(MemoryBuffer::getMemBufferCopy(module.getModuleInlineAsm()), SMLoc());
    MCContext context(triple, assembly.get(), registers.get(), subtarget.get(), &source, &options);
    std::unique_ptr<MCObjectFileInfo> objectInfo(target->createMCObjectFileInfo(context, false));
    context.setObjectFileInfo(objectInfo.get());
    SmallVector<char> bytes;
    raw_svector_ostream output(bytes);
    std::unique_ptr<MCAsmBackend> backend(target->createMCAsmBackend(*subtarget, *registers, options));
    auto writer = backend->createObjectWriter(output);
    std::unique_ptr<MCCodeEmitter> emitter(target->createMCCodeEmitter(*instructions, context));
    std::unique_ptr<MCStreamer> streamer(target->createMCObjectStreamer(
        triple, context, std::move(backend), std::move(writer), std::move(emitter),
        *subtarget, false, false, false));
    std::unique_ptr<MCAsmParser> parser(createMCAsmParser(source, context, *streamer, *assembly));
    std::unique_ptr<MCTargetAsmParser> targetParser(target->createMCAsmParser(
        *subtarget, *parser, *instructions, options));
    parser->setTargetParser(*targetParser);
    // A failed assembly provides no instruction semantics. Keep the original
    // declarations; the normal extraction diagnostics remain authoritative.
    if (parser->Run(false))
      return lifted ? PreservedAnalyses::none() : PreservedAnalyses::all();
    auto object = object::ObjectFile::createObjectFile(
        MemoryBufferRef(StringRef(bytes.data(), bytes.size()), "module assembly"));
    if (!object) report_fatal_error(Twine(toString(object.takeError())));
    std::unique_ptr<MCDisassembler> decoder(target->createMCDisassembler(*subtarget, context));
    std::set<std::string> mutableEntries;
    for (MDNode *key : keys->operands())
      mutableEntries.insert(cast<MDString>(key->getOperand(0))->getString().str());
    std::map<std::string, Function *> wrappers;
    // Assembly .S files are outside the C LTO module. Decode only wrappers
    // actually referenced by constraint-bound CALL sites in the matching
    // native ELF, using its symbol addresses to resolve linked displacements.
    if (nativePath && !calledWrappers.empty()) {
      auto native = object::ObjectFile::createObjectFile(nativePath);
      if (!native) report_fatal_error(Twine(toString(native.takeError())));
      object::ObjectFile &elf = *native->getBinary();
      if (elf.getArch() != Triple::x86_64 || !isa<object::ELFObjectFileBase>(elf))
        report_fatal_error("MC wrapper decoding requires an x86-64 native ELF");
      std::map<uint64_t, Function *> targets;
      for (const object::SymbolRef &symbol : elf.symbols()) {
        if (object::ELFSymbolRef(symbol).getELFType() != ELF::STT_FUNC) continue;
        auto name = symbol.getName(); auto address = symbol.getAddress();
        if (!name || !address) {
          if (!name) consumeError(name.takeError());
          if (!address) consumeError(address.takeError());
          continue;
        }
        if (auto *callee = module.getFunction(*name); asm_lifter::nullaryVoidCallee(callee))
          targets[*address] = callee;
      }
      for (const object::SymbolRef &symbol : elf.symbols()) {
        auto name = symbol.getName();
        if (!name) { consumeError(name.takeError()); continue; }
        if (!calledWrappers.count(name->str()) || mutableEntries.count(name->str())) continue;
        object::ELFSymbolRef function(symbol);
        if (function.getELFType() != ELF::STT_FUNC || !function.getSize()) continue;
        auto section = symbol.getSection(); auto address = symbol.getAddress();
        if (!section || !address) {
          if (!section) consumeError(section.takeError());
          if (!address) consumeError(address.takeError());
          continue;
        }
        if (*section == elf.section_end() || !(**section).isText()) continue;
        auto contents = (**section).getContents();
        if (!contents) { consumeError(contents.takeError()); continue; }
        uint64_t start = *address - (**section).getAddress(), size = function.getSize();
        if (start > contents->size() || size > contents->size() - start) continue;
        ArrayRef<uint8_t> code(reinterpret_cast<const uint8_t *>(contents->data()) + start, size);
        if (auto *callee = preservedCall(module, elf, *section, start, code,
                                        *decoder, *instructions, *registers, &targets))
          wrappers[name->str()] = callee;
      }
    }
    for (const object::SymbolRef &symbol : (*object)->symbols()) {
      object::ELFSymbolRef elfSymbol(symbol);
      if (elfSymbol.getELFType() != ELF::STT_FUNC || !elfSymbol.getSize()) continue;
      auto name = symbol.getName();
      auto section = symbol.getSection();
      auto address = symbol.getAddress();
      if (!name || !section || !address) {
        if (!name) consumeError(name.takeError());
        if (!section) consumeError(section.takeError());
        if (!address) consumeError(address.takeError());
        continue;
      }
      // A wrapper may have no IR declaration: its only users are CALL inline
      // asms. Attach the typed effect to those sites before the per-function cut.
      if (!mutableEntries.count(name->str()) && *section != (*object)->section_end() &&
          (**section).isText()) {
        auto contents = (**section).getContents();
        if (!contents) consumeError(contents.takeError());
        else {
          uint64_t start = *address - (**section).getAddress(), size = elfSymbol.getSize();
          if (start <= contents->size() && size <= contents->size() - start) {
            ArrayRef<uint8_t> code(reinterpret_cast<const uint8_t *>(contents->data()) + start, size);
            if (auto *callee = preservedCall(module, **object, *section, start, code,
                                              *decoder, *instructions, *registers))
              wrappers[name->str()] = callee;
          }
        }
      }
      Function *function = module.getFunction(*name);
      if (!function || !function->isDeclaration() || !function->getReturnType()->isVoidTy() ||
          function->arg_size() || function->isVarArg() || function->getAddressSpace() ||
          function->getCallingConv() != CallingConv::C ||
          function->hasFnAttribute(Attribute::Naked) ||
          function->hasFnAttribute(Attribute::NoReturn) ||
          mutableEntries.count(name->str()) ||
          *section == (*object)->section_end() || !(**section).isText()) continue;
      auto contents = (**section).getContents();
      if (!contents) { consumeError(contents.takeError()); continue; }
      uint64_t start = *address - (**section).getAddress(), size = elfSymbol.getSize();
      if (start > contents->size() || size > contents->size() - start) continue;
      bool relocated = false;
      for (const auto &relocations : (*object)->sections()) {
        auto relocatedSection = relocations.getRelocatedSection();
        if (!relocatedSection) {
          consumeError(relocatedSection.takeError());
          relocated = true;
          break;
        }
        if (*relocatedSection != *section) continue;
        for (const auto &relocation : relocations.relocations()) {
          unsigned width = relocationBytes(relocation.getType());
          uint64_t offset = relocation.getOffset();
          relocated |= width == ~0u || (width && offset < start + size &&
                       (offset >= start || start - offset < width));
        }
      }
      if (relocated) continue;
      ArrayRef<uint8_t> code(reinterpret_cast<const uint8_t *>(contents->data()) + start, size);
      bool returns = false, supported = true;
      for (uint64_t offset = 0; offset < size;) {
        MCInst instruction;
        uint64_t length = 0;
        if (decoder->getInstruction(instruction, length, code.drop_front(offset),
                                    *address + offset, nulls()) != MCDisassembler::Success ||
            !length || length > size - offset) { supported = false; break; }
        StringRef opcode = instructions->getName(instruction.getOpcode());
        // RET64 has the ordinary C return effect. INT3 after the terminal
        // return is unreachable padding, not a reachable operation to hide.
        if (!returns && opcode == "RET64") returns = true;
        else if (!returns || opcode != "INT3") { supported = false; break; }
        offset += length;
      }
      if (!supported || !returns) continue;
      // A declaration's !dbg node is not a definition. Describe the emitted
      // body using its actual IR void(void) prototype, both for LLVM validity
      // and BTF's void-return information at BPF subprogram exits.
      DISubprogram *definition = nullptr;
      if (auto *units = module.getNamedMetadata("llvm.dbg.cu")) {
        auto *unit = units->getNumOperands() ?
            dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
        if (unit) {
          DIBuilder debug(module, true);
          auto *file = function->getSubprogram() ? function->getSubprogram()->getFile() :
              debug.createFile("module-assembly", ".");
          auto *prototype = debug.createSubroutineType(debug.getOrCreateTypeArray({nullptr}));
          auto flags = DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized;
          if (function->hasLocalLinkage()) flags |= DISubprogram::SPFlagLocalToUnit;
          definition = debug.createFunction(file, function->getName(), function->getName(),
              file, 0, prototype, 0, DINode::FlagPrototyped | DINode::FlagArtificial, flags);
          definition->replaceUnit(unit);
          function->setSubprogram(definition);
          debug.finalize();
        }
      }
      IRBuilder<> builder(BasicBlock::Create(module.getContext(), "entry", function));
      if (definition) builder.SetCurrentDebugLocation(DILocation::get(module.getContext(), 0, 0, definition));
      builder.CreateRetVoid();
      errs() << "module_asm_return\t" << function->getName() << '\t' << size << '\n';
      ++lifted;
    }
    // The proof infers a callable void(void) ABI for the wrapper, not that
    // its frame is invisible. Preserve the original target: a callee may
    // observe the wrapper's return address or unwind through its saved frame.
    for (auto &[name, prototype] : wrappers) {
      Function *wrapper = module.getFunction(name);
      if (wrapper && (!wrapper->isDeclaration() ||
                      !asm_lifter::nullaryVoidCallee(wrapper))) {
        prototype = nullptr;
        continue;
      }
      if (!wrapper) wrapper = Function::Create(prototype->getFunctionType(),
          GlobalValue::ExternalLinkage, name, module);
      wrapper->addFnAttr("ebpfos.asm.wrapper");
      if (!wrapper->getSubprogram() && prototype->getSubprogram()) {
        auto *source = prototype->getSubprogram();
        DIBuilder debug(module, true);
        wrapper->setSubprogram(debug.createFunction(source->getFile(), name, name,
            source->getFile(), source->getLine(), source->getType(), 0,
            DINode::FlagPrototyped, DISubprogram::SPFlagZero));
        debug.finalize();
      }
      prototype = wrapper;
    }
    for (Function &function : module)
      for (Instruction &inst : llvm::instructions(function))
        if (auto *call = dyn_cast<CallInst>(&inst)) {
          std::string target;
          if (asm_lifter::stackCallTarget(call, target) && wrappers.count(target) && wrappers[target]) {
            call->setMetadata("ebpfos.asm.native-call", MDNode::get(module.getContext(),
                {MDString::get(module.getContext(), target),
                 ValueAsMetadata::get(wrappers[target])}));
            errs() << "module_asm_call\t" << function.getName() << '\t' << target
                   << '\t' << wrappers[target]->getName() << '\n';
            ++lifted;
          }
        }
    return lifted ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-module-assembly", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &passes,
                                                        ArrayRef<PassBuilder::PipelineElement>) {
              if (name != "ebpfos-module-asm-return") return false;
              passes.addPass(ModuleAssembly());
              return true;
            });
          }};
}
