// SPDX-License-Identifier: GPL-2.0-only
// Drive real native program fds and entry links, with cold instruction readback.
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <linux/bpf.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <unistd.h>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

static void require(bool okay, const std::string &what)
{
 if (!okay) throw std::runtime_error(what + ": " + std::strerror(errno));
}
struct Descriptor {
 int fd = -1;
 explicit Descriptor(int value = -1): fd(value) {}
 Descriptor(const Descriptor &) = delete;
 Descriptor &operator=(const Descriptor &) = delete;
 Descriptor(Descriptor &&other) noexcept: fd(other.fd) { other.fd = -1; }
 ~Descriptor() { if (fd >= 0) close(fd); }
};
struct Member {
 std::string function, first, second;
 unsigned offset = 0, target = 0;
 uint64_t address = 0, first_address = 0, second_address = 0;
 std::array<unsigned char, 16> original{};
};
struct Readback {
 uint64_t address = 0;
 int32_t error = 0;
 std::array<unsigned char, 16> bytes{};
 uint32_t reserved = 0;
};
static_assert(sizeof(Readback) == 32);
static int call(enum bpf_cmd command, union bpf_attr &attr)
{
 return syscall(SYS_bpf, command, &attr, sizeof(attr));
}
static unsigned function_id(struct btf *types, const std::string &name)
{
 int id = btf__find_by_name_kind(types, name.c_str(), BTF_KIND_FUNC);
 require(id > 0, "BTF function " + name);
 return id;
}
static Descriptor load_native(unsigned id, const std::string &name, std::ofstream &programs)
{
 union bpf_attr attr;
 std::memset(&attr, 0, sizeof(attr));
 attr.prog_type = BPF_PROG_TYPE_NATIVE;
 attr.expected_attach_type = BPF_TRACE_ENTRY;
 attr.attach_btf_id = id;
 std::strcpy(attr.prog_name, "native_poc");
 int fd = call(BPF_PROG_LOAD, attr);
 if (fd < 0) {
  int error = errno;
  std::cerr << "native load body=" << id << " type=" << attr.prog_type
            << " attach=" << attr.expected_attach_type << " object=" << attr.attach_btf_obj_fd
            << " attr_size=" << sizeof(attr) << " nonzero_bytes=";
  const auto *bytes = reinterpret_cast<const unsigned char *>(&attr);
  for (unsigned i = 0; i < sizeof(attr); ++i)
   if (bytes[i]) std::cerr << i << ':' << unsigned(bytes[i]) << ';';
  std::cerr << '\n'; errno = error;
 }
 require(fd >= 0, "native BPF_PROG_LOAD");
 struct bpf_prog_info info{}; unsigned size = sizeof(info);
 int query = bpf_obj_get_info_by_fd(fd, &info, &size), error = errno;
 programs << name << ',' << fd << ',' << info.id << ',' << info.type << ','
          << info.attach_btf_id << ',' << query << ',' << (query ? error : 0) << '\n';
 programs.flush();
 require(query == 0 && info.type == BPF_PROG_TYPE_NATIVE && info.attach_btf_id == id,
         "native program info");
 return Descriptor(fd);
}
static uint64_t address_of(const std::map<std::string, uint64_t> &symbols,
                           const std::string &name)
{
 auto found = symbols.find(name);
 require(found != symbols.end() && found->second, "native symbol " + name);
 return found->second;
}
static std::string hex(const std::array<unsigned char, 16> &bytes)
{
 std::ostringstream text;
 for (unsigned char byte : bytes)
  text << std::hex << std::setw(2) << std::setfill('0') << unsigned(byte);
 return text.str();
}
static std::array<unsigned char, 16> read_entry(int map, int program, uint64_t address)
{
 unsigned key = 0; Readback request; request.address = address;
 require(bpf_map_update_elem(map, &key, &request, BPF_ANY) == 0, "readback request");
 struct bpf_test_run_opts opts{}; opts.sz = sizeof(opts);
 require(bpf_prog_test_run_opts(program, &opts) == 0 && !opts.retval,
         "readback syscall program");
 require(bpf_map_lookup_elem(map, &key, &request) == 0 && !request.error,
         "entry bytes");
 return request.bytes;
}
static void check_jump(const Member &member,
                       const std::array<unsigned char, 16> &bytes, uint64_t target)
{
 require(member.offset + 5 <= bytes.size() && bytes[member.offset] == 0xe9,
         "entry direct jump " + member.function);
 int32_t displacement;
 std::memcpy(&displacement, bytes.data() + member.offset + 1, sizeof(displacement));
 require(member.address + member.offset + 5 + displacement == target,
         "entry jump target " + member.function);
 for (unsigned i = 0; i < bytes.size(); ++i)
  if (i < member.offset || i >= member.offset + 5)
   require(bytes[i] == member.original[i], "bytes outside entry slot");
}
static uint64_t workload(const std::string &binary, const std::string &kind,
                         const std::string &phase, std::ofstream &results)
{
 std::string output = "/output/" + kind + "-" + phase + "-workload.csv";
 pid_t child = fork(); require(child >= 0, "workload fork");
 if (!child) {
  int fd = open(output.c_str(), O_WRONLY | O_CREAT | O_TRUNC, 0600);
  if (fd < 0 || dup2(fd, STDOUT_FILENO) < 0) _exit(126);
  close(fd);
  execl(binary.c_str(), binary.c_str(), kind.c_str(), "/dev/vda", nullptr);
  _exit(127);
 }
 int status;
 require(waitpid(child, &status, 0) == child && WIFEXITED(status) &&
         !WEXITSTATUS(status), "workload " + kind + " " + phase);
 std::ifstream input(output); std::string name; unsigned checks = 0;
 uint64_t value = 0, elapsed = 0; char comma = 0;
 require(bool(std::getline(input, name, ',') && input >> checks >> comma) && comma == ',' &&
         bool(input >> value >> comma) && comma == ',' && bool(input >> elapsed),
         "workload output");
 require(name == kind, "workload identity");
 results << kind << ',' << phase << ',' << checks << ',' << value << ',' << elapsed << '\n';
 results.flush();
 return value;
}
int main(int argc, char **argv)
{
 try {
  require(argc == 4, "manifest observer-object workload arguments");
  std::map<std::string, uint64_t> symbols;
  std::ifstream names("/proc/kallsyms"); std::string line;
  while (std::getline(names, line)) {
   std::istringstream row(line); uint64_t address; char kind; std::string name;
   if (row >> std::hex >> address >> kind >> name) symbols.emplace(name, address);
  }
  struct btf *types = btf__parse("/sys/kernel/btf/vmlinux", nullptr);
  require(types && !libbpf_get_error(types), "vmlinux BTF");
  std::map<std::string, std::vector<Member>> groups;
  std::ifstream manifest(argv[1]);
  while (std::getline(manifest, line)) {
   if (line.empty()) continue;
   std::istringstream row(line); std::string kind; Member member;
   require(bool(row >> kind >> member.function >> member.first >> member.second >> member.offset),
           "native manifest row");
   require(member.offset == 0 || member.offset == 4, "compiler entry offset");
   member.target = function_id(types, member.function);
   member.address = address_of(symbols, member.function);
   member.first_address = address_of(symbols, member.first);
   member.second_address = address_of(symbols, member.second);
   groups[kind].push_back(member);
  }
  require(!groups.empty(), "nonempty native manifest");
  struct bpf_object *observer = bpf_object__open_file(argv[2], nullptr);
  require(observer && !libbpf_get_error(observer) && !bpf_object__load(observer), "observer load");
  int map = bpf_object__find_map_fd_by_name(observer, "request");
  int program = bpf_program__fd(bpf_object__find_program_by_name(observer, "entry_bytes"));
  require(map >= 0 && program >= 0, "observer objects");
  std::ofstream results("/output/workloads.csv"), bytes("/output/entry-bytes.csv"),
                links("/output/links.csv"), programs("/output/programs.csv");
  results << "path,phase,checks,value,elapsed_ns\n";
  bytes << "path,phase,function,address,bytes,jump_target_checked\n";
  links << "path,phase,link_id,link_type,members,revision,detached\n";
  programs << "function,fd,program_id,program_type,body_btf_id,query_rc,query_errno\n";
  for (auto &[kind, members] : groups) {
   std::vector<Descriptor> first, second;
   std::vector<uint32_t> targets, first_fds, second_fds;
   for (auto &member : members) {
    first.push_back(load_native(function_id(types, member.first), member.first, programs));
    second.push_back(load_native(function_id(types, member.second), member.second, programs));
    targets.push_back(member.target); first_fds.push_back(first.back().fd);
    second_fds.push_back(second.back().fd);
    member.original = read_entry(map, program, member.address);
    bytes << kind << ",native," << member.function << ',' << member.address << ','
          << hex(member.original) << ",0\n";
   }
   uint64_t baseline = workload(argv[3], kind, "native", results);
   union bpf_attr create; std::memset(&create, 0, sizeof(create));
   create.link_create.attach_type = BPF_TRACE_ENTRY;
   create.link_create.entry.count = members.size();
   create.link_create.entry.target_btf_ids = reinterpret_cast<uint64_t>(targets.data());
   create.link_create.entry.prog_fds = reinterpret_cast<uint64_t>(first_fds.data());
   Descriptor link(call(BPF_LINK_CREATE, create)); require(link.fd >= 0, "entry BPF_LINK_CREATE");
   for (unsigned generation = 1; generation <= 2; ++generation) {
    if (generation == 2) {
     union bpf_attr update; std::memset(&update, 0, sizeof(update));
     update.link_update.link_fd = link.fd;
     update.link_update.flags = BPF_F_REPLACE;
     update.link_update.entry.count = members.size();
     update.link_update.entry.prog_fds = reinterpret_cast<uint64_t>(second_fds.data());
     update.link_update.entry.old_prog_fds = reinterpret_cast<uint64_t>(first_fds.data());
     require(call(BPF_LINK_UPDATE, update) == 0, "entry BPF_LINK_UPDATE");
    }
    const std::string phase = "version" + std::to_string(generation);
    struct bpf_link_info info{}; unsigned size = sizeof(info);
    std::vector<uint32_t> actual_targets(members.size()), actual_programs(members.size());
    info.entry.count = members.size();
    info.entry.target_btf_ids = reinterpret_cast<uint64_t>(actual_targets.data());
    info.entry.prog_ids = reinterpret_cast<uint64_t>(actual_programs.data());
    require(bpf_obj_get_info_by_fd(link.fd, &info, &size) == 0 &&
            info.type == BPF_LINK_TYPE_ENTRY && info.entry.count == members.size() &&
            !info.entry.detached && actual_targets == targets, "entry link info");
    const auto &fds = generation == 1 ? first_fds : second_fds;
    for (unsigned i = 0; i < fds.size(); ++i) {
     struct bpf_prog_info current{}; unsigned length = sizeof(current);
     require(bpf_obj_get_info_by_fd(fds[i], &current, &length) == 0 &&
             current.id == actual_programs[i], "entry link program array");
    }
    links << kind << ',' << phase << ',' << info.id << ',' << info.type << ','
          << info.entry.count << ',' << info.entry.revision << ',' << info.entry.detached << '\n';
    links.flush();
    for (const auto &member : members) {
     auto actual = read_entry(map, program, member.address);
     check_jump(member, actual, generation == 1 ? member.first_address : member.second_address);
     bytes << kind << ',' << phase << ',' << member.function << ',' << member.address
           << ',' << hex(actual) << ",1\n";
    }
    bytes.flush();
    require(workload(argv[3], kind, phase, results) == baseline, "native workload comparison");
   }
   require(close(link.fd) == 0, "close final entry link reference"); link.fd = -1;
   // Link release can run on a worker. Poll only this cold observation path.
   for (const auto &member : members) {
    std::array<unsigned char, 16> actual{};
    for (unsigned attempt = 0; attempt < 5000; ++attempt) {
     actual = read_entry(map, program, member.address);
     if (actual == member.original) break;
     usleep(1000);
    }
    require(actual == member.original, "original entry restored " + member.function);
    bytes << kind << ",restored," << member.function << ',' << member.address << ','
          << hex(actual) << ",0\n";
   }
   bytes.flush();
   require(workload(argv[3], kind, "restored", results) == baseline, "restored workload comparison");
  }
  bpf_object__close(observer); btf__free(types);
  std::cout << "native_low_level_paths=" << groups.size()
            << " verifier_proof=0 runtime_checks_added=0\n";
  return 0;
 } catch (const std::exception &error) { std::cerr << error.what() << '\n'; return 2; }
}
