---
name: sigil-combat
description: 在修改或排查 SigilCombat 的攻击请求与结果、CombatFlow、碰撞追踪、目标选择、战斗能力任务或武器动画连接时读取。
---

# Sigil 战斗机制

2026-12-25 静态核对依据为下列源码及 Sigil 的 source 目录树 8b4af93146e7e6c5471d6a7a5fd6117ffc61f5cf。
以所在仓库的实际锁定版本为准。使用前核对涉及的模块差异，运行结果另查对应版本的实测证据。

## 来源与读取入口

source/ 从 Sigil 仓根解析。其余源码路径相对模块根，模块根为 source/SigilCombat/Source/SigilCombat/。

- Public/SigilCombatSystemComponent.h 与对应 Private 实现。
- Public/CombatFlow/SigilCombatFlow.h 与对应 Private 实现。
- 追踪任务读取 Public/Collision/SigilCollisionTraceInstance.h、
  Public/AbilitySystem/Tasks/SigilAbilityTask_CollisionTrace.h 及对应实现。
- 目标与武器任务分别读取
  Public/Targeting/SigilTargetingSystemComponent.h、
  Public/Weapon/SigilWeaponActor.h 及对应实现。
- SigilCombat.Build.cs 第 18、30–31 行公开依赖 SigilGas，私有依赖包括 Niagara、CascadeRuntime。
  source/SigilCombat/SigilCombat.uplugin 第 43、47 行声明 Niagara、Cascade。
  子弹定义的 UParticleSystem 前置声明见 Public/Bullet/SigilBulletDefinition.h 第 17 行。

## 已核实的接口约束

- CombatFlow.Initialize 解析 Owner 的 CombatComponent，
  并据此设置初始化状态。
- HandleAttackResult 在 CombatComponent 无效时返回；
  有效时记录最近结果，再调用有效的结果 Processor。
- HandlePreGameplayEffectSpecApply 与
  HandleGameplayEffectExecute 的默认实现为空扩展点，
  不能描述成已经实现了具体伤害计算。
- CombatFlow 头文件明确提醒：客户端 OnRep 初始化可能晚于
  FastArray 回调，初始化之前不能分发结果。

## 处理当前任务

从请求产生处追踪组件、Flow、结果容器与 Processor。
涉及复制时同时读取初始化和回调路径，区分本地处理与远端处理；
涉及碰撞时同时追踪任务启动、命中回调和停止。
能力通用语义读取 sigil-gas，装备到战斗的连接读取 sigil-arsenal。

## 范围

覆盖可复用战斗机制与连接点。
不定义游戏招式、伤害数值、敌人决策或库存策略。
