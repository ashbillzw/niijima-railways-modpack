# 参与新島鉃道开发

[整合包](https://github.com/ashbillzw/niijima-railways-modpack)是主仓。反馈整合包的问题、提玩法建议，或暂时分不清问题出在哪，都可以先到[主仓 Issues](https://github.com/ashbillzw/niijima-railways-modpack/issues) 搜索已有讨论。能确定是模组或启动器自身的问题时，直接去对应仓库。

## 改动交到哪里

| 仓库 | PR 目标分支 | 适合提交的改动 |
| --- | --- | --- |
| [整合包](https://github.com/ashbillzw/niijima-railways-modpack/tree/agent-dev-1.6) | `agent-dev-1.6` | [模组清单](pack/modrinth.index.json)、[配置和资源](pack/overrides/)、[KubeJS 脚本](pack/overrides/kubejs/)、[服务端配置](server/)、[更新器](updater/)和[官网](agent/web/niijima/dist/) |
| [Yukisaki（行先）](https://github.com/ashbillzw/Yukisaki/tree/master) | `master` | 自研 Forge 模组，含列车时刻表、车门、邮件、支付及模组兼容补丁。原 Create-Train-Resync 仓库仅供查阅 |
| [新島鉃道启动器](https://github.com/ashbillzw/PrismLauncher/tree/develop) | `develop` | 启动器界面、登录、实例安装和数据迁移。请确认目标是 `ashbillzw/PrismLauncher` |

例如，新增时刻表动作的 Java 代码交给 Yukisaki，配套教程和整合包配置交给主仓。两个 PR 互相链接，说明先合入哪一个、需要哪个版本。只改教程时，一个主仓 PR 就够了。

## 报告问题

写明整合包版本、单人或多人环境、复现步骤、预期和实际结果。安装问题请附上操作系统与启动器版本。画面异常可以附截图或短视频，崩溃请附相关日志片段。公开前删去令牌、账号信息、私人地址等敏感内容。

## 提交改动

1. 先查已有 Issue 和 PR。涉及存档格式、跨仓接口或较大玩法调整时，建议先讨论方案。
2. Fork 对应仓库，从上表的目标分支新建工作分支。以整合包为例，克隆自己的 Fork 后执行以下命令。

   ```sh
   git fetch https://github.com/ashbillzw/niijima-railways-modpack.git agent-dev-1.6
   git switch -c fix/recipe FETCH_HEAD
   ```

3. 一次 PR 解决一个问题。提交前检查差异，避免夹带个人配置、日志、存档和构建产物。引入第三方资源时注明来源和授权范围。
4. 推送到自己的 Fork，向表中对应分支发起 PR。说明改了什么、如何复现和验证、还有哪些情况没测。涉及界面时附前后对比图。

## 怎样验证

- **配方、脚本和配置**。在同版整合包的独立实例中，把改动按 `pack/overrides/` 下的相对路径放到游戏目录。重启游戏，复现原问题，再检查相关玩法和 `logs/latest.log`。涉及服务端时说明是否在专服验证。
- **整合包打包**。需要检查成包结果时，在 Windows 上确保命令行能运行 `7z`，从仓库根目录执行 `.\build-test.bat`。脚本会下载缺少的依赖并生成 `build/pack-test.zip`。打包成功后，还要在游戏中检查实际效果。
- **网页和文档**。检查链接、图片和换行。网页改动请在桌面和窄屏下检查相关交互。
- **模组与启动器**。Yukisaki 按[构建说明](https://github.com/ashbillzw/Yukisaki/blob/master/README.md)使用 JDK 17 在根目录执行 `.\gradlew.bat build` 或 `./gradlew build`。启动器请参考其[贡献指南](https://github.com/ashbillzw/PrismLauncher/blob/develop/CONTRIBUTING.md)，在独立实例中验证受影响的流程。
