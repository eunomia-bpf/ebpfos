# PERF uses the shared tree runner; these targets do not rebuild Source.
# MAKEFILES=$PWD/experiments/perf/attribution/perf.mk is read before tree.mk.
PERF_RUN ?= $(shell date -u +%Y%m%dT%H%M%SZ)
.PHONY: perf-address-candidates perf-pairs perf-bodies
perf-address-candidates:
	$(PYTHON) experiments/usecases/uc1-specialized/codegen/e2-whole-chain/addressing.py --objects $(T)/units --out $(T)/raw/attribution/$(PERF_RUN)/address-candidates
perf-bodies:
	$(PYTHON) tools/aot/compare_bodies.py $(T)/inputs/native.vmlinux $(T)/inputs/aot.vmlinux $(T)/inputs/feature-bits.tsv --manifest $(T)/inputs/export/bound-manifest.json --out $(T)/raw/attribution/$(PERF_RUN)/bodies
perf-pairs:
	$(PYTHON) experiments/perf/attribution/pairs.py --tree $(T) --run $(PERF_RUN)-fork --pairs 10 --cpus 0-3
	$(PYTHON) experiments/perf/attribution/syscalls.py --tree $(T) --run $(PERF_RUN)-syscalls --cycles 10 --cpus 0-3

.PHONY: perf-register-pressure
perf-register-pressure:
	$(PYTHON) experiments/usecases/uc1-specialized/codegen/e2-whole-chain/stackuse.py --units $(T)/units --entries $(T)/inputs/usecases/specialization/specialized/package/entries.json --codegen $(T)/compiler/bpf-codegen --out $(T)/raw/attribution/$(PERF_RUN)/register-pressure $(if $(PERF_ALLOCATION_VARIANTS),--allocator-variants,)

# CORE supplies application binaries in the shared guest base; no build here.
PERF_DATABASE ?= postgres
PERF_APPLICATIONS ?=
.PHONY: perf-applications
perf-applications:
	$(PYTHON) experiments/perf/attribution/applications.py --tree $(T) --run $(PERF_RUN)-applications --pairs 10 --cpus 0-3 --database $(PERF_DATABASE) $(if $(PERF_APPLICATIONS),--applications $(PERF_APPLICATIONS),) $(if $(PERF_RESUME),--resume,)

# QMP samples start at the real timed wrk phase; these are attribution, not Q5 timing.
.PHONY: perf-nginx-attribution
perf-nginx-attribution:
	$(PYTHON) experiments/perf/attribution/run.py --tree $(T) --out $(T)/raw/attribution/$(PERF_RUN)/native --image native --workload nginx --applications $(PERF_APPLICATIONS) --count 120 --samples 600 --interval 0.1 --delay 0 --cpus 0-3 $(if $(PERF_RESUME),--resume,)
	$(PYTHON) experiments/perf/attribution/run.py --tree $(T) --out $(T)/raw/attribution/$(PERF_RUN)/aot --image aot --workload nginx --applications $(PERF_APPLICATIONS) --count 120 --samples 600 --interval 0.1 --delay 0 --cpus 0-3 $(if $(PERF_RESUME),--resume,)

.PHONY: perf-pause-controls
perf-pause-controls: tools
	$(PYTHON) experiments/perf/attribution/pause.py --tree $(T) --out $(T)/raw/attribution/$(PERF_RUN)/pause-controls $(if $(PERF_PAUSE_UNIT),--unit $(PERF_PAUSE_UNIT),)

.PHONY: perf-unit-control
perf-unit-control: tools
	test -n "$(PERF_UNIT)"
	$(PYTHON) -m tools.aot.lower_unit --compiler $(T)/compiler --native $(T)/inputs/native.vmlinux --source $(T)/src/$(PERF_UNIT).bc --unit $(T)/units/$(PERF_UNIT)

# USECASE-authorized observation of the real Q2 co-run; timing is diagnostic.
.PHONY: perf-case-profile
perf-case-profile:
	$(PYTHON) experiments/usecases/uc1-specialized/application_cases.py --tree $(T) --applications $(PERF_APPLICATIONS) --case q2 --image native --cpu host --run $(PERF_RUN)-q2-native --records 2000000 --operations 2000000 --duration 60 --profile-kernel measure

.PHONY: perf-driver-net-baseline
perf-driver-net-baseline:
	$(PYTHON) experiments/perf/driver-upgrade/network.py --tree $(T) --applications $(PERF_APPLICATIONS) --run $(PERF_RUN) --image $(or $(CS2_IMAGE),aot) --seconds $(or $(CS2_SECONDS),30) $(if $(CS2_CPU),--cpu $(CS2_CPU),)

.PHONY: perf-feature-controls
perf-feature-controls: tools
	PYTHONPATH=$(CURDIR) $(PYTHON) -c "from tests.compiler.run_case import configured; configured('tools/componentizer/sections/test.py')"
	PYTHONPATH=$(CURDIR) $(PYTHON) -c "from tests.compiler.run_case import configured; configured('tools/componentizer/sections/test_alternative.py')"

# Reuse the failed candidate and its prepared initramfs, with early console
# output and QEMU's exception trace. No image build, install or source copy.
PERF_BOOT_IMAGE ?= $(T)/raw/aot-candidate/aot.bzImage
PERF_BOOT_INITRD ?= $(T)/raw/aot-candidate-boot/candidate-boot-guest/initramfs.gz
.PHONY: perf-boot-diagnostic
perf-boot-diagnostic:
	mkdir -p $(T)/raw/attribution/$(PERF_RUN)/boot
	$(PYTHON) -m tools.kvm_guest --timeout 90 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 2048 -kernel $(PERF_BOOT_IMAGE) -initrd $(PERF_BOOT_INITRD) -append 'console=ttyS0 earlyprintk=serial,ttyS0,115200 earlycon=uart,io,0x3f8,115200 loglevel=8 panic=-1 kunit.enable=0 clocksource=tsc tsc=reliable init=/init rootfstype=ramfs' -nographic -no-reboot -d int,cpu_reset,guest_errors -D $(T)/raw/attribution/$(PERF_RUN)/boot/qemu.log > $(T)/raw/attribution/$(PERF_RUN)/boot/serial.log 2>&1
