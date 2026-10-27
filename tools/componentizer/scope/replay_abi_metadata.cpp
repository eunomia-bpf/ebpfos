// SPDX-License-Identifier: GPL-2.0-only
// Replay the shared argument ABI lowering, retaining metadata-only evidence.
#include "../idioms/scalar_arg_packet_lowering.h"
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Support/JSON.h>
#include <llvm/Support/SHA256.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/ADT/StringExtras.h>
#include <fstream>
#include <zlib.h>
using namespace llvm;

static std::string unpack(StringRef path) {
  gzFile file = gzopen(path.str().c_str(), "rb");
  if (!file) report_fatal_error("cannot read ABI replay input");
  std::string data; char buffer[65536]; int bytes;
  while ((bytes = gzread(file, buffer, sizeof(buffer))) > 0) data.append(buffer, bytes);
  int status = gzclose(file);
  if (bytes < 0 || status != Z_OK) report_fatal_error("invalid ABI replay input");
  return data;
}

int main(int argc, char **argv) {
  if (argc != 2 && !(argc == 3 && StringRef(argv[2]) == "--retarget")) return 2;
  std::ifstream manifest(argv[1]); std::string line;
  while (std::getline(manifest, line)) {
    auto [id, rest] = StringRef(line).split('\t');
    auto [name, path] = rest.split('\t');
    if (id.empty() || name.empty() || path.empty()) return 3;
    LLVMContext context; SMDiagnostic diagnostic;
    auto data = unpack(path);
    auto buffer = MemoryBuffer::getMemBufferCopy(data, path);
    auto module = parseIR(buffer->getMemBufferRef(), diagnostic, context);
    if (!module) { diagnostic.print(argv[0], errs()); return 4; }
    auto *function = module->getFunction(name);
    if (!function || function->isDeclaration()) return 5;
    bool retargeted = !Triple(module->getTargetTriple()).isBPF();
    if (retargeted) {
      if (argc != 3) return 9;
      // Isolated ABI diagnostics on early source units, not a replacement
      // for the x86 instruction lowering or a complete compiler replay.
      module->setTargetTriple("bpf");
      module->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
    }
    TrackingMDRef before(function->getMetadata("ebpfos.verifier.scope"));
    ModuleAnalysisManager analyses;
    ebpfos::scalar_packets_detail::ScalarPackets().run(*module, analyses);
    if (verifyModule(*module, &errs())) return 6;
    function = module->getFunction(name);
    if (!function || function->isDeclaration()) return 7;
    auto *after = function->getMetadata("ebpfos.verifier.scope");
    json::Object report{{"id", id}, {"function", name},
        {"record_before", before.get() != nullptr}, {"record_after", after != nullptr},
        {"record_retained", before.get() == after},
        {"retargeted_for_abi_replay", retargeted},
        {"scalar_packet", function->hasFnAttribute("ebpfos.scalar-tail")}};
    // Remove only the record under test. Equality of the resulting bitcode
    // also checks the remaining instructions, attributes and metadata.
    for (Function &f : *module) f.setMetadata("ebpfos.verifier.scope", nullptr);
    SmallVector<char, 0> encoded; raw_svector_ostream output(encoded);
    WriteBitcodeToFile(*module, output);
    auto digest = SHA256::hash(ArrayRef<uint8_t>(
        reinterpret_cast<const uint8_t *>(encoded.data()), encoded.size()));
    report["without_scope_SHA256"] = toHex(digest, true);
    outs() << json::Value(std::move(report)) << '\n'; outs().flush();
  }
  return manifest.eof() ? 0 : 8;
}
