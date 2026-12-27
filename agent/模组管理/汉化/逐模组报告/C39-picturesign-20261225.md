# C39 · PictureSign 2.0.0

2026-12-25，test0217。核对当前 JAR 的英文、中文与 KubeJS 覆盖。保留 VLC、WATERMeDIA、GIF、JSON 及着色器程序名。区分链接来源未受信任和实际载入失败，不将前者直接写成恶意链接。配置库 MidnightLib 的 9 条通用文本单列在其语言文件中。

本轮依据锁定版本翻译，没有合入其他版本的语言包或 PR。公开检索未定位到可直接替用的同版完整补丁，未穷举上游全部分支。运行验证范围见[整包报告](../C39整包汉化扫描-20261225.md)。

本轮涉及 39 键。

| 键 | 简体中文 |
|---|---|
| `picturesign.error` | 错误： |
| `picturesign.error.imageNotFound` | 找不到指定的图片。<br>请检查网络连接和网站状态。 |
| `picturesign.error.missingVLC` | 未安装或找不到 VLC。 |
| `picturesign.error.missingWatermedia` | 安装 WATERMeDIA 后即可播放 GIF、视频和音频。 |
| `picturesign.error.unknownFiletype` | PictureSign 不支持这种图片格式。 |
| `picturesign.error.unknownSigntype` | 当前版本的 PictureSign 不支持这种告示牌。 |
| `picturesign.error.unsafeJsonUrl` | 该 JSON 链接的来源不在信任列表中。<br>请换个网站上传，或修改 PictureSign 配置。 |
| `picturesign.error.unsafeUrl` | 该链接的来源不在信任列表中。<br>请换个网站上传，或修改 PictureSign 配置。 |
| `picturesign.helper.height` | 高度 |
| `picturesign.helper.link` | 链接 %s |
| `picturesign.helper.mode` | 模式 |
| `picturesign.helper.pos_x` | X 坐标 |
| `picturesign.helper.pos_y` | Y 坐标 |
| `picturesign.helper.pos_z` | Z 坐标 |
| `picturesign.helper.rot_x` | 绕 X 轴旋转 |
| `picturesign.helper.rot_y` | 绕 Y 轴旋转 |
| `picturesign.helper.rot_z` | 绕 Z 轴旋转 |
| `picturesign.helper.width` | 宽度 |
| `picturesign.midnightconfig.audioDistanceMultiplier` | 音频传播距离倍率 |
| `picturesign.midnightconfig.category.1general` | 常规 |
| `picturesign.midnightconfig.category.advanced` | 高级 |
| `picturesign.midnightconfig.enableMultimediaSigns` | 启用多媒体 |
| `picturesign.midnightconfig.enum.MissingImageMode.BLACK` | 黑色 |
| `picturesign.midnightconfig.enum.MissingImageMode.MISSING_TEXTURE` | 黑紫相间 |
| `picturesign.midnightconfig.enum.MissingImageMode.TRANSPARENT` | 透明 |
| `picturesign.midnightconfig.fullBrightPicture` | 图片始终全亮 |
| `picturesign.midnightconfig.fullBrightPicture.tooltip` | 让图片始终以最高亮度显示 |
| `picturesign.midnightconfig.missingImageMode` | 图片缺失时的显示方式 |
| `picturesign.midnightconfig.pictureShader` | 渲染程序 |
| `picturesign.midnightconfig.pictureShader.tooltip` | 使用光影包时，如果图片变黑或显示异常，可在此切换绘制图片的着色器程序。 |
| `picturesign.midnightconfig.safeGifProviders` | 受信任的 GIF 来源 |
| `picturesign.midnightconfig.safeJsonProviders` | 受信任的 JSON 来源 |
| `picturesign.midnightconfig.safeMultimediaProviders` | 受信任的多媒体来源 |
| `picturesign.midnightconfig.safeProviders` | 受信任的图片来源 |
| `picturesign.type.audio` | 音频 |
| `picturesign.type.audio_loop` | 循环播放音频 |
| `picturesign.type.image` | 图片 |
| `picturesign.type.video` | 视频 |
| `picturesign.type.video_loop` | 循环播放视频 |
