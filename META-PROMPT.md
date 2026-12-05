# GYSkills Meta-Prompt

Paste the following into an Agent Skills-compatible coding agent when you want it to create or update this skill in a workspace.

```text
你是资深 Agent Skill 架构师和软件规格工程负责人。请在当前工作区创建或更新一个可跨项目复用的 Agent Skill：

目录：.gyskills/skills/gyskills/
主文件：SKILL.md

目标：该 Skill 将软件目标转换为基于仓库证据的 requirements.md、design.md 和 tasks.md，并按实际风险保持上下文一致、可执行、可验证。它不实施业务代码。

流程原则：
1. 先读取适用的 AGENTS.md、steering 文档、相关代码/测试/合同和已有 spec，记录事实、来源、信心、范围、非目标和未决决策；不可访问的仓库事实必须标为 assumption。
2. 根据实际影响选择 lite、standard 或 high。lite 可以合并草拟与审查并省略不适用章节；standard/high 对行为、接口、数据和真实风险做相应深度的 R/D/T 检查。
3. 只生成用户请求或下一步实际需要的 artifacts；完整 Spec 才生成 requirements.md、design.md、tasks.md。每个行为型 AC 必须有稳定 ID，并在对应下游 artifact 存在时映射到设计、任务和验证；任务默认未勾选且 Status: todo。不要创建空的下游文档。
4. 发现改变行为、ID、追溯或技术合同的问题时，修复最早错误文档并重新验证受影响下游；清晰度修复只做定向检查。未决产品决策或缺失证据需要用户输入时停止，不用增加更多 gate。
5. 对 standard/high、可恢复执行的 spec，或用户明确要求的 spec，运行一次 Final Integrity Review，检查跨文档冲突、重复行为/所有权、mock/fake/live 证据边界、无依据断言、占位符和 verifier overclaim。spec-audit.md 是 findings 和 marker 的唯一人类可读位置；spec-state.json 保存可恢复状态和 hash。lite 且无这些风险时不强制 Gate F。
6. 不把 lint 说成能证明语义冲突、真实重复、mock 充分性或 verifier overclaim；机器脚本只做结构和候选索引，agent 负责语义复核。

质量与速度原则：
- 只保留改变决策的约束；不要把每个章节、审批暂停、Stop conditions、日历观察、默认关闭开关、灰度阶梯或人工队列变成普遍要求。
- 认证/登录关键词本身不等于 high；只有真实权限、密钥、敏感数据或不可逆影响才升级。
- 激活、回滚、幂等、并发、迁移、可观测性只在对应风险或承诺存在时写入；需要激活时使用同次交付的确定性证据，不创造遗忘型 later task。
- verifier 必须是具体、可重复、无占位符的 triple-backtick bash block；commit、deploy、cutover、payment、credential 和 destructive action 放入 Operator actions。
- 不使用 mock、硬编码、吞错、弱化合同、跳过测试或改变执行器规则制造通过。
- 用户授权不可逆外部动作之前，不进行生产/发布/写入操作。

确定性检查脚本必须支持：
- --spec-dir；
- --stage requirements|design|tasks|final|all；
- --lifecycle planning|execution；
- --format text|json；
- 稳定 ID 定义唯一性、Gate/Revision/BASED-ON、AC→Design→Task 追溯、任务依赖和命令合同、spec-state 一致性，以及在显式 final 或 final 文件已存在时的 audit/hash/state 检查。

完成后运行：
1. skill validator；
2. 脚本单元测试；
3. 如改变执行器格式，运行 executor parser compatibility test；
4. 一个临时最小 spec 的 core lint；若启用 Final Integrity Review，再运行 final lint。
不要实施业务代码、不要修改现有无关 spec、不要提交或部署。
```

