---
name: sprite-processing
description: Use when 从无字合图切出有明确名称和状态的独立 PNG。
version: 0.9.8
author: Game Art Director
license: Proprietary
metadata:
  hermes:
    tags: [game-art, production]
    related_skills: []
---
# 雪碧图｜先定位再命名
## When to Use
从无字合图切出有明确名称和状态的独立 PNG。

用槽位而不是非透明像素的首行排序。声明每件四条边，左上原点、右下不含；一格可含多片互不接触的装饰。粒子或阴影跨格时先在工程中拆层。只有纯截图、存在粘连或底色不透明时，不冒充自动分割；先找原层制作透明合图。

页面获准后，`art.py sprite-preview` 生成带编号、状态、深浅底的 proof.png 和 review.json。按手工确认的组件表逐件核对正常、按下、失效、投影、可见负形及完整边界。若颜色或形态相似，先隐藏一层作对比。缩略预览不代替原像素检查。

人工确认后将摘要和依据填入 review，执行 sprite-split；不得将生成摘要当作验收。若前后换位或内容更新，另建批次重新复核。复验先比原框 RGBA，再看装回实屏后是否保持原始锚点。脚本不自动去字或推断语义。

命令均追加私有批次的 contract.json 路径，字段和执行顺序见 knowledge/production.md。
