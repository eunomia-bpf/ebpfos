# Sourced by tools/compiler.py. Save the native image and its own full-LTO IR.
compiler_command() {
set -eu
source_dir=$(realpath "${1:?kernel source required}")
config=$(realpath "${2:?kernel config required}")
build=$(realpath -m "${3:?build directory required}")
inputs=$(realpath -m "${4:?input directory required}")
mkdir -p "$build" "$inputs"
if [ "$config" != "$build/.config" ]; then cp "$config" "$build/.config"; fi
make -s -C "$source_dir" O="$build" LLVM="${LLVM:--18}" olddefconfig
# Kbuild can reuse vmlinux.unstripped when only the PAHOLE environment changes.
# This command selects the encoder for a fresh image, so regenerate final BTF
# and resolve its IDs together instead of copying cached encoder output.
rm -f "$build/vmlinux.unstripped" "$build/vmlinux"
# Keep Kbuild's architecture linker flags, including LOAD alignment. Bound
# lld's threads through LD rather than replacing LDFLAGS_vmlinux.
make -s -C "$source_dir" O="$build" LLVM="${LLVM:--18}" \
 LD="${LD:-ld.lld-18 --threads=1} --save-temps${NATIVE_LTO_PLUGIN:+ --load-pass-plugin=$NATIVE_LTO_PLUGIN}" PAHOLE="${PAHOLE:-pahole}" \
 -j"${JOBS:-4}" vmlinux bzImage modules
cp "$build/vmlinux.o.0.4.opt.bc" "$inputs/linked-ir.bc"
cp "$build/vmlinux" "$inputs/vmlinux"
cp "$build/arch/x86/boot/bzImage" "$inputs/bzImage"
cp "$build/.config" "$inputs/kernel.config"
${OBJCOPY:-llvm-objcopy-18} --dump-section ".BTF=$inputs/vmlinux.btf" "$build/vmlinux" /dev/null
}
