# C13 两服刻录接入

2026-12-23。这里放的是部署模板，更新器不分发。两服上传、去重、票据和回退的本地结果见[接口记录](../../玩法与配置/网络音乐机刻录接口-20261219.md)。2026-12-29 两服均已启用。

| 实例 | 配置模板 | 本机上传端口 |
| --- | --- | --- |
| 创造测试服 | [train-cn.json](train-cn.json) | 18798 |
| 主服 | [create-cn.json](create-cn.json) | 18797 |

## 2026-12-29 · beta12 之后的服务端更新

行先 1.6.0.fs 将刻盘发往 /v1/audio/speech 的请求超时由 100 秒调到 180 秒，制盘任务总限时仍为 240 秒。与 fr 比较，仅 DiscMedia.class 改变，刻盘协议仍为 2。两服使用 fs，公网仍为 beta12（主表 231），无需更新客户端。本机 test0224 登记为 232，已核对 options.txt 对应 .159。

家中及专服备用的乌冬加载上限与另外两个模型统一，worker 最长 119 秒，外层最多等 120 秒，均受请求剩余时间限制。家中冷启加载 40.57 秒，中文合成共 43.09 秒。专服目录与家中一致，隔离断开上游测试时日语可用、中文返回 503。

先创造服后主服，停前均为 0 人，已核对存盘、启动、铁路保护、接口无票据 PUT 返回 403、原配置及看门狗恢复。未在游戏内实刻。两服 fs 的 SHA-256 为 a5dac6df87d03aca7ff40b0b9cd724995660e7a495fc7d37f3d1660be61990b3。回退模组可从整合包 57af4e3 取 fr，按停服流程逐服替换。

## 2026-12-29 · beta12 现场

两服各用独立的 TTS 项目凭据，保留 /etc/niijima 和 /var/lib/ashbill-tts/projects.json 的访问限制。模板中 ffmpeg 在现场改指 /opt/niijima-disc/ffmpeg，使用 BtbN FFmpeg n8.1 Linux x64 LGPL 构建，归档 SHA-256 为 fd009d20837ae713255206de2a9401e288e5e736cc04a91657f519bd5ab4e41c。系统的 FFmpeg 缺少 fd 输入，未替换。Nginx 在原 25572 HTTPS 站点加载 /etc/nginx/snippets/niijima-discs.conf。更新前的站点配置与非仓库版 relay.mjs 留在专服 /var/backups/niijima-disc-abcff39，旧 server.mjs、runtime.mjs 可按 d83635f 恢复。

专服更新 server.mjs、relay.mjs、runtime.mjs 和 voices.mjs。中转的音色和模型目录分别与家中 26 项和 3 项逐字节一致。家中首轮模型加载触及约 44 秒上限，日语由家中 CPU 合成，中文返回 503。自动重试窗口结束后，两个新请求均由家中 graph 引擎完成，中文 WAV 经专用 ffmpeg 转为 MP3。专服的隔离离线测试仅列乌冬日语，日语可用，中文返回 503。家中设置未改动。

两服均以有效的游戏进程和回环端口验收。源站上无票据 PUT 返回 403，无效目标和目录无法读取。短语音样本 HEAD 返回 200、Range 返回 206 且字节匹配，另一服同名请求返回 404。样本已清理。未在正式游戏内签发上传票据或验证完整刻盘、跨机播放。

## 部署前

1. 先按共享终端规则确认目标主机和变更范围。核实包内 endpoints.json 与线上 HTTPS 站点一致，检查两端口未占用、回环 18791 的音色目录可用。为每服提供仅本服可读的 TTS 项目密钥，模板只引用文件路径。不得把密钥放进客户端或 Git。
2. 核对 /synology/MCShare 确实挂载到了预期的 NAS，确认父目录没有通过网盘或其他网站公开。未挂载时不要创建本地同名目录或启用刻录。目录缺失时 DiscLibrary 会尝试创建，当前没有运行时 NAS 断线保护。
3. 服务账号需能写入各自的 tracks、staging 和本地索引。staging 和 tracks 要在同一文件系统上，支持原子改名。验证 FFmpeg 支持 fd: 输入和 libmp3lame。用实际新刻的 MP3 验证 Nginx 账号可读，Java 临时文件移入 tracks 后可能保留仅所有者可读的权限。不要为此开放整个曲库或 staging。
4. 备份原站点和实例配置。仅在对应 HTTPS server 内包含 [discs.nginx.conf](discs.nginx.conf)，核对既有 location 规则，检查 nginx -t 后再按审批重载。只代理 PUT，单文件 32 MiB，关闭请求缓冲和重试。只给播放端提供按服名和 64 位小写十六进制文件名定位的 MP3，禁止记录 Authorization。

## 验收和回退

先在测试服使用对应模板作为实例 config/yukisaki/disc-burner.json，旧目录 config/trainresync/ 仅作兼容。服务在游戏服启动时读取配置，需要按停服规则单独确认维护和在线人数。先验证未带票据的请求被拒绝，再用真实电脑选择文件、刻盘并从另一台机器播放。检查 HEAD、Range 206、同服复刻去重、跨服隔离以及 staging 和索引无法对外读取。通过后再安排主服。

出现异常时先关闭上传入口，恢复原实例配置并在维护窗口重启该实例。已有唱片依赖原播放 URL，保留成品、索引、备份和只读播放入口。
