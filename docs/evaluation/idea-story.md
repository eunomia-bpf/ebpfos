# Idea story

## Initial Narrative (verbatim, docs/user-instruction.md lines 9-29; never edited)

然后把东西搬进来, 去迭代继续实现这个 idea; 也需要 fork 一个 ebpfos-linux 的 kernel tree, 作为 submodule, ebpfos 目标类似 wasm componet model, 把整个 OS 变成动态可组合可替换的, 把整个 OS 都替换成 eBPF, 不是只是 xxx ext 而是全部都替换, 这样原先的 linux 就是 bootloader, 启动之后边跑边换成一个从 0 开始的新系统, 应用还能继续跑, 底下的 kernel 已经动态迭代到最合适的形态. 演化裁剪到你要有一个漂亮的数学模型, 而不是从 schedext 那样的渐进, 从文件系统, kernel driver, 到各种策略到 sys call都要能替换. 你从 research 和真正的生产环境的优势思考一下, 如何才能最快速度, 最少 enginner effort, 最 smart 的实现这个问题, 做到一个看起来不可能的科幻的事情? 最好能更 cracy 一点.

---

在 kvm 里面测试

---

是 OSDI, 是 best paper + test of time, 对领域有 20 年影响的, 无论 Agent 进步到什么程度都不会变化的, 不仅仅对于 Agent 这样的 hyper, 而是对于所有都适用的. 我感觉这几天有一个想法，我觉得系统研究也许应该利用 agent 的跨学科的背景知识，非常强的数学/形式化验证能力和系统构建能力，去解决很多非常大而且重要的问题，而不是像过去的 research 方式一样考虑一堆渐近的小问题。这些能力过去的研究者基本上只有一个方面的能力非常强，所以很难面面俱到去做出一些大影响力的东西。现在很多 auto research 出发点还是像过去一样是去想小 idea 和领域内的渐近创新，但是是不是应该直接让 agent target 可以验证的大、重要的长期开放的问题，投入少量算力抽奖，赌方案就在那里，只是因为人类的知识和技能局限性没有被发现，说不定能出大创新。你去仔细想想. 要构建真实的系统, 从真实世界未被解决的大问题出发.

---

建的真实系统能不能是过去大家一听就觉得不可思议的但是哇这个做到了

---

要同时计算机理论突破与实际系统突破. 去做

---

“Linux 最终零原生 C” 是终局目标, 不要走弯路. 可以逐步迁移.

## Current frontier

The paper (docs/paper/) carries the current story; changes to the story need the maintainer's word.

## Change index

- 2026-11-14: case studies start from real needs that today need a VM, a reboot, root or two kernels; chosen direction: real-time and general-purpose processes on one kernel (docs/implementation.md); agent self-change is the original story (M9).
- 2026-11-14: the verifier never changes the image; will verifies, phobos-vt runs the configurations (docs/design/changes.md).
