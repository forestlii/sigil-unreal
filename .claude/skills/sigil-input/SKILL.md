---
name: sigil-input
description: 在接入、修改或排查 SigilInput 的输入配置、Checker/Processor 路由、输入缓冲，以及 Pawn/Controller 输入建立与清理问题时读取。
---

# Sigil 输入框架

2026-12-25 静态核对依据为下列源码及 Sigil 的 source 目录树 8b4af93146e7e6c5471d6a7a5fd6117ffc61f5cf。
以所在仓库的实际锁定版本为准。使用前核对涉及的模块差异，运行结果另查对应版本的实测证据。

## 来源与读取入口

source/ 从 Sigil 仓根解析。其余源码路径相对模块根，模块根为 source/SigilInput/Source/SigilInput/。

- Public/SigilInputSystemComponent.h 与对应 Private 实现：
  Owner、MappingContext、配置、输入建立/清理及缓冲入口。
- Public/SigilInputControlSetup.h 与对应 Private 实现：
  Checker 判定和 Processor 筛选。

## 已核实的接口约束

- InputSystemComponent 的头文件要求 Owner 为 Pawn 或 PlayerController。
- ControlSetup 的 InternalCheckInput 遍历有效 Checker；
  任一检查失败即拒绝，没有 Checker 时返回允许。
- FilterInputProcessors 使用 HasTagExact 与 TriggerEvents.Contains；
  不能假定父标签自动匹配子标签。
- Pawn 重启时若存在输入组件，先清理，再检查组件是否仍存在，存在才重新建立。
  Controller 变化有旧 Controller 时只清理，重新绑定由重启路径处理。
  见 Private/SigilInputSystemComponent.cpp 第 217–239 行。
- 本地 PlayerController 在 SetupInputComponent 调 BindPlayerControllerInput，确认绑定成功后调用
  SetGameplayRoutingEnabled(true) 开启玩法路由。绑定与路由分别检查。
  解绑时若路由开启且存在按住的输入，先尝试中和旧接收者的输入，再关闭路由、移除自有映射、清理瞬态状态，按句柄释放自有事件和值绑定，保留借用的值绑定。
  见 Public/SigilInputSystemComponent.h 第 60–73 行和 Private/SigilInputSystemComponent.cpp 第 87–171、396–495 行。

## 处理当前任务

1. 从实际 Owner、InputMappingContext、InputConfig 和 ControlSetups
   追踪到当前输入的 Checker 与 Processor，先区分未绑定、被过滤和未处理。
2. 缓冲任务继续读取组件中对应窗口的开启、消费和结束实现；
   不把枚举名称当作完整优先级或时序契约。
3. 生命周期修改同时检查 Pawn 重启、Controller 更换、路由开关和解绑后的自有与借用句柄。
4. 若 Processor 调用 GAS，只追加读取对应能力入口和 sigil-gas；
   不在这里复制 GAS 激活规则。

## 范围

覆盖通用输入配置、路由和生命周期。
游戏按键方案、角色动作含义及 UI 输入策略由消费项目或相关 Skill 负责。
