---
name: engine-handoff
description: Use when 打图集、准备开发清单、复核实际交付时使用。
version: 1.0.0
author: Game Art Director
license: Proprietary
metadata:
  hermes:
    tags: [game-art, production]
    related_skills: []
---
# 引擎交付｜核坐标与版本
## When to Use
打图集、准备开发清单、复核实际交付时使用。

按共同加载与更新周期分批，避免把大背景和高频小图粗暴混装。`art.py atlas-pack` 按高度和名称稳定排布，槽位之间留透明隔离，不旋转、不剪透明边、不过度压缩。溢出即分批；透明留缝不是边缘扩色，真机需看双线性过滤和缩放后的串色。

`engine-export` 按合同输出指定目标的 JSON。源框 XYXY 与图集 XYWH 不混用；以不对称角和上下不同色的测试件核查纵轴及四边顺序。Unity 用左下原点和左下右上 border；Cocos、Godot 的本清单用左上原点和具名四边。不要把本约定直接当作某一版本引擎的原生序列化格式。

`delivery-check` 在相同环境复建并逐文件比对，漏件、额外文件、错版要回原输入查。真机核锚点、贴图采样、状态切换、最长文字及九切四角。清单输出、程序导入和真机验收是不同结果；未见引擎实测只写“交接数据已核”。

命令均追加私有批次的 contract.json 路径，字段和执行顺序见 knowledge/production.md。
确认 delivery-check 成功后，`art.py handoff-zip` 仅打包图集、单件、资产清单和目标引擎 JSON。`handoff-check` 在构建机用同一批次复验。先核对接收方和授权，交接包含项目资产，绝不推到通用仓库。对方收到后核 SHA256，再核实际引擎。
