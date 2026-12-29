# 从页面到程序交接 · v0.9.8

适合已经有明确需求和透明组件合图的游戏 UI 批次，不处理任意截图语义分割、OCR 去字或原生工程导入。只用 Python 和 Pillow，本地、串行执行。仓库仅存方法和测试；一项目一私有目录，一批一版，图片、确认依据、文件摘要与 delivery 都留在私有目录。不要用 Git 仓库、Skill 或发布目录做产出目录。

## 两分钟自测

在核心目录安装 requirements.txt 后执行 `python -X utf8 demo.py ../synthetic-batch-01`，选择尚不存在的私有目录。脚本只生成合成测试素材和测试标记，不读项目文件。观察 delivery/sprite-preview/proof.png 中各状态和深浅底，打开 nine-slice 的 -1 到 -6，检查 atlas-pack/atlas.png 及 engine-export 的不对称边距。它自动走完十项命令，不是用户批准。不要将演练中的 approved 和 review 沿用到实际制作。

## 单一批次合同

复制 templates/contract.json 到新的私有目录。严格 JSON，禁止重复键和额外字段。名称用小写英文开头的短横分词标识符，允许数字，最长 48 字符。每个组件只登记一次；同批同状态画布锁定。独立图集分目录。真实源图名固定为 sheet.png，单帧 PNG、至多 16777216 像素。请预先将合图转为 sRGB 并摆正，不依赖 EXIF 旋转。工具不做色彩空间转换，输出 PNG 不带色彩标签，也不保留源图的 EXIF、ICC 等元数据。单状态边长不超过 4092 像素，每批至多 256 个槽。先整理源件，选择保证图集不溢出的批量。

|字段|怎么填写|
|---|---|
|schema / project / revision|格式为整数 1；项目和版本如 sample、r1；改图、改槽、换批准版本都新建目录回审|
|canvas / safe|设计稿像素宽高、安全矩形；与合图尺寸分开。矩形均用左上原点 [左,上,右,下)，右下不含|
|entry / screens|入口、每屏用途、状态、可达 links、组件 id。approved 布尔，evidence 必须是字符串，待批时可为空，批准时提供私有记录代号。不把本工具用作审批系统|
|tokens|color 为 #RRGGBB，px 为 0 到 65535 的整数，note 为非空描述。uses 只能指向已有参数|
|components|size 固定宽高。states 与 slots 一一对应，槽位不重叠，非空图。transparent=true 要存在全透明像素；false 允许不透明。text=dynamic 应交无字底板，fixed 固定字，none 无字；人工核字|
|margins|不拉伸用 null；切片用 [左,上,右,下]，非负整数，中心宽高至少一个像素。四个 0 表示整图拉伸|
|engines|非空去重子集：cocos、godot、unity。与项目实际使用版本另做联调|
|review|digest 和 evidence 必须是字符串，初始均为 `""`。先看预览，实际确认后填入；不能自动代签|

## 实际运行

下例以相对路径 ../batch/contract.json 表示你的私有批次，所有命令在工具根目录执行。前三级检查逐级包含前一项；pending 不阻断设计讨论，阻断产物生成。错误退出 2；成功退出 0。旧版 qa/layout/compare 的退出码约定不变。

```bash
python -X utf8 art.py contract-check ../batch/contract.json
python -X utf8 art.py token-check ../batch/contract.json
python -X utf8 art.py component-check ../batch/contract.json
# 审批证据齐全，才制作透明合图并生成编号深浅底预览
python -X utf8 art.py sprite-preview ../batch/contract.json
```

停止。逐件看实际 sheet.png、proof.png 与 review.json，核顺序、交互态、文字策略、透明边缘、投影、基准点和未登记散件。确认后，把输出的 digest 填入合同 review.digest，review.evidence 记录确认依据。摘要绑定除 review 外的合同和解码后整张合图，防止对调状态或错用旧批；不证明审批人身份。退回修改时保留旧版，重开批次。更改页面要重新取得该页证据。

```bash
python -X utf8 art.py sprite-split ../batch/contract.json
python -X utf8 art.py asset-manifest ../batch/contract.json
python -X utf8 art.py nine-slice ../batch/contract.json
python -X utf8 art.py atlas-pack ../batch/contract.json
python -X utf8 art.py engine-export ../batch/contract.json
python -X utf8 art.py delivery-check ../batch/contract.json
```

每个阶段从已审源计算，不依赖之前导出的 PNG。相同内容允许复跑，已有目录不一致时停止，禁止强制覆盖。delivery-check 在临时目录逐阶段复建，逐文件检查内容和清单，缺件、多件、替换状态、跨版本混用都不通过。不同 Pillow、字体或压缩库可能导致逐字节不一致，请固定同一环境。不要在 delivery 内放说明、缓存、隐藏文件或链接，不并发写同一目录，不随母图打包私人记录。

- `sprite-split/` 按名切原尺寸 RGBA；`asset-manifest/assets.json` 登记状态、页面、框、边距、摘要和以 delivery 为根的相对路径。不能推断未声明需求。
- `nine-slice/` 每件六种实际 PNG 压力预览，顺序为极窄、原宽、加宽、极宽、加高、双向；退化尺寸可能相同。sizes.json 核四角，净边、文字可用宽与纹理衔接仍需人工判断。
- `atlas-pack/` 单页上限 4096×4096，每件四周各 2 px 透明留缝，不旋转。`engine-export/` 中 rect 或 region 为 x,y,w,h。Unity 使用左下坐标、border 左下右上，其他两种使用左上坐标和具名边距。文件路径以 delivery 为根。JSON 只是交接协议，非引擎原生文件、导入器或实机验收。

流程研究参考：[Game UI Design Workflow](https://github.com/guiguiyan930-source/game-ui-design-workflow/tree/1ec604638dd1a27198576206eb3e47632725a078)。本库独立实现，采用显式坐标绑定状态，未引入外部脚本与案例资产。
