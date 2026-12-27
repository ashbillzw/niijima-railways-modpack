# AshBill TTS

Windows 本机的共享语音合成服务。HTTP 层用 Node.js 24。游戏、导航本机试听和日语教室都可以通过同一接口调用，推理进程按需使用各自的 Python 环境。

## 本机实时试听（2026-12-22）

在已安装的 TTS 目录中运行 `node "<本仓库中 ashbill-tts 目录>/demo/server.mjs"`，保持进程运行，打开 [试听页](http://127.0.0.1:18827/)。默认中文，可追加 `?lang=en` 或 `?lang=ja`。试听页独立启动，登录时只启动托盘及 API。仅限可信本机使用，18827 上的本机进程可调用合成，无需再次输入 API 密钥。

页面从 18791 的音色目录读取可选项，每个音色首次选用目录首个语言，之后分别记住当前页选择。Node 从运行目录读取 `var/api.key`，只向固定的本机 TTS API 请求目录及 WAV。计时从提交到完整收到 WAV，含排队、换引擎及传输。实时生成、共用请求和命中缓存分开显示。试听记录在当前页面内存中，刷新后清空。API 仍沿用自己的音频缓存。

## 在这台机器上使用

2026-12-21 起，当前 Windows 用户登录时由启动项 `AshBill TTS` 打开同目录 `AshBillTTS.exe`。单击或右键托盘的波形图标选择模式。初次默认为常驻，以后读取 `var/mode`。三个运行模式切换时保留 API 和音频缓存。绿色图标表示运行策略，灰色为停用，红色请检查 var/tray.log、var/service.err 和 var/service.log。菜单默认中文，可用 ASHBILL_TTS_LANG=en 或 ja 切换。

| 托盘 | 行为 | 模式值 |
|---|---|---|
| 常驻 | 启动即预热，空闲不卸载。 | resident |
| 保温 | 冷启动时等待合成请求。模型加载后，最后一批任务结束起保留 60 分钟。命中缓存也会续时，已卸载时命中缓存无需再加载。 | hour |
| 即冷 | 合成队列清空就退出模型进程。缓存命中时无需加载。 | instant |
| 停用 | 停止 API，释放模型和内存缓存，可能中断在途任务。仅保留托盘，下次登录仍保持停用。 | off |

如需重新编译，先退出托盘进程再运行 `powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\build-tray.ps1`，需要 Windows .NET Framework 4.x。程序不需要管理员权限。自启项位于当前用户的 `Software\Microsoft\Windows\CurrentVersion\Run`，值为带双引号的托盘程序绝对路径。移动目录后需相应更新。命令行通过 service.ps1 切换模式、停止或重启后，托盘会自动跟进。

2026-12-25 · 旧托盘在外部重启后仍监视旧进程，误报「启动失败」。新托盘每 5 秒检查进程和控制脚本的 selected.pid。进程退出后再等一个检查周期，先查本机 /health，有运行中的服务就接管。意外退出最多连续尝试恢复 3 次，稳定运行 60 秒后重新计数。手动 stop 记为临时停止，登录时仍按上次模式启动。选「停用」则下次登录也不启动 API。更新时一起替换托盘和 service.ps1。

同日用隔离端口验证了外部重启接管、异常退出恢复、连续崩溃限次、手动停止、停用和再次启动。日常机只重启托盘，确认仍跟踪原 API，保温模式和 97 条缓存保留。未重启 Windows 或调用模型。检查记录在独立工作目录 `tmp/tts-tray-1225-1621/check.log`。

在本目录打开 PowerShell。本机接口监听 127.0.0.1，客户端对回环地址应绕过代理。

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\service.ps1 status
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\service.ps1 start
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\speak.ps1 -Text "まもなく、新島駅に到着します。" -OutFile station.wav
```

`stop` 临时关闭 API。配置变动用 `restart`。停止时会中断在途请求。使用托盘时建议直接从菜单切换，停用模式下 start 不会打开服务。也可以直接 `node server.mjs` 前台运行，Ctrl+C 退出。日志在 `var/service.log` 和 `var/service.err`，脚本重新启动会覆盖。不要把 var、密钥、私人模型和本机配置提交到 Git。

## 接口

- `GET /health` 可匿名查询 API 进程、所选后端、在途请求数、缓存项数和 CPU 回退状态。监听成功不代表模型加载完毕。预热完成时日志写入 warmed。空闲释放后仍接受请求。
- `GET /v1/models`、`GET /v1/voices` 和 `POST /v1/audio/speech` 使用 Bearer 凭据。首次启动生成 `var/api.key`。可另设 `var/projects.json`，以项目名为键、独立生成的随机令牌为值，每个至少 32 字符，重启生效。所有令牌均为本机合成权限。不要将密钥嵌入网页或玩家客户端。
- 使用 [OpenAI speech 接口](https://developers.openai.com/api/reference/resources/audio/subresources/speech/methods/create) 的常用参数子集。model 填 tts-1 或所选音色返回的 model。voice 必填，shizuka 按日语读，shizuka-zh 按普通话读，不做语言检测或翻译。input 默认最多 400 字符，乌冬最多 32 段。speed 为 0.25 至 4 的数值，默认 1，变速在后处理完成。response_format 默认 mp3，另有 wav、pcm、flac、opus、aac。WAV 为 32 kHz 单声道 16 位，裸 PCM 为 24 kHz 有符号 16 位小端。整段完成后返回二进制，不提供流式首包、instructions 或克隆音色接口。
- 调用示例（Node.js 24，先将本项目密钥路径赋给 ASHBILL_TTS_KEY_FILE）：

```js
import {readFileSync, writeFileSync} from 'node:fs';
const key = readFileSync(process.env.ASHBILL_TTS_KEY_FILE,'utf8').trim();
const r = await fetch('http://127.0.0.1:18791/v1/audio/speech', {
  method:'POST',
  headers:{'Authorization':'Bearer '+key,'Content-Type':'application/json'},
  body:JSON.stringify({model:'gpt-sovits-v2proplus',voice:'shizuka',
    input:'まもなく、新島駅に到着します。',response_format:'wav'})
});
if(!r.ok) throw new Error((await r.json()).error.code);
writeFileSync('station.wav',Buffer.from(await r.arrayBuffer()));
```

成功响应头 X-TTS-Engine 返回生成后端，X-TTS-Cache 区分 miss、shared、hit。失败返回 JSON 的 error.code。请求过大为 413，无法发音或过长为 422，排队已满为 429，后端不可用为 503，超时为 504。只对暂时性错误退避重试。日志不记正文、波形或密钥。缓存和在途合并按 voice 和去掉首尾空白的文本匹配，在同一服务的调用者间共享。输入敏感内容时可禁用缓存。

## 多音色（2026-12-22）

按 `GET /v1/voices` 的 voices 数组原序，以 group 分行、name 显示、language 选语言，提交对应 id。苏瑶、奶龙、乌冬、火龙、猪排、骷髅、十三、小野杏、晓东共 9 行。千问四人各有 zh/en/ja/ko/ru，Irodori 四人只有 ja，乌冬有 ja/zh。例子包括 `qwen-serena-zh`、`irodori-nailong-ja` 和旧 ID `shizuka`。调用方从列表取 ID，不根据别名反推。

桌面配置可增加下列字段，路径相对 config.local.json。未配置的引擎不列出。两个新引擎仅使用 CUDA，离线读取本机资产。每套环境的模型、依赖、参考音频、凭据和运行文件均不入仓。

```json
{
  "qwen": {"root":"../tts-assets/qwen","python":"../tts-assets/qwen/env/Scripts/python.exe","fast":true},
  "irodori": {"root":"../tts-assets/irodori","python":"../tts-assets/irodori/env/Scripts/python.exe","batchSize":2,"steps":32},
  "zhRoot":"../tts-assets/zh",
  "reorder":{"ahead":3,"skips":2,"waitMs":30000},
  "timeoutSeconds":120
}
```

以上为 2026-12-22 家中 4090 的配置。三项可选，删除后恢复原路径，修改后重启本机服务。

- `qwen.fast` 为 true 时须在千问环境安装 [faster-qwen3-tts 0.3.2](https://pypi.org/project/faster-qwen3-tts/0.3.2/)，本机将对应 wheel 解压到千问 root 下的 fastpkg/，与既有 qwen-tts 共用权重和依赖。首次合成要创建 CUDA Graph。未安装时关闭 fast。
- `irodori.batchSize` 取 1 或 2。只把同一次合成中的相邻文本段合在一起，不跨请求等待。省略时为 1。`steps` 仅针对当前 v4 Large 的 rf_velocity 采样，省略时沿用模型默认值。更换底模时先去掉该项。

- Python 3.11，两个隔离环境用 uv 的同一硬链接缓存安装 torch 和 torchaudio 2.10.0+cu128。千问用 qwen-tts 0.1.1、transformers 4.57.3、accelerate 1.12.0。model/ 存 [CustomVoice 1.7B](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice)，保留 speech_tokenizer 子目录。
- Irodori 用 [v4 代码](https://github.com/Aratako/Irodori-TTS/tree/v4) 放 Irodori-TTS-4/，transformers 5.27.1、peft 0.22.0、torchcodec 0.10.0，dacvae、silentcipher 按 v4 的 uv.lock。model/ 用 [v4 Large](https://huggingface.co/Aratako/Irodori-TTS-v4-Large/tree/2e0c55428ce97268a507f1feeb2478f8d9148e8b) 含 tokenizer，codec/weights.pth 用 Aratako/Semantic-DACVAE-Japanese-32dim。以 hub/ 为 HF_HUB_CACHE 缓存 sony/silentcipher 的 44_1_khz/73999_iteration。每个演员目录 nailong、huolong、zhupai、kulou 放对应的 adapter_config.json、adapter_model.safetensors 和 reference.wav。更换底模须重新核对四组 LoRA。
- 每次调度立即从已到达的请求中选择。默认优先当前底模，最多前移 3 位，被超过 2 次或已等 30 秒的请求禁止再被越过。任一阈值设为 0 恢复先进先出。已执行任务不会被打断。千问换音色、Irodori 换 LoRA 和乌冬切语言均复用各自进程。缓存命中不切换。常驻启动预热乌冬，之后保留最近加载的引擎。新引擎加载上限为 120 秒，计入生成超时。
- 宿主机中转更新代码后，按实际可用性在 home 下启用 qwen、irodori 和 mandarin 布尔项。仅乌冬日语可用宿主机 CPU 备用。其他音色在家中停用或离线时返回 503，不改用别人的声音。排队、满载、鉴权错误和提交后超时均不切 CPU。旧中转未更新时仍仅支持原有条目。
- `node lab/check-queue.mjs` 验证列表、重排、公平性、取消与合并。配合 check-idle.mjs、check-route.mjs、check-home.mjs 检查保温和中转策略。

## 启用普通话（C69）

1. Windows 的 `config.local.json` 保留 `"voice": "shizuka"`，引擎用 `auto` 或 `graph`。设置 `"zhRoot": "../GakuNavi/test-zh"`，按实际位置调整。相对路径从配置所在目录起算。该私有目录需有 `bert/{config.json,vocab.txt,pytorch_model.bin}` 和 `deps/`（cn2an 0.5.24、proces 0.1.7、pypinyin 0.56.0，也可安装在语音环境里）。拼音映射复用 `voiceRoot/GPT-SoVITS/GPT_SoVITS/text/opencpop-strict.txt`。服务不启动 GakuNavi，也不会在线下载权重。
2. 中日语共用现有静香声学模型和同一 HTTP 地址。中文前端沿用 GakuNavi 的 test-zh/render.py 方案，首次中文请求才加载本地 BERT。只给正文的中文音素附加 BERT 特征，日语参考音和日文请求保持原逻辑。日语 readings 词典不作用于中文。中文使用汉字、阿拉伯数字和常用标点，拉丁字母等混写会返回 422。多音字和较长句子建议试听。
3. 若经宿主机转发，两端均须更新。先确认家中直连能合成中文，再在中转配置的 `home` 对象内设 `"mandarin": true`。重启对应服务后查 `GET /v1/voices`，用 `voice: "shizuka-zh"` 合成。也可在本机服务目录执行 `./speak.ps1 -Voice shizuka-zh -Text "列车即将到达新岛站，请从左侧车门下车。" -OutFile station-zh.wav`。
4. 未配置中文时接口只列日语，中文请求返回 503。家中 GPU 不可用或正在回退 CPU 时，新中文合成也返回 503。日语导出的 ONNX 无法输入 BERT 特征，因此两端都不将中文改送日语 CPU。已缓存的中文仍可按原 voice 命中。

2026-12-21 仅在隔离回环实例验证，未改动日常服务或线上部署。RTX 4090 中文首条报站约 9.67 秒生成 3.32 秒音频。模型已加载时，20 字中文短句重复 20 次的单次请求约 3.94 秒生成 73.02 秒 WAV。单次观测不代表任意 400 字耗时。相同正文「東京。」中日分别首次生成、后续各自命中。401 字返回 413。未配置中文、缺失模型目录、CPU 模式均只列日语，中文请求返回 503。测试脚本 `node lab/check.mjs`、`node lab/check-idle.mjs`、`node lab/check-route.mjs` 和 `node lab/check-home.mjs` 通过，覆盖队列、转码、回收、日语 CPU 回退、中文拒绝回退及 TLS 回环转发。测试样本位于工作目录 `tmp/c13run/zh/`，不随源码发布。

## 后端和资源

配置在 config.local.json，参考 config.example.json。路径建议使用绝对路径。以下 engine 设置只控制乌冬。readings 可覆盖其特定日语读音，例如把专有名词映射为片假名，按较长词优先匹配。

| engine | 用途 |
|---|---|
| auto | 默认。graph 失败时改用本机 CPU，五分钟后新任务重试 GPU。整机离线时不能自动转到另一台机器。 |
| graph | RTX 4090，原生 FP16，逐步预测采用 CUDA Graph。常用、连续生成优先。 |
| native | 原生 FP16 对照，采用原语音工程的 segment。 |
| hybrid | ONNX 量化语义模型走 CPU，音频解码走 GPU。冷启动较快。 |
| cpu | ONNX 量化模型，默认 4 线程，适合偶尔合成或不想占用显卡的场景。 |

托盘选择优先于 prewarm 和 idleSeconds。仅在没有 var/mode 的独立配置下，示例配置默认启动预热，空闲 300 秒后释放模型，下次未缓存的请求重新加载。设 idleSeconds 为 0 可持续驻留。设 prewarm 为 false 可延后首次加载。单推理进程串行处理，默认同时最多 5 个不同任务（含正在处理的任务），限制 10 个在途 HTTP 请求。同音色、同语言且文本相同才共享推理。内存缓存默认 32 MiB，设 cacheMiB 为 0 可禁用。缓存保存原始 WAV，格式和语速可以不同。释放推理进程不清空缓存，重启才清空。单项推理超时按 timeoutSeconds 配置，排队时间另计。乌冬首轮加载上限约 45 秒。

## 环境及复现

复用原站静香工程，源代码目录本身不含模型。Node.js 24.18、FFmpeg 9、Python 3.11.18、PyTorch 2.8.0+cu128 和 ORT 1.22.0。voiceRoot 下要有 env/Scripts/python.exe、speak.py、GPT-SoVITS、参考音、原始权重、HuBERT 和说话人模型。日语前端使用 pyopenjtalk-plus。另一个环境可用 python 字段指定解释器。CPU 依赖 cpuDeps 中的 ORT 和 onnxPack 下的 init.onnx、next.onnx、audio.onnx、ids.json。hybrid 另需 gpuDeps 下的 ORT GPU 与 Torch 提供的 CUDA/cuDNN DLL。本机该可选路径沿用上轮测试依赖目录，删除前请先调整。auto 不依赖 gpuDeps。仅信任本机维护的配置和模型目录。

[本机测试说明及结果](BENCHMARK.md)。lab/bench.py 用语音环境解释器运行，另需 gpuDeps 内的 psutil。lab/graph_probe.py 对照逐步预测。lab/listen.py 输出对照音频。node lab/check.mjs 使用隔离端口 18793、18794 检查 HTTP、音频格式、队列及 GPU 不可用时的本机回退。测试文件及密钥位于 var，勿公开。


## Linux 备用角色（2026-12-21）

Windows 桌面默认为独立模式，保持 127.0.0.1 的原接口。Linux 使用 config.linux.json 模板。role=relay，engine=cpu，prewarm=false。模板把 home 留为 null，因此未配置上游时 API 拒绝启动，避免误用游戏宿主机。测速直接调用 worker.py，不开启 API。独立目录的相对路径从配置文件所在位置解析。

- 家中 API 的可选 lan 对象含 host（固定内网 IPv4）、peer（游戏宿主机 IPv4）、port、cert、key、keyFile（专用调用密钥）和 disabled。证书和私钥路径相对配置。只配置可信内网网卡，程序按来源地址限制连接。指定 disabled=true 时已鉴权的健康检查明确报告停用。托盘停用则关闭整个监听。配置未填写时没有网络入口。
- 宿主机 home 对象含 origin（固定 HTTPS 源，证书名称须匹配）、ca（受信 CA 文件）和 keyFile（单独的项目凭据文件）。只读私有配置，勿将凭据打包。Linux API 仍需 Node.js、FFmpeg 与单独的本地调用密钥。未设置本机托盘模式文件。部署前单独限制推理进程的 CPU 资源。下面的 taskset 仅适用于这次基准。
- 每个新合成任务先请求家中 /health。明确 disabled=true，或两次独立探测都无服务响应才跑本机。Linux 配置顶层 probeTimeoutMs 默认 500 毫秒，probeRetryMs 默认 100 毫秒。两次都等满约 1.1 秒。探测时间独立于合成超时，超时且未读到数据、连接被拒、主机或网络不可达记为无服务响应。DNS、证书、鉴权、HTTP 错误和格式错误不算静默。家中仍可响应时，在家中排队或返回失败。提交后超时或中断不补算。下一个新任务重新判断。宿主机模型在队列清空时释放。音频缓存命中无需推理。
- 家中 4090 本机的 auto 模式仍可将乌冬日语回退到家中自己的 CPU。两种 CPU 回退均只适用于乌冬日语。

构建私有离线包前，在 var/wheels 放目标 Python 版本的 Linux wheels（requirements-cpu.txt、全部依赖和 pip），运行 python lab/pack_cpu.py。输出 var/shizuka-cpu.tar 只供本人内网使用，包含静香模型和用户词典。提取到新的独立目录，创建隔离环境，使用对应的 pip wheel 离线安装。例：

~~~sh
python3 -m venv --without-pip .venv
PYTHONPATH="$PWD/wheels/pip-25.1.1-py3-none-any.whl" .venv/bin/python -m pip --isolated install --no-index --find-links ./wheels --no-cache-dir -r requirements-cpu.txt
timeout 480s nice -n 15 taskset -c 0,1 .venv/bin/python -B -u lab/linux_sample.py
~~~

静香 CPU 基准从日语原文生成完整 WAV，不测联网、转码或游戏出盘。lab/linux_sample.py 在试验前 15 秒、试验中和结束后 10 秒只读两服快照。计时见 var/bench-cpu.json，报站样本 var/cpu.wav。node lab/check-route.mjs 验证接手原则，node lab/check-home.mjs 借助 OPENSSL 环境变量指向的工具或 PATH 中的 openssl 生成临时测试证书，用合成的 WAV 测试数据在回环地址验证错误路径及静默超时。

## 实际部署（2026-12-21）

首次部署的 relay.mjs 采用 2000 / 250 / 2000 ms。后续源码改为 500 / 100 / 500 ms，独立回环实测两次静默等待约 1.13 秒。更新宿主机程序并重启服务后新值才生效。表中原有实测沿用当时的参数。

宿主机统一调用 http://127.0.0.1:18791/v1/audio/speech ，使用宿主机本地密钥。家中独立 HTTPS 端口 18792，仅接受宿主机 IPv4 和专用令牌。Windows 私有目录 var/lan 保存证书、私钥和 relay.key。证书到期时间为 2028-12-19 17:20:45 UTC，届时或地址变化时需同步更新两端。证书异常会停止本次请求，不切 CPU。

Linux 系统服务见 lab/ashbill-tts.service。/opt/ashbill-tts 放源码、bin/node、.venv、voice、models。/etc/ashbill-tts 放 relay.json、server.pem 和 relay.key。stateDir 指向 /var/lib/ashbill-tts，存放本机 api.key 等运行数据。systemd 以 root 运行，ProtectSystem=strict，StateDirectory 可写，私有临时目录。taskset 0,1，nice 15，双线程、单个推理任务，队列清空即卸载。未改系统 Python，未开用户 linger。通过共享终端检查 systemctl status ashbill-tts 和 journalctl -u ashbill-tts。跨机测速见 BENCHMARK.md。
