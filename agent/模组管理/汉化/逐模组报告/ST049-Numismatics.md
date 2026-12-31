# ST049 Create: Numismatics — 阶段记录

> **待办维护位置更新（2026-10-24）：** 本文的待办／下一步／候选清单保留为历史与技术依据，不再独立维护状态；有效任务统一见[总 todo](../../../todo-list.md)，炼药锅 mini todo 为例外。功能台账、测试步骤及来源证据仍在本文维护；旧“待实现／待决定”不覆盖总表及mini的最新结论。

日期：2026-10-17。状态：待讨论，尚未应用；不计入完成项或补译数量。

当前 CreateNumismatics-1.0.11+forge-mc1.20.1.jar 有 108 个英文键、无中文。官方 Layers-of-Railways/CreateNumismatics 的 1.20.1/1.0.x（18b06ac5f2c49603ff436002e57b3b24b374a718）及 1.21.1/1.0.x（f1e990607169bd7e1dda541091a4b176882bd951）所查 common/src/main/resources/assets/numismatics/lang/zh_cn.json 均为空对象；不是已有完整中文可直接复用。

## 用户待讨论事项

用户回复：“我觉得这个可以写个todo待讨论，因为我想直接改成X元币这样了（（”。因此暂不采用图案译名或保留英文的二选一；将“X元币”作为待讨论方案。六种币对应面额、计价基础和兑换关系尚未核定，不自行赋值，不调整经济机制。此项只针对当前模组，不推广为其他模组货币的永久偏好。

## 已做与接续

本机 `C:/mydata/Agents/Codex-CreateTrainResync/lang-audit/st049-draft.json` 保存 102 个非币名草稿，生成脚本为同目录 st049-draft.py；尚未写入包内语言覆盖。六种币名 Spur、Bevel、Sprocket、Cog、Crown、Sun 未定稿。草稿不可视为已交付翻译；下次结合币值讨论审校后再应用、验证并输出代表性译文。

已核对当前 VendorBlockEntity 的买卖模式：商户的 BUY/SELL 与顾客交互采用相反方向，不能为追求词面一致直接交换 action 文本。字节码证据保存在同目录 st049-VendorBlockEntity.txt 和 st049-VendorBlockEntity$Mode.class.txt。

用户要求当天停止，未运行游戏、未打包、未提交、未部署。待办见 agent/todo-list.md 的“汉化：Numismatics 币名与面额”。

## 2026-10-18 跨机保留

102键草稿已复制到仓库[未应用草稿](../草稿/ST049-Numismatics-未应用.json)，仅作为待审校资料，不在pack中，不包含六种待定币名。本机生成脚本及字节码证据另外保存在跨机交接资料包；旧本机路径仅供追溯。

## 2026-10-18 非币名文本已应用

在用户继续全部翻译授权下，102条非币名草稿已经逐项对照当前英文并应用到pack/overrides/kubejs/assets/numismatics/lang/zh_cn.json。上文“尚未应用”仅指此前状态；六种币名仍未应用，不改变面额、配方或经济逻辑。占位符、强调标记和键名检查通过；未游戏验证。币制选项尚待回复，不能视为用户已选保留比例或十进制。

仓库旧草稿保留作历史参考，实际生效文件以pack内覆盖为准。初筛仍不计完成。

十条代表性译文：

| 键 | 中文 |
|---|---|
| `advancement.numismatics.is_this_legal` | 这合法吗？ |
| `advancement.numismatics.questionable_investment.desc` | 以高于面值的价格购买硬币<br>§7（隐藏进度） |
| `block.numismatics.andesite_depositor` | 安山投币器 |
| `block.numismatics.bank_terminal.tooltip.summary` | 用于访问自己的银行账户，或你_获得授权_的账户。 |
| `block.numismatics.blaze_banker.tooltip.summary` | 以银行家的名义开设账户，方便多人共用。将_银行卡_放入对应槽位，即可绑定此银行家。 |
| `block.numismatics.creative_vendor.tooltip.summary` | 售货机的_创造模式_版本，设置后永远不会装满或售罄。 |
| `command.numismatics.arguments.enum.invalid` | 错误：无效的枚举值“%s”。有效值：%s |
| `gui.numismatics.vendor.full.named` | 售货机已满，请联系%s清空 |
| `item.numismatics.id_card.tooltip.summary` | _右击_绑定，_潜行点击_清除绑定。放入货币模组方块的_授权菜单_，即可允许绑定的玩家使用该方块。 |
| `item.numismatics.blue_card` | 蓝色银行卡 |

