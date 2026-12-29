---
name: component-library
description: Use when 复用已有控件、补状态、检查缺件时使用。
version: 1.0.0
author: Game Art Director
license: Proprietary
metadata:
  hermes:
    tags: [game-art, production]
    related_skills: []
---
# 组件库｜一物多用，状态独立
## When to Use
复用已有控件、补状态、检查缺件时使用。

按玩家行为和信息职责命名 id，不按视觉所在位置。先查原组件的固定角、可伸缩面、内距、文字策略与状态。相同职责优先复用；改长短先试伸缩；改变交互或结构才派生新件。相同颜色不等于同一用途，概率数据行不应复用立体购买按钮。

`art.py component-check` 对照页面引用、uses 参数、states 与 slots，拒绝缺失状态、无归属组件、重叠槽位及同名导出。一个组件各状态画布相同、基准点一致；按下的视觉位移在画布内实现，不裁紧丢掉偏移。把 disabled、locked、owned 的业务差别写清，移动端不因桌面参考强加悬停。

审核前列出“组件 → 使用页 → 最长文案 → 最坏状态”，改共享件须回看所有使用页。程序只能发现已声明状态的缺件，不能替策划推导缺失需求。

命令均追加私有批次的 contract.json 路径，字段和执行顺序见 knowledge/production.md。
改版时用 `art.py impact 旧合同 新合同` 对照同项目两份合图，列出变动状态及直接使用页。回到具体状态逐个查最小宽与常规宽，尤其核删除件原来的使用页。没有声明的依赖、动态文案变化仍需人工追踪。
