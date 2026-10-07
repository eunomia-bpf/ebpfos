// Read-only object comparison for source-to-object experiment replay.
// libelf reads bytes; no BPF object is modified or emitted.
#include <gelf.h>
#include <libelf.h>
#include <fcntl.h>
#include <unistd.h>
#include <algorithm>
#include <cstring>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>

struct Section {
  GElf_Shdr header{};
  std::vector<unsigned char> data;
};

static std::map<std::string, Section> read(const char *path) {
  int fd = open(path, O_RDONLY);
  if (fd < 0) throw std::runtime_error("cannot open object");
  Elf *elf = elf_begin(fd, ELF_C_READ, nullptr);
  if (!elf) throw std::runtime_error("cannot read ELF");
  GElf_Ehdr eh{};
  if (!gelf_getehdr(elf, &eh) || eh.e_machine != EM_BPF ||
      eh.e_type != ET_REL || eh.e_ident[EI_DATA] != ELFDATA2LSB ||
      eh.e_ident[EI_CLASS] != ELFCLASS64 || eh.e_version != EV_CURRENT ||
      eh.e_flags != 0 || eh.e_entry != 0)
    throw std::runtime_error("expected little-endian relocatable BPF ELF");
  size_t strings = 0;
  if (elf_getshdrstrndx(elf, &strings)) throw std::runtime_error("section names absent");
  std::map<std::string, Section> sections;
  Elf_Scn *scn = nullptr;
  while ((scn = elf_nextscn(elf, scn))) {
    Section s;
    if (!gelf_getshdr(scn, &s.header)) throw std::runtime_error("invalid section");
    const char *name = elf_strptr(elf, strings, s.header.sh_name);
    if (!name || sections.count(name)) throw std::runtime_error("missing/duplicate section name");
    if (s.header.sh_type != SHT_NOBITS) {
      s.data.resize(s.header.sh_size);
      Elf_Data *data = nullptr;
      while ((data = elf_getdata(scn, data))) {
        if (data->d_off < 0 || static_cast<size_t>(data->d_off) > s.data.size() ||
            data->d_size > s.data.size()-data->d_off)
          throw std::runtime_error("invalid section extent");
        if (data->d_size) std::memcpy(s.data.data()+data->d_off, data->d_buf, data->d_size);
      }
    }
    sections.emplace(name, std::move(s));
  }
  elf_end(elf); close(fd);
  return sections;
}

static bool diagnostic(const std::string &name) {
  return name.rfind(".debug_", 0) == 0 || name.rfind(".rel.debug_", 0) == 0;
}

int main(int argc, char **argv) {
  try {
    if (argc != 3 || elf_version(EV_CURRENT) == EV_NONE)
      throw std::runtime_error("usage: compare-load-sections original.o replay.o");
    auto left = read(argv[1]), right = read(argv[2]);
    bool same = left.size() == right.size();
    std::cout << "section\tclassification\tidentical\tbytes\n";
    for (const auto &entry : left) {
      const auto &name = entry.first;
      const auto &a = entry.second;
      auto found = right.find(name);
      bool equal = false;
      if (found != right.end()) {
        const auto &b = found->second;
        // File offsets and section-name offsets need not match after debug
        // strings change. Relocation bytes, symbol table, BTF and BTF.ext do.
        const auto &x = a.header, &y = b.header;
        equal = x.sh_type == y.sh_type && x.sh_flags == y.sh_flags &&
                x.sh_addr == y.sh_addr && x.sh_size == y.sh_size &&
                x.sh_link == y.sh_link && x.sh_info == y.sh_info &&
                x.sh_addralign == y.sh_addralign && x.sh_entsize == y.sh_entsize &&
                a.data == b.data;
      }
      bool ignored = diagnostic(name) && found != right.end() &&
                     !(a.header.sh_flags & (SHF_ALLOC | SHF_EXECINSTR)) &&
                     !(found->second.header.sh_flags & (SHF_ALLOC | SHF_EXECINSTR));
      std::cout << name << '\t' << (ignored ? "diagnostic_debug" : "required")
                << '\t' << equal << '\t' << a.header.sh_size << '\n';
      same &= ignored || equal;
    }
    return same ? 0 : 1;
  } catch (const std::exception &error) {
    std::cerr << error.what() << '\n'; return 2;
  }
}
