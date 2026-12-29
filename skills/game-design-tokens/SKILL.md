---
name: game-design-tokens
description: Use when 定义项目参数、判断画风漂移，区分数据与艺术判断。
version: 0.9.8
author: Game Art Director
license: Proprietary
metadata:
  hermes:
    tags: [game-art, production]
    related_skills: []
---
# 设计参数｜哪些必须相同
## When to Use
定义项目参数、判断画风漂移，区分数据与艺术判断。

用 `art.py token-check` 校验名字、值与类型，`component-check` 查引用。参数名描述职责而非眼前颜色，例如 action-fill 而非 green。硬值 px 记录源稿像素，color 用六位十六进制；光向、材质描述、相对厚度目标和例外先写 note，附私有样件代号。不要拿某个项目数字当跨项目默认值。

对照三类证据：画布安全边、底板尺寸、字区净宽可量测；倒角比例、主光宽度用最小件与最大件同尺度比较；力量感、历史气质等列作评审意见，不伪造数值阈值。改一个公用值，反查 uses 里的依赖，再看引用控件所在页面及其反例状态。

例如提高主按钮亮度前，先看已领、禁用和次级操作能否保持退后。参数合法只说明数据符合格式，不说明实际 PNG 已使用它，更不说明风格一致。

命令均追加私有批次的 contract.json 路径，字段和执行顺序见 knowledge/production.md。
