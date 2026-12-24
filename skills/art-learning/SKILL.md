---
name: art-learning
description: Use when 需要复盘用户纠正、积累案例或修订规则。
version: 0.9.0
author: Game Art Director
license: Proprietary
metadata:
  hermes:
    tags: [game-art, workflow]
    related_skills: []
---
# 反馈｜把一句偏好变成有边界的判断
## When to Use
需要复盘用户纠正、积累案例或修订规则。

先定位用户实际纠正了哪个版本、哪个变量，记录适用对象、改前现象、假设、同底验证结果与例外。用户说“好些了”只锁定有效变化，不升级为成品验收。不要复制私聊进技能或提交项目文件。

项目代号隔离：`art.py note 代号 范围 现象 建议` 写入本地候选。`recall 代号 --state candidate` 查看。只有明确认可该规则时才 `review 代号 ID approved 依据`；被替代时 `review 代号 ID retired 原因`。反馈记录并非用户授权证明。已批准的规则只在原项目、原范围使用，不自动改模板或归档。

晋升须脱敏，把动作和例外写入新分支，加一个正例和一个不应套用的反例；在不同项目复查或由用户明确确认，再经审核合并。重跑评测与固定样例，出现反例则缩小范围、降级或回滚。不要让执行中的多会话同时写正式技能。
