# C13 网络音乐机音色选择

## 游戏内组件

在新装的隔离实例中运行驱动的 `C13` 用例。它需要已启用音色选择的 Yukisaki、Net Music 和配套测试助手。测试世界必须是本轮创建的单人世界。实例里已有 `config/yukisaki/disc-voice.properties` 时会停止，避免改动已有偏好。旧版 TrainResync 测试包沿用原配助手和同版脚本。

测试助手使用已安装模组的 `VoiceCatalog` 和 `VoicePicker`，载入 8 组各 3 种语言的选项和 1 组旧版单语言乌冬。共 9 行，每次显示 5 行。首尾页各留一张游戏内截图，左右分别按原比例和 1.25 倍绘制。窗口较小时会整体缩小。分别核对以下两条日志。

- `C13: nine groups` 表示首尾选择、悬停提示、滚动、单语言、换语言、偏好重读及重开回顶通过。两种绘制比例共用一个窗口，未修改游戏全局缩放。
- `C13 computer input: passed` 表示内存中单独初始化的 Net Music 电脑界面拦截了文字、Esc、落在网址框上方的点击和松键。若记录 `failed`，本次测试会报错。界面没有连接真实容器，不会打开系统文件选择器。

## 回环语音与曲库

使用 JDK 17、测试包里的 Yukisaki 发行 JAR 和对应的 Gson，在本目录运行下列命令。所有输出放进指定目录下的新子目录。使用的 HTTP 服务只监听 `127.0.0.1` 临时端口，停止时自动关闭。不会读取游戏服配置或调用真实语音服务。

```powershell
python -B test_service.py --jdk $jdk --mod $yukisakiJar --gson $gsonJar --results $results
python -B test_service.py --jdk $jdk --mod $yukisakiJar --gson $gsonJar --results $results --ffmpeg $ffmpeg
```

第一条检查选项分组、并发复用、偏好、旧版单语言和同文切换音色或语言时的请求 ID。服务按音色返回时长不同的静音 WAV。第二条需要支持 `fd:` 和 `libmp3lame` 的 FFmpeg，另测 MP3 生成、复刻去重、重开曲库命中缓存及文件上传。查看 `fixture/result.json` 中的 `mp3CacheAndUpload`，未传 FFmpeg 时这一项记为 `not run`。

另在同一个独立电脑界面切换语音、文件、唱片复制三种来源。日志里 `C13 source state: passed` 表示语音字数上限、复制信息和取消后恢复网址、标题、时长及只读开关都通过。`file drop` 表示游戏接收了模拟拖入的路径，`file selection only` 表示只测了选中路径后的状态。两者都不会弹出文件选择器。

## 重开曲库后读取原网址

用上面带 `--ffmpeg` 的命令。重开曲库后先读取 4 次语音和 1 次文件上传生成的原网址，再上传一次相同文件。先检查 HEAD 的长度、媒体类型和分段读取支持，再读取前半和从中点到末尾两段。两段都要返回 206 和正确区间，内容逐字节匹配本地 MP3。重复上传应得到相同网址和时长。Yukisaki 协议 2 要求语音请求带有目录中的完整音色 ID。分别用原来的 4 个 ID 复刻，检查网址与时长未变，且没有多发语音请求。

通过时 `fixture/result.json` 中 `tracksReadAfterReopen` 为 5，`rangeReadAndFileReuse` 为 `passed`。不带 FFmpeg 时这两项为 0 和 `not run`。保留原有 `mp3CacheAndUpload` 结果。见 [2026-12-22 离线回归](../../待自动测试.md#2026-12-22-离线回归)。

2026-12-25，用 Yukisaki 1.6.0.fe、JDK 17、Gson 2.10.1 和 FFmpeg 9.0.1 在本机回环验证。9 组 25 项音色只请求一次目录，4 次语音请求均使用明确 ID。重开后 5 条原链接分段读取、重复上传及 4 种音色复刻均通过。本机证据在独立工作目录 `tmp/fe1903/c13/final/voice-bw909z3x/fixture/result.json`。配套助手构建通过，游戏内组件待验。

回环测试使用静音素材。实际听感、系统选文件、真实电脑容器刻录和出盘仍需另外验收。
