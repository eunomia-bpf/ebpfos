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

## Chinese-language sources (coordinator's searches, 2026-11-14)

Operator: "也看看更多的信息? 中文搜索".
- Tsinghua's component-kernel line (Chen Yu's group): ArceOS, StarryOS, AxVisor and the TGOSKits workspace are taught in the 2026 spring/summer open-source OS training camp (LearningOS/OSCamp-2026S, Tg-Arceos-Tutorial-2026S): https://cnb.cool/u/chyyuu/repos. A camp write-up from April 2025 states ArceOS's aim: components assembled to build a kernel for one domain, beyond what build options alone allow: https://rcore-os.cn/blog/2025/04/19/%E4%B8%89%E9%98%B6%E6%AE%B5%E7%BB%84%E4%BB%B6%E5%8C%96%E6%93%8D%E4%BD%9C%E7%B3%BB%E7%BB%9F%E6%80%BB%E7%BB%93-%E6%8A%98%E9%B8%A6/
- Chen Yu's RustChinaConf 2025 talk, "基于Rust的组件化内核设计方法与关键技术研究", proposes isolating and composing kernel components through Rust ownership and traits: https://rustcc.cn/2025conf/schedule.html
- The third Chinese graduate OS open-source innovation contest (with the OpenAtom contest), hosted by Tsinghua, final in Beijing in October 2026: https://www.gs.sjtu.edu.cn/post/detail/Z3MzNzI5
- A talk "组件化多模式操作系统内核的实践" (Shi Lei): a repository of components extracted from common functions, assembled into kernels of different modes; it discusses component granularity and interface standards: https://www.sgpjbg.com/baogao/159593.html
- Asterinas (星绽) 0.18 (June 2026) and 0.19 (October 2026), aiming at production use on x86-64 virtual and confidential VMs in 2026: https://phoronix.com/news/Asterinas-0.19-Released
- openEuler: sched_ext is in the OLK-6.6 kernel (requirement "支持 sched_ext 可编程调度" for openEuler 26.09, done); a scheduler-BPF infrastructure series for OLK-6.6; tuned gained an eBPF plugin for programmable NUMA placement (about 7% estimated for Spark): https://gitee.com/openeuler/kernel/issues/IDC9YK , https://mailweb.openeuler.org/archives/list/kernel@openeuler.org/thread/TGEB5NPOK2Z52HPW5HBU3TXVO6HA2EMK/ , https://gitee.com/src-openeuler/tuned/issues/ICIMCH
All of these compose components at build time or add BPF policy hooks; none replaces a component of a running kernel or runs per-scope versions.
