# Configuration-entry fixture; no Linux image is built by this experiment.
.PHONY: x86_64_defconfig tinyconfig olddefconfig bzImage vmlinux
x86_64_defconfig tinyconfig:
	@mkdir -p "$(O)"
	@echo CONFIG_FIXTURE_BASE=y > "$(O)/.config"
	@echo $@ >> "$(O)/calls"
olddefconfig:
	@echo $@ >> "$(O)/calls"
bzImage:
	@mkdir -p "$(O)/arch/x86/boot"
	@echo fixture > "$(O)/arch/x86/boot/bzImage"
vmlinux:
	@echo fixture > "$(O)/vmlinux"
