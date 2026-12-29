---
name: ui-system-extension
description: Use when 用户要求从一个界面延展系统、规划页面与状态时使用。
version: 1.0.0
author: Game Art Director
license: Proprietary
metadata:
  hermes:
    tags: [game-art, production]
    related_skills: []
---
# 系统延展｜从入口走到结果
## When to Use
用户要求从一个界面延展系统、规划页面与状态时使用。

只沿策划已确认的玩家行为延展，不从美术参考凭空补玩法。每屏写入口、目标、主动作、成功落点、失败恢复、返回，再填 screens 的 links、purpose、states 和 components。弹窗若只改变当前信息，不必为每个红点建新页面；独立操作与返回路径才值得单独建页。入口不能到达的独立系统拆为另一批，不能捏造跳转骗过检查。

先走一条最短成功路径，再走断网、无资格、已完成、超长数值和中途取消。以购买为例：商品选择 → 确认消耗 → 等待 → 到账或失败 → 回到原滚动位置。资料缺失的落点注明待定。选择共享控件最多或信息密度最高的一屏先做样页，同职责确认后再向相邻页面延展。

`art.py contract-check` 只验证所声明的有向图；付费回执、返回栈、弹窗遮盖和连点仍要在真实原型或引擎中复验。支线未确认时只交地图草案。

命令均追加私有批次的 contract.json 路径，字段和执行顺序见 knowledge/production.md。
