// SPDX-License-Identifier: GPL-2.0-only
// Materialize return-only assembly functions from LLVM MC, before the cut.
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
#include "runtime_constants.h"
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

struct ModuleAssembly : PassInfoMixin<ModuleAssembly> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    Triple triple(module.getTargetTriple());
    if (triple.getArch() != Triple::x86_64) return PreservedAnalyses::all();
    unsigned lifted = runtime_constants::lower(module);
    if (module.getModuleInlineAsm().empty())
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
