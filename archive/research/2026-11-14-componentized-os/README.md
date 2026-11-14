# Componentized operating systems: research and community survey (2026-11-14)

Notes gathered on 2026-11-14 for eBPFOS positioning (operator: "能不能也搜索一下组件化操作系统相关的社区和研究进展?"). Each file follows one question set with cited findings; every fact carries its URL.

- research_prototypes.md: Theseus, Asterinas, RedLeaf, Atmosphere, Twizzler, Tock, Redox, Genode, seL4/Microkit, Unikraft and others.
- live_update_multiversion.md: livepatch, KHO/LUO, Plugsched, Enoki, Bento, MultiK, dynamic software update theory.
- ebpf_kernel_extensibility.md: sched_ext, struct_ops coverage, KFlex, Rex, BCF, verifier soundness work, inlinable kfuncs.
- community_dynamics.md: Rust for Linux, kernel community positions, project activity, venues, industry adoption.
- wasm_and_agent_os.md: the WebAssembly component model and agent-driven kernel change.

Tsinghua addendum (coordinator's own searches, 2026-11-14): Chen Yu's group works on Rust component kernels built from scratch rather than from Linux source.
- ArceOS, a modular unikernel inspired by Unikraft, taught in the LearningOS open-source OS training camp (2026 spring and summer camps): https://cnb.cool/u/chyyuu/repos
- StarryOS, a Linux-compatible monolithic kernel assembled from ArceOS modules, the platform of the national OS competition: https://docs.rs/crate/starry-kernel/0.6.3/source/CHANGELOG.md
- AxVisor, a hypervisor built from ArceOS components, first public release February 2026: https://docs.rs/crate/axvisor/0.7.5
- TGOSKits, one workspace for component-level development of ArceOS, StarryOS and AxVisor: https://cnb.cool/LearningOS/tgoskits
- The competition project "tangram" kernel components and frameworks: https://github.com/oscomp/proj226-tangram-kernel-components-frameworks
- Chen Yu's RustChinaConf 2025 talk "基于Rust的组件化内核设计方法与关键技术研究": https://rustcc.cn/2025conf/schedule.html
These compose components at build time; none replaces a component in a running kernel or runs per-scope versions.
