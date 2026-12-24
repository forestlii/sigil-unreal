# Sigil Unreal 项目工作流

## 项目概览

Sigil Unreal 是通用 UE C++ 源码插件仓；游戏专有规则和集成约束由消费项目维护。
插件声明和依赖按仓库内 source/*/*.uplugin 与各模块 Build.cs 读取。
本次核对的 12 份插件描述符 EngineVersion 为 5.9.0，均不含内容资产。
Host/Host.uproject 第 3 行的 EngineAssociation 为 5.8，仅描述测试宿主的关联。
运行前核对消费项目锁、实际引擎和目标分支，声明值不能证明编译或加载成功。
来源为 2026-12-25 对 Sigil source 树 8b4af93146e7e6c5471d6a7a5fd6117ffc61f5cf 及 Host 清单的静态核查。

本文件是 Claude/Codex 共用规则入口；具体框架知识由获批的项目 Skill 按需提供。

## 代码结构

- source/：插件源码，公开接口与实现位于各插件的 Source 模块中。
  当前插件为 SigilInput、SigilGas、SigilCombat、SigilMovement、
  SigilInventory、SigilInteraction、SigilCamera、SigilUI、SigilEffects、
  SigilArsenal、SigilSave、SigilNarrative。
  来源：source/*/*.uplugin。
- 模块类型、加载阶段和依赖以对应 .uplugin 与 Source 下的 Build.cs 为准。
  已核对的跨插件依赖：SigilCombat → SigilGas；
  SigilArsenal → SigilGas、SigilInventory、SigilCombat。
  来源：对应插件描述文件及同名模块 Build.cs。
