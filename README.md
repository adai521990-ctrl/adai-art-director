# Game Art Director · 综合游戏美术工作流 v1.0.0

**把不同项目踩过的坑变成下一次能复验的做法。** 这是本地优先的技能库和辅助工具，不是图像生成模型。可以不联网、不接入付费绘图接口使用。通用仓库只含方法、去标识案例、模板、评测与代码。项目原图、索引、底稿、审批证据和凭据不随发布包分发。

## 1.0 的交付流程

改动一个按钮，哪些页面需要重看？源稿确认后，怎么避免把审核资料一起发给开发？1.0 把这两件事串起来。工具默认留在本机，不联网、不自动批准、不上传素材。

|阶段|命令|结果|
|---|---|---|
|版本对比|`impact 旧合同 新合同`|对照两份合图、组件、参数及页面，列出需回看的直接引用|
|批量构建|`batch-build 合同`|要求已确认的预览和当前摘要，检查既有文件后补齐缺失阶段并复验|
|开发包|`handoff-zip 合同`|只将交付白名单中的产物写入批次目录下的 handoff.zip|
|复核|`handoff-check 合同`|重新核对整个批次和开发包，返回 SHA256、文件数和批次摘要|

```sh
python -m pip install -r requirements.txt
python -X utf8 art.py --version
python -X utf8 demo.py ../sample-shop
python -X utf8 art.py batch-build ../sample-shop/contract.json
python -X utf8 art.py handoff-zip ../sample-shop/contract.json
python -X utf8 art.py handoff-check ../sample-shop/contract.json
python -X utf8 demo.py ../sample-badges --scenario badges
python -X utf8 art.py handoff-zip ../sample-badges/contract.json
```

两种演练只用脚本生成的测试形状：竖屏商店包含可切片三态控件和三个目标引擎；横屏成就页只交 Cocos 两个不可切状态。不要将样例的审核记录用于生产。源代码 ZIP 不含任何真实素材；`handoff.zip` 则是**项目私有开发文件**，不是可以公开的源码包。

**从 0.9.8 升级**：沿用 schema 1 合同，不改历史原件；固定 Python 与 Pillow 环境后复查旧批次。`plan`（非盲测）、检索和反馈需要显式设置外置 `GAD_DATA`。没有旧数据时可在 Git Bash 执行 `export GAD_DATA="$HOME/.gad-private"`，PowerShell 用 `$env:GAD_DATA = "$HOME/.gad-private"`。旧库先停写、备份核对再指定原有外部目录；不自动迁移或合并。无需数据库的命令可独立使用。

## 资产生产演练

安装依赖后执行 `python -X utf8 demo.py ../synthetic-batch-01`，新建独立合成演练目录，一次跑通十项命令。查看 `delivery/sprite-preview/proof.png`、`delivery/nine-slice/` 和 `delivery/atlas-pack/atlas.png`。脚本不读取项目图片。真实制作**不要**用演练审批，复制 `templates/contract.json` 到私有批次，按 [生产手册](knowledge/production.md) 分步操作。

|专项|对应工具（art.py 子命令）|
|---|---|
|art-contract / ui-system-extension|contract-check：锁版本、查入口可达性与页面待批项|
|game-design-tokens / component-library|token-check / component-check：参数类型、状态、尺寸、依赖与切片参数|
|asset-production / sprite-processing|sprite-preview / sprite-split / asset-manifest：逐格深浅底审核、按坐标切图、生成清单|
|nine-slice-design|nine-slice：实际伸缩并比对固定角|
|engine-handoff|atlas-pack / engine-export / delivery-check：生成图集与交接 JSON，逐件复建核交付|

这是显式槽位切图，不从任意扁平截图自动恢复原图层，不代表已完成开发接入。

## 快速上手

完整 ZIP 解压后包含 29 个核心技能、两个独立风格包、源码与测试。只看手册可跳过 Python。使用检索或反馈前，先将环境变量 `GAD_DATA` 指向仓库之外、当前用户私有的目录；示例用演练数据，禁止把实际项目图、索引和反馈写入发布目录。

- 构图：`python -X utf8 art.py compare templates/variants.json`。以同一奖励入口为例，逐对列出空间结构差异，忽略颜色、纹样和自由说明。`same` 表示四个标签相同，`one-axis` 提醒人工判断单一变化是否足够。只适用于结构探索，不审同构配色稿，不读取像素。
- 层叠：`python -X utf8 art.py layout templates/layers.json`。示例穗带只压衣角，进入 `review` 等目视复查。把穗带左边移到 120、上边移到 200，会撞到握持和留空区；将其角色改为 action 仍会报告 overlap。不要为了通过把控件标成装饰。
- 试读：`python -X utf8 art.py plan demo '新界面多方案，处理主次和贴纸感' --blind`。不检索历史，输出专项建议。实战按当前任务取舍，不强制多张成图、外部搜索或并发评审。
- 纸面练习：按 `knowledge/compositions.md` 选择骨架，`templates/reference.md` 和 `templates/style-review.md` 分别记录取舍与复验。`evaluations/design-errors.md` 是人工推演题，未纳入机器得分。

