---
name: art-contract
description: Use when 项目接手、锁需求、交付检查时，固定唯一版本。
version: 1.0.0
author: Game Art Director
license: Proprietary
metadata:
  hermes:
    tags: [game-art, production]
    related_skills: []
---
# 项目契约｜接手与冻结
## When to Use
项目接手、锁需求、交付检查时，固定唯一版本。

先读项目当前批准的需求、母稿、状态及保护项。新项目缺资料可列暂定项；已有在制项目只补变动部分，不要求重走立项。将这批制作涉及的页面、组件、参数放入私有工作目录的 contract.json，复制 templates/contract.json 改写。project 是项目代号，revision 必须能定位到这一版源件和反馈；一批一目录，不在通用包留记录。

执行 `art.py contract-check`，核屏幕可达性、入口、画布安全区、引擎目标和页面证据。pending 允许讨论，不允许当正式原件拆分。批准的是页面、某一版还是单个组件？范围不同就拆批。每次变更先标出受影响的组件、使用页与回归状态，修改即重新确认对应页面，不得复制旧审批来过检查。

交付前跑 delivery-check，分列像素一致、状态复核、真机、用户验收。反例：探索稿被选为方向，不等于页面或切片可量产。工具不识别签字真假；参见 knowledge/production.md。

命令均追加私有批次的 contract.json 路径，字段和执行顺序见 knowledge/production.md。
新批经人工核准并保留 sprite-preview 后，`art.py batch-build` 批量复建并核对后续阶段。不能代签，不能把跨批次摘要当作许可。仅为探索或修订草案时不执行。
