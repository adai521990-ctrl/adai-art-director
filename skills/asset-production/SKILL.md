---
name: asset-production
description: Use when 批准页面要拆件、建立资源清单或准备无字底板时使用。
version: 1.0.0
author: Game Art Director
license: Proprietary
metadata:
  hermes:
    tags: [game-art, production]
    related_skills: []
---
# 资产生产｜把效果图变成可装配的件
## When to Use
批准页面要拆件、建立资源清单或准备无字底板时使用。

先确认唯一页面与所需部件。依次取原始图层、可复用原件、授权辅助抠图；遮挡区补绘必须标为重建。没有原层的合成图不能承诺无损分层。源件保留原坐标、裁切与基准点，独立部件按约定导入 sheet.png；上游图层与摆位证据另留私有工程。

将 text 标成 dynamic、fixed 或 none。数量、价格、本地化标签属于动态文字，底板不得烘字；固定艺术字可独立成件，字外光归属要明确。状态变化只调整对应件。深浅底查半透明边、内孔、断线，回到原画布复合，检验偏移、光影重复和被挡部分。

`art.py asset-manifest` 给出应交项、来源框、状态、引用页、像素摘要和九宫格。清单可以先于 PNG 生成，不能反过来证明文件已交齐；整包运行 delivery-check。严禁将真实素材或其摘要加入通用库。

命令均追加私有批次的 contract.json 路径，字段和执行顺序见 knowledge/production.md。
