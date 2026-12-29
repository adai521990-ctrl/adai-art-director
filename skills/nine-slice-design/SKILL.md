---
name: nine-slice-design
description: Use when 确认边距、检查框体伸缩与拼接问题时使用。
version: 1.0.0
author: Game Art Director
license: Proprietary
metadata:
  hermes:
    tags: [game-art, production]
    related_skills: []
---
# 九宫格｜固定、延展、复验
## When to Use
确认边距、检查框体伸缩与拼接问题时使用。

用成品 PNG 画布像素测左、上、右、下边距，包含外投影和固定圆角。四角不缩放，横边只沿横向延展，竖边只沿纵向延展，中心双向伸缩。切线选在稳定净边。连续瓦纹更适合平铺，异形题签、中心徽章和边角飘带另层；不能正确伸缩的组件用 null，不用全零冒充固定图。

`art.py nine-slice` 实际生成每个可切状态的六种压力样张：最小正中心宽、原始、加宽、极宽、加高、双向。极限宽只用于暴露错切，不是文案最小可用宽。固定角逐像素核对后，人工比较接缝、亮边宽度、阴影断点和纹样节奏。若中心收缩到一像素时变形，先回源定位切线，不要整体拉图。

最小交付证据：边距顺序、最小可用内容宽、异常状态样张与判断。工具验证角块并不判断设计师选的切线对错；实际引擎的过滤、缩放、平铺仍需验证。

命令均追加私有批次的 contract.json 路径，字段和执行顺序见 knowledge/production.md。