### 布局与构图数据约定

布局使用整数像素和半开矩形 `[左,上,右,下]`。`elements` 中的 `id` 唯一，`box` 必填，`role` 默认 generic，`z` 默认 0，越大越靠前；同层不放行。默认所有对象必须在安全区内且相互分离。`overlaps` 每对仅一条，填写 `front`、`back`、`reason`，引用实际相交对象。只有双方均为 art 或 decor 且层序正确才列入 `review`；text、price、action、hitbox、generic 不豁免。文字穿插可拆出非文字装饰层。不要把同一按钮的字、底、触控区当互斥兄弟；热区另列一份检查。

`protected` 是禁盖矩形，含独立 `id`、`box`。指定 `owner` 时矩形必须完全在所属元素内，且仅该元素自身豁免。保守查所有其他对象，即使 z 较低也报告，复杂遮罩需分层拆框或目视。无 owner 就是全局留空。它不替代 `qa --base` 像素差分。`review` 非空不等于验收；几何通过时命令仍返回 0，发现硬错误返回 1，声明非法返回 2。

构图文件顶层 `variants` 至少两项，`id` 唯一。字段：`skeleton` 舞台 stage、环形 radial、分割 split、叠卡 stack、框景 frame、网格 grid、列表 list、路径 path；`anchor` 取 left/center/right/top/bottom/distributed；`flow` 取 down/across/diagonal/inward/outward/loop；`depth` 取 flat/layered/breakout。保持同一功能、画幅与状态；对照任务可加 brief。程序仅比较自报标签，不判断画面是否真的不同。

## 从一句需求开始

让主美读取 `skills/art-director/SKILL.md` 与你当前项目的规则，再说：“按我指定的底稿，只减轻框体重量，不改人物、奖励和文案。”主美应先分清是装饰太密还是轮廓太挤，给出同一底图下的可复查对照，不先重画整屏。新项目先复制 `templates/project.md` 到自己的私有目录。没有终端也能按 Markdown 手册工作。

**使用环境**：Python 3.10 或更新，安装 Pillow。到本目录运行，Windows 用 `python -X utf8`。在隔离环境需要时运行 `python -m pip install -r requirements.txt`。

```sh
python -X utf8 art.py plan demo "排行榜标题太重，只改框体"
python -X utf8 art.py recall demo "像按钮"
python -X utf8 art.py layout templates/layout.json
python -X utf8 art.py bench
python -X utf8 -m unittest discover -s tests -v
```

`plan` 给出需要读取的专项、相近案例、该项目已认可的反馈和素材候选。选择依据由主美按页面、状态和版本再次核实。`--blind` 禁用参考和经验检索，不代表隔离了当前会话记忆。正式盲测需使用无答案的新上下文，详见 `evaluations/README.md`。`art.py prompt "描述"` 组装默认品质词并防重复；`--omit` 仅应明确取消时用。它不发送生成请求，具体模型由本地工具负责。

## 建自己的本地图库

```sh
python -X utf8 art.py index demo "参考目录" "另一个已授权目录"
python -X utf8 art.py find demo "奖励" --limit 3
python -X utf8 art.py find demo --like "最新底图.png"
python -X utf8 art.py inventory "素材目录"
```

- 代号以小写英文字母开头，后接小写、数字、下划线或短横线。每个代号单独重建，**每次列出要保留的全部目录**。串行扫描 PNG/JPG/WebP 首帧，坏图或空集不会替换旧索引。移动、改动或新增文件后重建。丢失或时间/大小改变的旧记录默认略过。不要索引整块磁盘。
- 文本检索按文件名与相对子路径的连续双字重合；图像检索按低分辨率 RGB 和灰度边缘差排序，距离越小越接近。两者并用先筛名称，再按相关度与距离排序，最多六项。不是语义向量模型，不能判断来源、授权或美术质量。`inventory` 统计尺寸、Alpha、相同 RGBA 像素和损坏项，不移动文件。
- SQLite 不再默认写入工具目录。未指定私有目录或指定到工具内部时拒绝打开数据库。跨版本共用时，把环境变量 `GAD_DATA` 指向本机同一个私有数据目录；每个信任域用独立目录。代号是逻辑过滤，不是访问权限。不要同步在线 SQLite 或提交包含路径的输出。

## 改图与评审

```sh
python -X utf8 art.py qa "透明拆件.png" --transparent --size 96x85
python -X utf8 art.py qa "结果.png" --base "原件.png" --edit 18,278,733,483
python -X utf8 art.py layout templates/layout.json
```

