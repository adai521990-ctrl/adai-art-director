---
name: image-editing
description: Use when 修改、拆件、透明提取、修复或扩图。优先保护原件。
version: 0.9.0
author: Game Art Director
license: Proprietary
metadata:
  hermes:
    tags: [game-art, workflow]
    related_skills: []
---
# 编辑｜版本、范围、可逆性
## When to Use
修改、拆件、透明提取、修复或扩图。优先保护原件。

记录底图身份、镜头、尺寸、用户手改处和指定蒙版。批注线不属于成品。需要原像素时先找源层或在同画布遮罩合成，不能仅靠提示词锁区。改色优先局部颜色调整；需要新结构才重绘。多次失焦退回最后清晰版。

只改矩形：用 `art.py qa 输出.png --base 原图.png --edit x,y,r,b` 查范围外全部 RGBA 通道，右下开区间。不规则形还需检查矩形内部遮罩外像素。差异为零不代表目标改对。拆件检查真实 Alpha、缩放边、深浅底、残留及遮挡补画，按坐标合回；报告原层、辅助提取和重建之间的区别。扩图按原裁切框回看同尺度与接缝。

检查不通过时保留原件及差异证据，不把重绘宣传为无损。
