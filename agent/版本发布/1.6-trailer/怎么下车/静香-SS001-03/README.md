# 最上静香 SS001 · ③ 偏建模

2026-12-23　《怎么下车》拍摄候选的静态同人试稿。角色出自《偶像大师 百万现场！》。本目录独立保存造型和源件，未更改宣传片选角或整合包的模型配置。

![同机位的试稿、调整前与第三轮面部特写](preview/evolution.png)

[全身对照](preview/whole.png) · [单人立绘](preview/portrait.png) · [四面视图](preview/fullTurn.png) · [正面与左右转头](preview/faceTurn.png) · [眼神近看](preview/close.png)

## 三轮调整

[试稿和三轮结果并排查看](preview/rounds.png)

第一轮给虹膜和内眼角之间留出眼白，收尖上眼线。第二轮拉开刘海发束间的空隙，顺着眉线调整鬓角，收回正面露在发束外的耳垂。第三轮缩小远眼内侧的留白，调亮虹膜下缘的蓝色，放轻嘴角的弧线。

鼻尖保留在脸部正中。`Expression` 下的 `Nose` 使用一片两侧贴图互为镜像的薄方块。正面透明，转头后露出朝向镜头的色点。斜看时比试稿更靠中，拉远后可能看不清。无需专用着色器。

![从左转 44 度到右转 44 度的五个鼻尖视角](preview/nose.png)

[发蝶](preview/pin.png) · [领口](preview/collar.png) · [手链和手套](preview/cuff.png) · [腰饰](preview/bow.png) · [裙摆](preview/hem.png) · [踝蝶和鞋](preview/shoe.png)

## 工程文件

| 用途 | 文件 |
| --- | --- |
| 在 Blockbench 编辑，贴图内嵌 | [主体](models/shizuka_ss001_03/shizuka_ss001_03.bbmodel) · [第一人称手臂](models/shizuka_ss001_03/shizuka_ss001_03_arm.bbmodel) |
| 查看静态三维模型 | [GLB](models/shizuka_ss001_03/shizuka_ss001_03.glb) |
| 检查 YSM 规格 2 资源 | [未加密 ZIP](models/shizuka_ss001_03/shizuka_ss001_03.zip) · [展开目录](models/shizuka_ss001_03/ysm/shizuka_ss001_03/) |
| 调整生成参数 | [脸和头发](src/head03.py) · [身体、手臂与鞋袜](src/body.py) · [裙子与腰饰](src/costume.py) |

直接编辑 BBModel 的改动不会写回生成脚本。需要反复生成时，请修改对应的源件。请另存手工编辑的版本。

## 离线重建

进入本目录，用 Python 3.10 或以上版本运行 [rebuild.py](rebuild.py)。生成和格式检查只依赖标准库。以下 PowerShell 命令把结果写到新的临时目录。

```powershell
$out = Join-Path ([IO.Path]::GetTempPath()) ('SS001-03-' + [guid]::NewGuid().ToString('N'))
python -B .\rebuild.py --into $out
```

[检查摘要](validation.json)记录主体的 898 个方块、70 个骨组和 1024 × 1024 贴图。重建会逐面核对 BBModel、YSM 和 GLB，并检查接触关系、重复方块和共面。重建目录中的 `check/same-bytes.json` 列出 8 个文件与归档件的逐字节比对结果。交付时使用 Python 3.12.8。其他版本的压缩库可能产生不同的文件字节。

在 Windows PowerShell 5.1 下可继续执行以下命令，从 GLB 回读结果渲染单人图。其余机位见 [design.json](design.json)。对照图中的试稿只用于比较，未贴到模型表面。

```powershell
& "$out\src\render.ps1" -Model "$out\check\glbproof\03\scene.json" -Out "$out\portrait.png" -Yaw 23 -Pitch 4.5 -W 1024 -H 1536 -CY 20.20 -CX 0.05 -Span 42.96 -SS 4 -Samples 208 -Focal 295
```

## 验证范围

已做离线几何、贴图和归档检查。未启动 Blockbench 或 Minecraft，未验证实际 YSM 导入、游戏光照或动作穿插。工程不含动画、表情驱动、参考原模或游戏文件。发束厚度和裙褶仍与试稿有差别。