## 2026-10-18 币制决定：保留原兑换比例

用户明确确认“肯定是保留原本的兑换比例”。仅讨论中文显示名称与面额标注，不改币值、兑换配方或经济机制。具体面额名称尚待确认，不将保留比例解释为已选定某枚币等于1元。

已核对当前1.0.11 JAR的`dev.ithundxr.createnumismatics.content.backend.Coin`静态初始化与value字段：Spur=1、Bevel=8、Sprocket=16、Cog=64、Crown=512、Sun=4096（以Spur为基础单位）。字节码证据：本机工作目录`lang-audit/st049-Coin.txt`。若Spur命名为1元币，则依次为1、8、16、64、512、4096元币；这是待确认建议，尚未应用六个币名。

## 2026-10-18 六种币名确认并应用

用户确认最小币Spur为1元，采用1元币、8元币、16元币、64元币、512元币、4096元币，分别对应Spur、Bevel、Sprocket、Cog、Crown、Sun。保留原币值与兑换比例，仅修改六个中文显示名称，不修改配方、配置或代码。本次新增6键，ST049累计108键，覆盖当前108个英文键。JSON解析与键集合检查通过；未游戏验证、打包或提交。此前币名待定记录被本节替代。

## 2026-11-18 创造栏译名与金额 HUD 设计

创造栏译名定为「机械动力：金融学」。Spur 的物品名是「1元币」，Bank Terminal 的方块名是「银行终端」。

游戏内金额 HUD 拟右上对齐，依次显示 1元币图标、随身硬币折合总额、加号、银行终端图标、个人银行余额。银行余额为零时省略加号及其后整段。隐藏原版 HUD（F1）或显示调试界面（F3）时隐藏整行，可由客户端配置关闭。当前为方案。已在本包 1.0.11 JAR 核对个人账户读取接口：`GlobalBankManager.getAccount(Player)`、`BankAccount.getBalance()`。

### 2026-11-18 · test0072 实装与源码复核

TrainResync 1.6.0.bj 已实现上述右上角 HUD。客户端按 Numismatics 币面值统计原版物品栏和副手的散币，每个可见游戏刻最多扫描一次。服务端每 10 tick 使用玩家 UUID 查询已有账户，只向该玩家同步首次读取的余额及后续变化。退出连接时清除客户端余额。客户端首次运行会生成 `config/trainresync-currency-client.toml`，设置 `showCurrencyHud = false` 可隐藏整行。

二次审计核对了分角色情况、只读账户查询、金额折算、零余额布局及 F1/F3 条件。Forge 47.2.0 的 consumerMainThread 已调用 setPacketHandled(true)，本版回调内重复调用一次，可省去。Gradle build 和现有检查通过。普通包、测试包和两服共享引用已更新，本机启动器索引已登记 1.6.test0072（master/69）。专服存取款、退服换号、右上角布局及显隐仍待游戏内实测。
2026-11-18 后续构建：TrainResync 1.6.0.bk 已包含余额回调精简，Gradle assemble 成功，普通包及本地测试包 1.6.test0074（master/71）已生成。两服共享 JAR 引用已更新，未进行游戏内验收。

### 2026-12-30 · 小地图与余额显示

本次本地调整取代上文的加号排版。行先 `currency/CurrencyHud.java` 去掉现金与银行余额之间的加号，保留 6 像素间距、金额及负号，银行余额为零仍只显示现金。JDK 17 单类编译通过，隔离模拟绘制核对零、正负数、整型上下界及 F1/F3 和配置显隐。未进游戏，待本批工单统一构建行先并换入客户端包。

`pack/overrides/defaultconfigs/ftbchunks/client-config.snbt` 仅改 `minimap.position_offset_y` 从 0 到 15。核对 beta14 三版与 FTB Chunks 2001.3.8、FTB Library 2001.2.13，右上角地图向下偏移。仅缺少 `local/ftbchunks/client-config.snbt` 时复制预设，原地更新保留已有配置（含 0）。当前启动器跨实例的 `mergeFtbMaps` 仅迁移 `local/ftbchunks/data`，目标缺配置时采用新预设。
