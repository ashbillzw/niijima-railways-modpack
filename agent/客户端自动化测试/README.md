# 本机客户端测试

## 自动化验收排队与合批

1. **先入队。** [待自动测试 · 下一轮](待自动测试.md#下一轮)是客户端自动化验收的统一执行队列。新验收和复测都按待办编号或主题查重，补充已有条目或新增一行。写清最低可用版本、前置条件、操作、通过条件和取证方式。总待办保留进度和链接。
2. **按批执行。** 默认等下一轮，避免每改一项就启动一次游戏。开测前通读队列，核对版本与最新结果，将可共用测试包、实例和环境的项目合并执行。需要独立存档、冷启动或隔离专服的用例保留各自条件。用户要求立即验收时也先登记。按项目约定确认本批范围和资源，入队不代替授权。
3. **测后回填。** 记录日期、实际版本、结果和证据路径，更新总待办。通过的范围移出「下一轮」，保留验收记录。失败、受阻、未测和待人工判断的部分写明原因与下次步骤，留在队列。过往结果见[家中主机验收记录](家中主机游戏验收交接-20261212.md)。

完整验收在回填和清理前执行[验收日志复核](验收日志复核.md)。测试脚本返回 0 只说明该用例通过。保留每端每次运行的日志，尤其是首次读旧档和存盘后重启两次，避免后一次覆盖前一次的报错。

## 自动测试静音

2026-12-18 起，run.py 给紫色测试实例设置 Minecraft 主音量 0，退出后再次归零。开屏由 Chromium 播放，测试模组在有自动测试请求时另加 `--mute-audio`，包括前台运行。仅明确验收网页音频才传 `--web-audio`，该参数只对一次启动生效。仅测游戏音频时在具体步骤临时开启游戏声音，结束立即归零。test0178（master/175）起随测试包提供新版助手。旧包若带旧测试助手，先在紫色副本临时换入本仓库 dist 的新助手。不要改系统音量。

## 运行测试

先按《整合包更新流程》构建测试包，在本地发行目录登记，再传入索引里的 **pack-id**。例如 `1.6.test0091` 的 pack-id 是 `88`。

### 免登录跑固定测试单（Windows）

用配套的启动器、`NewLaunch.jar` 和测试助手。给 `--data-dir` 指定独立的启动器目录，里面不能有 `accounts.json`。先按主机要求检查使用情况、后台运行和应用静音。

```powershell
# 这里的 $packId、$exe、$dataDir 和 $results 分别是本地测试包编号、启动器、隔离数据目录和结果目录。
python ./run.py $packId --launcher $exe --data-dir $dataDir --results $results --automation-demo --case C13 --case C06
```

不传 `--case` 时执行 [smoke.json](smoke.json)，检查开屏、建世界、放置金块和退出。可选的固定单有 [C19 开屏](queue/C19/README.md)、[C13 音色选择](queue/C13/README.md)、[C06 复用键](queue/C06/README.md) 和 [C24 跨维度车门](queue/C24/README.md)。每次新装都会记录开屏。只跑 C19 时无需建世界。其他测试共用一个临时单人世界，按参数顺序执行。每张单每次最多用一次。C23 用启动器的 Qt 测试单独验收。

每张单在 `plan.json` 顶层用 `"timeoutSec": 300` 指定秒数。只接受 60 到 1800 之间的整数，含两端，省略时为 600。单张可用 `--timeout` 临时覆盖。连续执行时把各单的时间相加，上例 300 + 300 共 600 秒，从游戏 JVM 启动时开始计时。前一张提前完成，省下的时间可留给下一张。每一步的 `timeout` 仍单独生效。试玩单次合计最多 5400 秒，超过时驱动拒绝启动，需拆批。驱动另留 60 秒等启动和退出，这段时间不计入游戏可运行时长。

启动器会对照固定步骤和时间配置，核对本地测试版本、新装紫色 N 实例和本轮锁。游戏保留原版试玩限制，窗口隐藏，禁用多人连接、局域网开放和单人语音，游戏和内置浏览器静音。运行锁失效、计划变更或时间用完时，Java 守护线程终止进程。不要把受限试玩和 `--offline-name`、`--resident`、`--reuse`、`--foreground`、`--web-audio` 或自定义脚本合用。旧版启动器和旧版 `NewLaunch.jar` 无法执行这组新测试单。

### 使用已有账号

电脑上已有可用 Minecraft 账户时，按原流程运行。

```powershell
$exe = 'D:/mydata/Repositories/PrismLauncher/install-niijima/niijima-launcher.exe'
python ./run.py 88 --launcher $exe --offline-name NiijimaTest --heap-mib 6144 --results D:/temp/niijima-tests
```

首次运行会用启动器的发行包导入任务创建新实例。结果写入每轮独立目录。复用实例时传入 `--reuse 上次的结果目录/installed.json`，仍会新建世界。启动器使用已有账户；可用 `--offline-name NiijimaTest` 请求其离线启动模式。账户需要重新登录时按启动器提示操作。

2026-12-09 起，启动器读取本轮 `.niijima-test/request.json`，校验 `run` 为有效的非空 UUID 后默认后台启动。它仅为本次游戏传入 1600×900 窗口尺寸和 `-Dniijima.background=true`，并跳过首页的游戏窗口置前。TrainResync 1.6.0.ct 据此跳过启动时的全屏切换和加载页、开屏视频、标题页的主动置前。游戏内测试模组仍按请求执行步骤。窗口设置无需临时改写或恢复，主音量按上方规则处理。

**2026-12-31 后台运行更新。** 本机开发版 `install-niijima/jars/NewLaunch.jar` 已从首次显示时置底改为在建窗前隐藏窗口，并拦截 GLFW 的聚焦、光标定位及捕获请求。由启动器执行 `run.py` 时沿用原命令。临时脚本直接启动 Java 客户端时，从本目录的 [background.py](background.py) 导入 `background_jvm_args`，使用 `[javaw, *background_jvm_args(), "@run.args"]`。独立部署可传入新版 JAR 路径。多次启动共用一份保护代码，每个进程加载一次。已有脚本直接传了旧临时代理时，应换掉原参数。详见[鼠标调查与验收](后台测试鼠标捕获-20261231.md)。

需要观察普通启动行为时给 `run.py` 加 `--foreground`，它会在请求顶层写入 `"background": false`。任务、内存限制和结果收集仍生效。手动启动没有请求的紫色实例也沿用普通窗口设置。新版脚本要配套新版启动器及 TrainResync 使用，旧版本搭配不能保证后台行为。

此前 test0143 的验证使用环境变量和配置文件临时覆盖，现已由上述流程取代。2026-12-09 用本地新版启动器安装并运行 test0144（pack-id 141），日志确认启动时跳过了保存为 true 的全屏选项。实机结果 1600×900，100 步通过，退出后仍为 `fullscreen:true`、`OverrideWindow=false`、854×480。游戏及启动器均退出。工作目录证据在 `tmp/background-verified/1e168f87-0469-4c63-bb58-e66b3657c83d/`。默认和前台两种请求都通过脚本模拟检查。未实测前台分支。事后核对同目录 `launcher-focus.txt` 与 `pid`，启动器在 +5.976 秒观察到 PID 10384 的 GLFW 窗口进入前台。时间与 Forge 早期窗口显示吻合，早于 TrainResync 跳过启动全屏。该观察器不区分自动激活和手动点击，首次成功记录后即停止。100 步断言未覆盖桌面焦点，不能视作全程后台验证通过。

2026-12-09 静态调查（未实施）。test0144 使用 Forge 47.4.6 的 `fmlearlywindow`。本机 `fmlearlydisplay-1.20.1-47.4.6.jar` 中 `DisplayWindow.initWindow` 先重置 GLFW 提示（字节码偏移 77），隐藏创建窗口（443），再显示（921）。未设置 `GLFW_FOCUS_ON_SHOW`，其[默认值为真](https://www.glfw.org/docs/3.3/window_guide.html#GLFW_FOCUS_ON_SHOW_hint)。仅在后台运行时，可考虑在这次显示前临时关闭该窗口的此属性，随后恢复。现有 TrainResync 加载太晚，启动器在 Forge 之前预设提示也会被重置。若采用启动器随附的 Java agent，应只针对匹配的类、方法与调用点，版本不匹配时跳过并记录。不改 fml.toml、不关闭 Forge 的早期窗口。此处只是候选方案，未开游戏验证。

2026-12-09 01:10（UTC+08:00）用原版方案 C 复用 test0144，未加 Java Agent。用户在约定不操作期间看到游戏弹出。启动器 +6.102 秒记录 PID 19924 的 GLFW 窗口进入前台，未记录启动器主动置前。01:10:15.699 Forge 取得 GL 上下文，01:10:39.166 TrainResync 跳过启动全屏，后者晚约 24 秒。早期前台问题已复现。游戏内 100 步通过，1600×900，退出后原窗口设置保留，游戏与启动器均已退出。工作目录证据在 `tmp/background-idle-20261209-0110/c76c359d-2494-44a3-a68b-715bd81ed0d1/`。

2026-12-09 后续实现取代上文候选状态。Windows 新岛启动器已将 Java Agent 集成到现有 `NewLaunch.jar`，仅后台启动时启用，临时关闭 Forge 初次显示窗口的自动聚焦并恢复原值。需成对更新 EXE 和 `jars/NewLaunch.jar`。本机 Release 已构建，真实 Forge 类字节码与模拟窗口离线测试通过。用户要求暂不开游戏，修复后尚无实际桌面焦点验证。启动器仓库 `agent/handoff.md` 有构建与兼容说明。

2026-12-09 01:39（UTC+08:00）使用新版 EXE 和 NewLaunch.jar 复测 test0144。游戏 PID 9436 带后台参数及 Java Agent。首 65 秒与退出后检查均未发现该游戏的前台事件、主动交接或观察器安装失败。用户仍看到红色窗口盖到前面，桌面不受遮挡的目标未通过。观察器没有测量窗口层级，不能用事件数为零推断窗口不可见。100 步通过，1600×900，游戏及启动器均退出。独立工作目录 tmp/background-fixed-idle-0127/1e32c06e-73a6-4f00-a4ad-56ce4f2ca3d8/ 中保存了 launcher-focus.txt、pid、result.json 和 latest.log。

2026-12-09 01:46（UTC+08:00）后台首次显示置底实测通过，取代 01:39 只关闭自动聚焦的实现。Windows 新岛启动器沿用 NewLaunch.jar 中的 Agent，只在后台模式替换 Forge 47.4.6 的首次显示调用。使用 LWJGL 的 SetWindowPos 一次完成 HWND_BOTTOM 和 SWP_SHOWWINDOW、SWP_NOACTIVATE、SWP_NOMOVE、SWP_NOSIZE，后续不持续置底。若 Windows 返回失败，退回先前的无聚焦显示，此时不保证没有遮挡。普通启动和 --foreground 不启用此逻辑。

本机 test0144（pack-id 141，PID 14288）01:46:56.657 记录首次置底成功，01:47:20.912 跳过全屏。用户确认首分钟全程没挡住，启动器在整轮未记录游戏进入前台。100 步通过，1600×900，退出后保留 fullscreen:true、OverrideWindow=false、854×480。游戏和启动器均退出。独立工作目录 tmp/window-bottom-idle-0146/cdb3c03b-be71-4f02-bda4-4abd9cb58ef2/ 保存 latest.log、launcher-focus.txt、pid 和 result.json。

| 文件 | 用途 |
|---|---|
| `installed.json` | 实际实例 ID、游戏目录、发行版本和已验证的 pack-id |
| `plan.json`、`result.json` | 本轮步骤、已完成数、失败原因、当前界面、实际渲染尺寸和 GUI 缩放 |
| `screenshots/step-N.png` | 第 N 步的游戏帧缓冲截图，步骤从 0 起；失败时另存 `failure.png` |
| `latest.log`、`runner-error.txt` | 游戏日志及启动器或等待过程的错误 |

脚本退出码为 0（通过）、1（游戏内断言失败）或 2（运行环境或超时）。默认整轮游戏超时 600 秒，可用 `--timeout` 调整。实例已有测试时会拒绝第二次运行。如果异常退出后留下 `.niijima-test/runner.lock`，先确认该实例的客户端和脚本均已退出，再移除锁。测试世界和截图留在本机，便于复查。

## 写一个用例

### 在同一客户端逐题测试

复用已安装的专用实例时，运行 `run.py 88 --resident --reuse 上次的结果目录/installed.json`，启动器和内存参数同上。驱动会打印本轮结果目录，创建一个新世界并保持游戏运行。在另一终端用该目录发题：

```powershell
python session.py $session --plan cauldron/F23.json
# 审核本题 result.json、latest.log 及 screenshots 后，再发下一题
python session.py $session --plan cauldron/E32.json
python session.py $session --close
```

每条提交只执行一题，成功及失败都保留当前画面。每题的展开计划、断言结果、当题日志和截图在 `case-N/`。等待命令超时时先看现场和实例中的 `.niijima-test/<会话 ID>/case-N/`；仍在执行的题会挡住新提交。正常关闭会保存世界并释放实例。每次重新启动客户端会重新载入模组，适合修改测试工具后重试。

炼药锅题用 `{"gamemode":"survival","steps":[...]}`（也支持 `creative`）。开始下一题时关闭前一题打开的容器，选中第一个快捷栏、设定模式、清空玩家背包。场地沿 X 轴每题东移 32 格，首题基准 X 为 −32。指令中 `$x`、`$x+3`、`$x-0.5` 在下发前展开，命令方块内的指令也可使用。已有工位保留在原处。普通 JSON 步骤数组按原样执行，可用于就地检查现场。一次性 `run.py --plan` 同样支持这两种格式。

### 测试实例清理

测试完成后，用选项框询问用户是否自动删除所有旧测试实例。按本机实际实例列出拟删除的版本范围（例如 test0091–test0099，有缺号时分段列出），说明哪些实例会保留。取得当次确认后再删除；实例内的测试世界也在删除范围内。

### 单步操作

复制 [smoke.json](smoke.json)，用 `--plan 路径` 指定。每步可传 `timeout`（秒）。客户端一次只执行一步。

| 操作 | 参数与完成条件 |
|---|---|
| `waitScreen` | `screen` 为 FancyMenu 标识、原版 `title` 或游戏 HUD 的 `hud`。可传 `stableMs` 等待界面持续可见。 |
| `clickScreen` | 调用当前游戏界面的鼠标移动、左键按下及松开。`x`、`y` 为相对界面宽高的位置，中心均为 0.5。 |
| `screenshot` | 调用 Minecraft 原生截图；写好 PNG 后继续。 |
| `createWorld` | 用 `seed`（默认 1）创建独立的创造模式、和平难度、允许指令的单人世界。 |
| `waitWorld` | 等本次世界、玩家、所在区块和 HUD 就绪，且玩家已落地。 |
| `command` | 将不带前导斜杠的 `command` 作为玩家指令发送。 |
| `key` | 在本轮私有单人世界按下再松开单键或组合键，例如 `{"op":"key","key":"CTRL+M","holdMs":160}`。默认按住 100 毫秒，按渲染帧检查，至少跨一帧。超时或出错也会释放。 |
| `rightClick` | 在本轮世界的 HUD 中按一次「使用」键，由游戏处理当前准星目标。用 `/tp` 指定站位和朝向，用 `expectBlock` 或 `waitScreen` 等待交互结果。 |
| `expectBlock` | 等玩家脚下加 `dx/dy/dz` 偏移处的方块变为指定的 `block`。 |

[双地图示例](key-maps.json) 可用于 `run.py --plan` 或常驻会话的 `session.py --plan`。使用默认键位，Ctrl+M 打开 Xaero，按 Escape 后单按 M 打开 FTB，再关闭。两次分别等待对应界面并截图，可检查修饰键是否残留。

键名不区分大小写，使用 Minecraft 的 `key.keyboard.` 后缀，如 `G`、`ESCAPE`、`RIGHT.SHIFT`。组合键用加号连接，修饰键在前，`CTRL`、`ALT`、`SHIFT`、`SUPER` 默认取左侧。测试模组调用游戏键盘处理器，并在按住期间补充当前窗口的 `InputConstants.isKeyDown` 状态。不会向桌面发送按键，不模拟系统自动连发。绕开游戏直接轮询 GLFW 的模组需要另验。

本机接口使用实例目录中的一次性请求文件。客户端启动时认领该请求，正常手动启动时不注册执行步骤的渲染监听。用例只能在其新建的私有单人世界中执行指令。截图及建图由测试 JAR 处理，炼药锅旧工位仍可沿用 Minescript。

启动器入口是 `--install-test <pack-id> --test-result-dir <已存在的新结果目录>`。[新岛测试](../../helper-mods/niijima-test/) 是本仓库的独立 Forge 工程。修改测试模组后，在该目录执行以下命令。将第一行改为本机装有本包 FancyMenu 的实例目录。

```powershell
$env:NIIJIMA_MODS_DIR = 'D:/实例/minecraft/mods'
.\gradlew.bat build
```

构建需要 Java 17 和 `fancymenu_forge_3.7.0_MC_1.20.1.jar`。Gradle 将重映射后的模组写入工程内的 `dist/niijima-client-test.jar`，与源码一起入仓。日常运行整合包的 `build-test.bat` 直接使用该成品，普通包跳过它。

可选的 `--heap-mib` 限制本次测试的最大堆，省略时沿用启动器设置。遇到启动器的可用内存门槛，测试直接报告原因。驱动在游戏保存并退出、启动器确认同一轮结束后，才释放实例供下一轮复用。

2026-11-24 实测 test0089。新实例以 6144 MiB 堆上限自动启动，9 个步骤通过，包含点击开场、拍摄进服菜单、新建世界及读回金块。菜单与 HUD 原图均为 2560 × 1440。接着复用该实例，在另一新世界把预期改为钻石块，驱动返回 1，结果记录实际的金块并保存失败截图。两轮均未操作桌面。开场点击前后等待的是 FancyMenu 界面，网页内容仍需查看截图判断。

2026-11-25 将执行器迁入 `helper-mods/niijima-test/`，从独立工程构建并登记 test0091。逐类对照迁移前后的 JVM 指令与方法签名，除自身包名外一致。测试包内的 JAR 与工程成品逐字节相同。本次验证覆盖构建与打包，游戏实测见上一次记录。

同日更新专用 test0091 实例的测试 JAR 后，常驻模式在一个客户端、一个世界中依次通过 F23 和 E32，场地的基准 X 分别为 −32、0。审完 F23 开盒截图后才发 E32。随后从第二块场地读回第一块场地的潜影盒，名称和 3 颗钻石均保留。E34 超长指令在下发前被拒绝，拆开后在同一会话重试通过。