数字仅为示例。输出 JSON；退出 0 表示所选机器检查未发现错误，1 表示有检测项失败，2 表示输入或读取错误。透明交付检查至少一个全透明像素和一个非全透明像素，不判边缘美感。局部对比按 EXIF 正向解码后检查同尺寸 RGBA，矩形右、下不含；`changed=0` 还需确认改动是否生效。排版只查传入的同级互斥框、声明安全区和可选等距基线，不做截图自动识别。保留手工检查：字数、焦点、色彩、人体、实际操作、用户选择。

## 私有反馈 → 通用技能

```sh
python -X utf8 art.py note demo "奖励表" "只读项像按钮" "先去行级凸框，同档对齐"
python -X utf8 art.py recall demo --state candidate
python -X utf8 art.py review demo ID approved "明确确认的范围和证据"
python -X utf8 art.py recall demo "只读项"
python -X utf8 art.py review demo ID retired "被哪条新规则替代"
```

用真实返回 ID 替换示例，未明确认可不要执行 approved。记录候选、认可、废弃相互分离，拒绝跨项目状态切换。原记录保留；状态迁移理由入 revisions。通用案例 C 和 M 分别来自历史策略项目与三消项目的经验归纳，案例是诊断建议，不是素材验收。每条含检查和例外。真实内容留本地，脱敏后走分支评审，再合入通用库。

## 部署与同步

1. 仓库只托管通用方法和代码，推前检查 `git ls-files` 和差异。绝不提交本地数据库、项目路径、对话、授权信息和原图。私有仓库也不例外。
2. 发布前重新确认实际仓库名、所有者及可见性。旧地址可能重定向；本地升级不等于授权对外发布。不强推、不自动同步或更改可见性。
3. 其他机器使用 `git clone`，后续 `git fetch --tags`，核对审核过的提交再切换。运行测试后用 `python release.py ../releases/v1.0.0` 导出独立运行目录，不覆盖不同内容。新版本用新目录，回滚只切回原目录。发行目录含运行工具和手册，不含测试和维护脚本，开发请用完整源码。
4. Hermes 在该 Agent 的 `skills.external_dirs` 列表追加发布目录下的 `skills`，保留其余条目；重开会话检查 `hermes skills list --enabled-only`。每个 Agent 单独授权配置。外部目录不天然只读，需要权限隔离时用文件系统 ACL。不要直接编辑发布目录，分发不意味着实时更新。

## 可选风格包（独立于核心版本）

工种决定做什么，风格决定如何表现，当前工程决定规格与资产。先按明确要求选择一个视觉 Skill，再叠加相应的制作模块。不要因为玩法或题材相近就擅自迁移画风。

|风格包|适合的视觉目标|最容易偏离的地方|
|---|---|---|
|`styles/style-match3-toy/SKILL.md`|明快立体玩具，圆形外轮廓与硬朗转面并存|把所有信息做成凸起的按钮，或把圆润画成软塌|
|`styles/style-chuhan-historical/SKILL.md`|国风历史战争，写实环境、二维人物、纸墨器物|把历史感替换成满屏仿旧噪点和金纹|

这两个目录可分别作为独立的纯文字 Skill 安装，或直接阅读对应文件。它们不依赖项目图片和私有索引。对照试题：同一个补给箱，固定机位、开合和大小，去色后能否仅靠轮廓、截面、材质和光带区分两套风格？如果只能靠换色区分，应回到形体。只借一种材质时，保护其他维度；明确需要两套对照才分别制作。

风格包单独分发，不改动核心 v1.0.0 的 `release.py` 清单和 `plan` 工种推荐。仅安装核心不会自动带入风格包。维护时只纳入脱敏文字方法，禁止收录项目图、图片链接、内嵌预览、索引及特征数据。

## 设计专项入口

|设计阶段|读什么|应得到什么|
|---|---|---|
|收集与约束|reference-analysis / design-languages|只借什么、保护什么、共同截面与可变项|
|发散与收敛|spatial-composition / creative-divergence / visual-hierarchy|视线路径、成对差异、焦点与约束|
|落地|art-integration / motion-design|接触、光向、叠压及反馈与中断方案|
|验收|multi-perspective-review|各视角的可验证错因和未验证项|

## 模块入口

|入口|负责|
|---|---|
|art-director / design-foundations|任务分派、SCI、631、负空间、色彩与节奏|
|game-ui / ui-frame / game-icon|交互层级、框体、切片与图标系列|
|character-art / environment-art / illustration / typography|人物、环境、活动叙事、艺术字|
|image-generation / image-editing|提示与生成约束、锁区和拆件|
|art-review / art-learning|评审证据、纠错、候选经验晋升|

每个模块可读 `skills/<名称>/SKILL.md`。项目专属协议不能被通用示例覆盖。程序不负责自动验收、自动写入长期规则或自动训练模型。