- Host/：验证宿主，包含 Host 与 HostEditor 目标；
  Host.uproject 通过 AdditionalPluginDirectories 的 ../source 引用插件。
  来源：Host/Host.uproject、Host/Source/*.Target.cs。
- docs/：现有中英文使用文档。
- source/<插件>/MD/devlog/decisions.md：已有插件决策记录按任务读取。
  是否版本化以 .gitignore 和 Git 实际状态为准。
- 根目录记忆.md 是已有本地接力文件，受 Git 忽略。
  有文件时先读，但历史状态和验证结论须核对来源；跨设备不能依赖它。
  不另建第二份活记忆，不把记忆当成批准记录。

README 当前未列出 SigilSave、SigilNarrative；入门文档中的九插件和
junction 描述与 Host 清单不同。按实际清单判断结构，不自动修订这些文档。

## 构建与验证

以下是从文件发现的入口，不代表已经执行成功：

- docs/getting-started.md 提供：
  <EngineRoot>/Engine/Build/BatchFiles/Build.bat HostEditor Win64 Development -project="<repo>/Host/Host.uproject" -WaitMutex
- source/SigilArsenal/MD/devlog/decisions.md 记录 Automation 命令片段：
  Automation RunTests Sigil

引擎绝对路径、本机工具链及完整测试启动参数尚未核验。
实际执行前确认路径、目标、验证范围和授权。

验证记录写明命令、实际版本、执行项、退出状态、证据位置和未验证项。
编译、插件加载、Host 测试、消费项目验收和打包分别记录。

## 开发流程

1. 理解需求：确认职责、来源、验收条件、非目标和涉及的仓库。
2. 只读核对：检查规则入口、Git 状态、实际源码及当前任务匹配的 Skill。
   区分文件证实事实、历史记录和待确认事项。
3. 方案审核：提交范围、接口影响、依赖变化和验证计划。
   方案获批不自动扩大实施、验证或跨仓授权。
4. 实施：只在已明确授权的文件与行为范围内操作，保留现有未提交修改。
   遇到同文件冲突先报告，不切分支、清理或覆盖来消除冲突。
5. 验证与交付：仅运行获准检查，写后回读；报告实际结果及未验证项。
   Git 提交与推送按本仓任务的明确授权处理。

## 项目约束

- Sigil 保存通用能力与接口约束；ProjectSpecter 保存游戏专有规则及集成约束。
  跨仓使用明确的来源路径与实际 commit，不复制通用实现说明，
  不因消费项目需求擅自改变仓库边界或接入方式。
- 不顺带重构、不覆盖现有改动；拆文档不构成业务代码或引擎修改授权。
- 保留已有规则、源码、配置和文档；不以模板覆盖。
- 凭据、模型登录信息、.local 和私人知识库内容不进入 Git。
- 个人项目版权署名使用：
  Copyright (c) 2026 Likeon. All Rights Reserved.
- 对外文档沿用英文主文件与 .zh-CN 中文文件，分别完整成篇。
- 提交标题使用：@ type: 中文描述 | English description
- 新文档和工具遵守项目归档规则，不在根目录散放文件。

上述职责、授权、署名及归档约束来源：Likeon 本轮任务及全局项目指令。

工作台相关任务必须显式获得工作台 checkout 路径，并读取其
docs/ONBOARD-LAPTOP.md 与 docs/WORKFLOWS.md；不得假定自动发现兄弟目录。
文档读取不等于云端连接，不复制台式机节点凭据或将 laptop 注册为第二个 home-windows。

## 项目 Skill

现有 13 个项目 Skill（Likeon 于 2026-09-15 批准），覆盖全部 12 个插件，
SigilNarrative 拆为 runtime 与 authoring：
sigil-input、sigil-gas、sigil-combat、sigil-inventory、sigil-arsenal、sigil-movement、
sigil-camera、sigil-effects、sigil-interaction、sigil-ui、sigil-save、
sigil-narrative-runtime、sigil-narrative-authoring。

后续按职责独立、源码路径明确、会重复使用的框架或工作流拆分，
不按目录机械生成，不预设数量。

新增或修改前依次完成：
1. 提交名称、真实触发条件、覆盖与不覆盖范围、来源路径和依赖，供负责人审核。
2. 候选获批后，只读取必要源码，展示完整 SKILL.md 草稿和准确文件列表。
3. 获得明确写入授权后，仅写获批文件。

位置为 .claude/skills/<name>/SKILL.md。
description 必须支持按任务选择；只加载当前任务匹配的 Skill。
辅助文件确有必要再提议。修改共同入口必须单列范围，不随 Skill 写入。

### Claude Code / Codex 共用 Skill 接入

- `.claude/skills/<name>/SKILL.md` 是共用正文；`.agents/skills/<name>/SKILL.md`
  仅保留同名、同描述、相对链接和读取要求，供 Codex 发现，不另存业务规范。
- 选择 Skill 后完整读取共用正文；相对引用按原文所在目录解析，原文明示仓库根或模块根时遵从该基准。
- 正文变化只更新正文或既有引用文档；名称、触发描述或源路径变化时，在同一交付中同步薄入口。
  新增独立模块沿用上文审核流程，准确文件清单同时列正文与入口。
- 实质修改在已有任务记录或 devlog 留下修改、原因、验证和遗留事项；模块接口、配置、
  制作方法或验收变化时检查对应 Skill 及引用文档。不为每次修改新增 Skill。
- 事实性知识回写在当前授权范围内完成；共同方法、模块边界及审批规则的变更仍按既有审核要求处理。
- 独立工作区或新会话先核对实际规范版本；聊天、全局 Skill 更新不会自动同步项目文件或其他工作区。
  缺失、冲突或断链须报告，不生成替代正文。
- 每个事实只保留当前生效的说明。变更时替换失效段落，连同标题、步骤、示例和待办一起核对。
  历史差异查版本库和原始证据。证据冲突时标明未知及核对入口，停止使用存在冲突的结论。
  同一次交付说明受影响的 Skill、依据和验证，或给出无需更改的原因。

来源为 Likeon 2026-09-21 的共用接入要求、2026-12-25 的当前版本要求，以及 bootstrap-project-workflow 的 references/shared-skills.md。

## Skill 检查与提交

Likeon 2026-12-25 批准日常与提交前检查。以下命令从独立仓根执行，使用 Python 3.10 或以上和 PyYAML 6.0.3。若当前解释器缺少依赖，可用 `python -m pip install --only-binary=:all: --no-deps --target Saved/SkillChecks/packages PyYAML==6.0.3` 准备项目内依赖。

1. 涉及模块行为、接口、验收或知识时，执行 `python -B scripts/skills/skill_gate.py`，对照实际目标文件和调用方，现行说明只保留有效版本。
2. 提交前运行 `python -B scripts/skills/skill_gate.py --staged`，检查对象为 Git 暂存区。删除和改名也要复核。不能借用暂存区外的修正。检查器自身有修改时先确保运行的脚本与暂存内容相同。
3. 退出码 1 表示确定错误或检查未完成，修正后重查。退出码 2 表示待独立复核，在暂存区外的 UTF-8 任务记录中复制输出的整行 `Skill-Review <摘要>`，每个候选单列 `- 模块名 | 已更新或无需更新的结论、源码位置与证据`。workflow 表示共同规则和检查工具，unmapped 表示须先明确责任模块。保留复核者、日期和证据。执行 `python -B scripts/skills/skill_gate.py --staged --review <记录路径>`，内容改变后重查。
4. 通过检查才按授权提交，提交信息保留结论与依据。工具只核对记录与差异的对应关系，独立复核者判断内容是否充分。命令不写源码，不注册 Git 钩子，不自动发布。入口变更后在独立检出目录复查并刷新 Codex 发现，抽取一项读到实际源码。回归执行 `python -B -m unittest discover -s scripts/skills -p "test_*.py"`。
