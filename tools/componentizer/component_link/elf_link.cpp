// SPDX-License-Identifier: GPL-2.0-only
// Bootstrap/compiler use of libbpf's standard BPF static linker.
#include <bpf/libbpf.h>
#include <cstdio>
#include <fcntl.h>
#include <unistd.h>
#include <libelf.h>
#include <gelf.h>
#include <linux/bpf.h>
#include <map>
#include <string>

struct Object {
 int fd = -1;
 Elf *elf = nullptr;
 size_t strings = 0;
 Object(const char *path, bool writable = false) {
  fd = open(path, writable ? O_RDWR : O_RDONLY);
  if (fd >= 0) elf = elf_begin(fd, ELF_C_READ, nullptr);
  if (elf) elf_getshdrstrndx(elf, &strings);
 }
 ~Object() { if (elf) elf_end(elf);if (fd >= 0) close(fd); }
 struct Function { GElf_Sym symbol;GElf_Shdr section; };
 std::map<std::string,Function> functions() {
  std::map<std::string,Function> result;
  Elf_Scn *section = nullptr;GElf_Shdr header;
  while ((section = elf_nextscn(elf, section))) {
   if (!gelf_getshdr(section, &header) || header.sh_type != SHT_SYMTAB) continue;
   auto *data = elf_getdata(section, nullptr);
   for (size_t i = 0; i < header.sh_size/header.sh_entsize; ++i) {
    GElf_Sym symbol;gelf_getsym(data, i, &symbol);
    if (GELF_ST_TYPE(symbol.st_info) != STT_FUNC || symbol.st_shndx == SHN_UNDEF) continue;
    GElf_Shdr code;gelf_getshdr(elf_getscn(elf, symbol.st_shndx), &code);
    result.emplace(elf_strptr(elf, header.sh_link, symbol.st_name),Function{symbol,code});
   }
  }
  return result;
 }
 bool nativeSection(GElf_Shdr &header) {
  Elf_Scn *section = nullptr;
  while ((section = elf_nextscn(elf, section))) {
   if (!gelf_getshdr(section, &header)) continue;
   const char *name = elf_strptr(elf, strings, header.sh_name);
   if (name && std::string(name) == ".bpf.native") return true;
  }
  return false;
 }
};

// The standard linker lays out .bpf.native as ordinary ELF data. Its
// compiler-defined marker carries a byte offset, rather than a BPF call
// displacement. Relocate that handle using the same section alignment and
// the existing, uniquely named function symbols; record contents stay intact.
static int relocateNativeSequences(int argc,char **argv) {
 elf_version(EV_CURRENT);
 Object output(argv[1],true);
 if (!output.elf) return 1;
 auto functions = output.functions();
 uint64_t base = 0;size_t relocated = 0;
 for (int file = 2; file < argc; ++file) {
  Object input(argv[file]);if (!input.elf) return 1;
  GElf_Shdr native;
  if (!input.nativeSection(native)) continue;
  uint64_t alignment = native.sh_addralign ?: 1;
  base = (base + alignment - 1)/alignment*alignment;
  for (auto &[name,function] : input.functions()) {
   auto found = functions.find(name);
   if (found == functions.end()) continue;
   for (uint64_t at = 0; at < function.symbol.st_size; at += sizeof(bpf_insn)) {
    bpf_insn instruction;
    if (pread(input.fd,&instruction,sizeof(instruction),function.section.sh_offset+function.symbol.st_value+at) != sizeof(instruction)) return 1;
    if (instruction.code != (BPF_JMP | BPF_CALL) || instruction.src_reg != BPF_PSEUDO_NATIVE_SEQ) continue;
    instruction.imm += base;
    auto &destination = found->second;
    off_t location = destination.section.sh_offset+destination.symbol.st_value+at;
    if (pwrite(output.fd,&instruction.imm,sizeof(instruction.imm),location+offsetof(bpf_insn,imm)) != sizeof(instruction.imm)) return 1;
    ++relocated;
   }
  }
  base += native.sh_size;
 }
 printf("native_sequence_relocations\t%zu\n",relocated);
 return 0;
}

int main(int argc, char **argv)
{
 if (argc < 4) { fprintf(stderr, "usage: elf-link OUTPUT.o INPUT.o INPUT.o ...\n"); return 2; }
 auto *linker = bpf_linker__new(argv[1], nullptr);
 if (libbpf_get_error(linker)) return 1;
 int error = 0;
 for (int i = 2; i < argc && !error; ++i) error = bpf_linker__add_file(linker, argv[i], nullptr);
 if (!error) error = bpf_linker__finalize(linker);
 bpf_linker__free(linker);
 return error ? 1 : relocateNativeSequences(argc,argv);
}
