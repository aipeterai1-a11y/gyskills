# GYSkills Invocation Examples

## Standard autonomous run

```text
/gyskills

请为下面的功能创建基于仓库证据的 Spec，并按实际风险生成 requirements.md、design.md、tasks.md：
目标：<目标>
背景：<背景>
范围：<范围>
明确不做：<out of scope>
已确认决策：<决策>
约束：<技术/安全/兼容/时间约束>
相关代码或文档：<路径，可为空>
Spec 目录：.gyskills/specs/<name>
模式：autonomous
详细度：standard   # lite | standard | high

要求：
- 保持 AC → Design → Task → Verification 的可追溯关系；
- 不要实施代码，不要把任务预先标记完成；
- 只有实际涉及的风险才加入授权、幂等、并发、迁移、激活或回滚要求；
- standard/high 或我明确要求时，再运行 Final Integrity Review。
```

## Fast lite run

```text
/gyskills
目标：<UI / presentation / narrow reversible bugfix>
模式：autonomous
详细度：lite

请生成紧凑的 requirements.md、design.md、tasks.md。合并没有决策边界的草拟与审查，省略不适用的状态、并发、数据、外部效果章节。不要 feature flag 延迟开启、日历观察或人工审批暂停。若没有真实完整性风险，不要求 spec-audit.md 或 spec-state.json。
```

## High-risk money/security run

```text
/gyskills
目标：<支付/账本/权限/敏感数据/迁移目标>
模式：autonomous
详细度：high

必须覆盖实际涉及的金额语义、幂等、并发、回滚、可观测性和证据边界。需要激活时使用同次交付的确定性证据门，禁止“观察 14 天后再开”类时间门。完成 R/D/T 后运行 Final Integrity Review，并同步 spec-audit.md 与 spec-state.json。
```

## Approval-gated run

```text
/gyskills
目标：<目标>
模式：approval

先完成需求并报告会改变业务语义、公共合同或不可逆结果的决策，等待我确认后继续；不要在每个普通 Gate 后自动暂停。最终按所选详细度运行适用的 Gate F。
```

## Upgrade existing spec

```text
/gyskills
请升级 .gyskills/specs/<name> 的 requirements.md、design.md、tasks.md。
读取现有 spec-audit.md 和 spec-state.json（如存在），从最早未通过或已失效的检查开始。保留仍有效的稳定 ID 和 executor 进度；不要仅做格式优化，不要修改业务代码。
检查上下文冲突、重复行为/所有权、mock/fake/live 证据边界、无依据断言和 verifier overclaim。发现上游缺陷时回退修订并重新验证受影响下游；不要通过增加日历等待、审批队列或额外防御 gate 掩盖未决决策。
```

## Resume

```text
/gyskills
继续 .gyskills/specs/<name>。读取 spec-state.json 和 spec-audit.md（如存在），从最早未通过或已失效的 Gate 开始。保留任务 checkbox、Status 和 Completion evidence，不重置 executor 进度；必要时运行 --lifecycle execution。
```

