# 新島鉃道 · 开发交接

当前主线为整合包 1.6（Minecraft 1.20.1 / Forge）。先读[项目规则](AGENTS.md)，再从[待办总表](todo-list.md)按编号找任务。进度看卡片和[验收记录](客户端自动化测试/待自动测试.md)，具体版本以目标分支的配置为准。

## 三仓分工

建议将三仓平级克隆，日志、实例和临时文件另放。下表分支也是 PR 的合入目标。

| 仓库 | 目标分支 | 改什么 |
| --- | --- | --- |
| [niijima-railways-modpack](https://github.com/ashbillzw/niijima-railways-modpack/tree/agent-dev-1.6) | `agent-dev-1.6` | 玩家包 `pack/`、两服更新器 `server/`、官网 `agent/web/niijima/` 和项目文档 |
| [Create-Train-Resync](https://github.com/ashbillzw/Create-Train-Resync/tree/main) | `main` | 自研模组与兼容修复。Gradle 工程在 `TrainResync/`，用 JDK 17，缺少的本地依赖查 `build.gradle` 和 `NIIJIMA_MODS_DIR` |
| [PrismLauncher](https://github.com/ashbillzw/PrismLauncher/tree/develop) | `develop` | 新岛启动器、安装与迁移。递归初始化子模块，读该仓的 `agent/AGENTS.md` 和 `agent/handoff.md` |

## 从接手到合入

1. **选任务**。首次接手可用[初始化提示词](协作/工作区初始化提示词.md)。参考[独立 PR 分工](协作/任务分工.md)，与维护者确认编号、改动文件和验收条件。使用自己的 Git 身份，历史授权不沿用。
2. **开分支**。先查工作区、远端和上游，`git fetch` 后确认基线。保留已有改动，从目标分支开独立分支。涉及玩家文案时先确认中文，再补英文和日文。
3. **验收与提交**。一个 PR 解决一个问题，写清已验证、未测和跨仓依赖。客户端自动测试先[排队](客户端自动化测试/待自动测试.md#下一轮)，获准再运行。提交和推送前确认范围。维护者统一协调模组 JAR、两服引用、包号和上线。

## 按需查阅

- [整合包更新与构建](整合包更新流程.md) · [模组清单](模组管理/已加入模组.md) · [自定义功能](整合包自定义功能.md) · [客户端测试](客户端自动化测试/README.md)
- [官网与游戏菜单](web/niijima/README.md) · [背景视频](视频资料/背景视频维护.md) · [教程书](玩法与配置/教程书管理/README.md) · [外卖](玩法与配置/美团接单小游戏机制.md)
- [服务端更新器](服务端/服务端更新器.md) · [包服差异](服务端/YSM模型与包服差异.md) · [共享终端](共享终端/README.md)

任务结果写回对应专题和待办。本页只维护接手流程与入口。历史交接见 [2026 年 12 月](交接归档/交接记录-202612.md)、[11 月](交接归档/交接记录-202611.md)、[10 月](交接归档/交接记录-202610.md)。
