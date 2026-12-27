# C39 · 机械动力：雷达 0.4.3

2026-12-25，test0217。核对当前 JAR 的英文、中文与 KubeJS 覆盖。沿用火控望远镜、物理结构、炮塔底座和筛选器。对照英文修正数据链接器 3 处重复字、3 处网络控制器误指监视器及自动瞄准按钮。保留监视器本身和旧思索里实际指向监视器的说明。望远镜说明按动作分开高亮，修复原文下划线不配对。坐标格式和 ID 不改。

本轮依据锁定版本翻译，没有合入其他版本的语言包或 PR。公开检索未定位到可直接替用的同版完整补丁，未穷举上游全部分支。运行验证范围见[整包报告](../C39整包汉化扫描-20261225.md)。

本轮涉及 86 键。

| 键 | 简体中文 |
|---|---|
| `block.create_radar.data_link` | 数据链接器 |
| `create_radar.data_link.fail` | 数据链接器没有有效目标，请尝试重新放置 |
| `create_radar.data_link.title` | 数据链接器 |
| `block.create_radar.arad_guidance` | 反雷达制导单元 |
| `block.create_radar.fire_controller.tooltip.summary` | 所连接的\_炮塔底座\_瞄准目标后，输出\_红石信号\_。 |
| `block.create_radar.identification_transponder` | 识别应答器 |
| `block.create_radar.identification_transponder.tooltip.behaviour1` | 设置物理结构的\_名称\_和\_识别码\_。若识别码与\_网络控制器\_中\_识别筛选器\_的记录匹配，系统便不会自动瞄准该物理结构。 |
| `block.create_radar.identification_transponder.tooltip.condition1` | 放置在 VS2 物理结构上时 |
| `block.create_radar.jammer` | 雷达干扰器 |
| `block.create_radar.network_filterer` | 网络控制器 |
| `block.create_radar.radar_guidance_block` | 雷达指令制导 |
| `block.create_radar.radar_warning_receiver` | 雷达告警接收器 |
| `block.create_radar.radar_warning_receiver.tooltip.behaviour1` | 进入雷达\_探测范围\_时发出提示音，被雷达\_锁定\_时发出另一种警报声。 |
| `block.create_radar.radar_warning_receiver.tooltip.condition1` | 放置在 VS2 物理结构上时 |
| `create_radar.binoculars.base_text` | 火控望远镜 |
| `create_radar.binoculars.controller` | 已链接控制器 |
| `create_radar.binoculars.hit` | 目标： |
| `create_radar.binoculars.no_controller` | 未链接控制器 |
| `create_radar.binoculars.out_of_range` | 超出范围 |
| `create_radar.binoculars.paired` | 已配对 |
| `create_radar.data_link.commit_failed` | 提交失败 |
| `create_radar.data_link.controller_already_linked` | 已链接该控制器 |
| `create_radar.data_link.controller_no_weapon_group` | 控制器尚未分配给炮塔底座 |
| `create_radar.data_link.duplicate_controller_type` | 控制器类型重复 |
| `create_radar.data_link.filter_attach_denied` | 已链接该控制器 |
| `create_radar.data_link.filterer_set` | 已选中网络控制器 |
| `create_radar.data_link.invalid_filter_target` | 筛选目标无效 |
| `create_radar.data_link.link_to_monitor` | 请链接监视器或炮塔底座 |
| `create_radar.data_link.mount_set` | 已选中炮塔底座 |
| `create_radar.data_link.only_pitch_allowed` | 只能连接俯仰控制器 |
| `create_radar.data_link.place_failed` | 放置失败 |
| `create_radar.data_link.select_mount_or_filterer_first` | 请选择炮塔底座或网络控制器 |
| `create_radar.data_link.too_far` | 距离过远 |
| `create_radar.guided_fuze.linked_monitor` | 已链接网络控制器： |
| `create_radar.guided_fuze.no_monitor` | 未链接网络控制器 |
| `create_radar.id_block.name_input` | 名称 |
| `create_radar.item.binoculars.out_of_range` | 超出范围 |
| `create_radar.monitor.click_hint` | 点击选择 |
| `create_radar.monitor.no_monitor` | 未找到监视器 |
| `create_radar.monitor.not_linked_controller` | 未链接或未连接控制器 |
| `create_radar.monitor.offline` | 雷达离线 |
| `create_radar.monitor.title` | 雷达监视器 |
| `create_radar.monitor_jammed` | 检测到干扰器！ |
| `create_radar.network_filter.filter_removed` | 已从网络中移除筛选器！ |
| `create_radar.network_filter.invalid` | 物品无效！ |
| `create_radar.network_filter.invalid_block` | 该方块不属于网络 |
| `create_radar.network_filter.success` | 已将筛选器添加到网络！ |
| `create_radar.network_filter.valid_block` | 已绑定到网络！ |
| `create_radar.ponder.network_setup.header` | 使用网络控制器 |
| `create_radar.ponder.network_setup.text_1` | 网络控制器是雷达网络的核心 |
| `create_radar.ponder.network_setup.text_2` | 在网络控制器中装入筛选器，可以筛选探测目标并设置瞄准方式 |
| `create_radar.ponder.network_setup.text_3` | 用数据链接器连接监视器 |
| `create_radar.ponder.network_setup.text_4` | 同样可以连接雷达 |
| `create_radar.ponder.network_setup.text_5` | 还可以连接武器网络 |
| `create_radar.ponder.tag.weapon_network` | 武器网络 |
| `create_radar.ponder.tag.weapon_network.description` | 用于搭建武器网络的组件 |
| `create_radar.ponder.weapon_setup.header` | 搭建简易武器网络 |
| `create_radar.ponder.weapon_setup.text_1` | 在炮塔底座下方放置偏航控制器 |
| `create_radar.ponder.weapon_setup.text_2` | 用数据链接器连接 |
| `create_radar.ponder.weapon_setup.text_3` | 用同样的方法连接俯仰控制器 |
| `create_radar.ponder.weapon_setup.text_4` | 火炮瞄准目标后，开火控制器会输出红石信号 |
| `create_radar.ponder.weapon_setup.text_5` | 用数据链接器接入雷达网络 |
| `create_radar.ponder.weapon_setup.text_6` | 红色的数据链接器表示武器网络，蓝色表示雷达网络 |
| `create_radar.radar_button.artillery` | 火炮模式 |
| `create_radar.radar_warning.evade_left` | 向左急转！ |
| `create_radar.radar_warning.evade_right` | 向右急转！ |
| `create_radar.radar_warning.threat.guns` | 机炮来袭！ |
| `create_radar.radar_warning.threat.missile` | 导弹来袭！ |
| `create_radar.radar_warning.threat_bearing_direction` | %s 点钟方向！ |
| `display_link.clear` | 清除 |
| `display_link.set` | 已设置目标 |
| `display_link.success` | 成功！ |
| `display_link.too_far` | 距离过远 |
| `item.create_radar.binoculars.tooltip.behaviour1` | 将\_火控望远镜\_与\_网络控制器\_配对。 |
| `item.create_radar.binoculars.tooltip.behaviour2` | \_开镜\_后按住\_鼠标左键\_，已连接的火炮就会瞄准视线所指的位置。 |
| `item.create_radar.binoculars.tooltip.condition1` | 潜行时右击网络控制器 |
| `item.create_radar.binoculars.tooltip.condition2` | 使用已配对的望远镜开镜时 |
| `item.create_radar.binoculars.tooltip.summary` | 可手动控制已配对的\_网络控制器\_所连接的火炮。 |
| `item.create_radar.ident_filter_item.tooltip.summary` | 放入\_网络控制器\_后，可让系统在自动瞄准时忽略指定的\_玩家\_和\_VS2 物理结构\_。 |
| `item.create_radar.radar_filter_item.tooltip.summary` | 放入\_网络控制器\_后，可在\_监视器\_上隐藏指定类别的\_生物\_和其他\_实体\_。自动瞄准也会忽略这些\_实体\_。 |
| `item.create_radar.target_filter_item.tooltip.summary` | 放入\_网络控制器\_后，可启用\_自动瞄准\_并设置瞄准方式。关闭自动瞄准后，\_视线\_设置仍然生效。 |
| `create_radar.key.categories.create_radar` | 机械动力：雷达 |
| `create_radar.item.safe_zone_designator.no_monitor` | 未链接网络控制器 |
| `create_radar.item.safe_zone_designator.set` | 已设置网络控制器 |
| `create_radar.no_monitor` | 未链接网络控制器 |
| `create_radar.radar_button.auto_target` | 自动瞄准 |
