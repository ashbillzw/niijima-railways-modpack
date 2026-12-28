# PictureSign 大图和偏移图片的视锥剔除

2026-12-29，检查 1.6.beta11 普通版和同版实例。固定相机位置，只转动视线，木牌出画时仍在屏幕内的图片也消失。静止告示牌的直接原因是 Forge 和 Embeddium 用来判断可见性的渲染包围盒只覆盖木牌所在的一格。已完成离线分析和几何验证，未安装补丁或启动游戏。

## 判定顺序

1. PictureSign Fabric 2.0.0 经过 Connector 映射后，普通牌和悬挂牌渲染器都实现了 `shouldRenderOffScreen`（`m_5932_`）。启用时 `PictureSignType.hasPicture` 检查正反面。Embeddium 0.3.31 的 `ChunkBuilderMeshingTask` 据此将图片牌列为全局方块实体，可脱离所属区段的可见性列表。
2. Forge 47.4.6 在 `SignBlockEntity.getRenderBoundingBox()` 返回方块坐标到各轴加一的范围，悬挂牌继承此方法。Forge 的 `LevelRenderer` 对普通和全局方块实体都追加了这个盒子的视锥检查。对照 1.20.1 未经 Forge 修改的客户端，同位置没有这道逐方块实体的检查。
3. 本包由 Embeddium 的 `SodiumWorldRenderer` 负责该路径。`renderBlockEntities` 和 `renderGlobalBlockEntities` 都先调用 `Viewport.isBoxVisible(blockEntity.getRenderBoundingBox())`。该检查在本包开启。失败时不会进入渲染分派器，PictureSign 后续在渲染器中计算的尺寸、偏移和旋转均来不及参与判定。
4. EntityCulling 1.11.2 在 `BlockEntityRenderDispatcherMixin.render` 对上述全局标志为真的方块实体直接放行。Chloride 1.7.2 的 `TileDispatcherMixin` 检查距离，水平距离平方阈值为 4096，纵向另有判定。PictureSign 的默认渲染距离为 64 格。这些距离限制仍可能影响远处的大图，但固定相机位置转头不会改变距离。加入这两套白名单都无法改变前面的视锥检查。

## 离线验证

使用实包 Embeddium 的 `Viewport`、`SimpleFrustum` 和 Forge 客户端 `Frustum`，以 PictureSign 的尺寸和偏移记录、游戏 `PoseStack` 重现四角变换。相机在原点，垂直视野 70°、16∶9，每组水平转一圈，步长 1°。在图面上取 17 × 9 个采样点，至少一个点在视锥内才计作已知可见。仅测试几何，未计算遮挡、背面、媒体下载或实际帧耗时。

| 场景 | 至少一个采样点入画 | 只用木牌框漏判 | 合并框漏判 | 合并框比两个框分别测试多放行 |
| --- | ---: | ---: | ---: | ---: |
| 横向偏移 | 132 | 25 | 0 | 4 |
| 大图 | 158 | 49 | 0 | 0 |
| 旋转并偏移 | 184 | 77 | 0 | 3 |
| 背面 | 135 | 44 | 0 | 0 |
| 远偏移留空 | 106 | 106 | 0 | 16 |

两套函数对各框结果一致。例如木牌在 (12, 0, −8)，面向初始相机，图片宽 10、高 5，局部偏移 (−7, −2, 0)，无额外旋转。视线朝 −Z 时，木牌框在视锥外，图片框仍在视锥内。用合并框后，全部 1800 个方向中仍剔除了 939 个方向。该组数字只适用于这些几何样例。

## 建议修法与边界

在行先客户端按 PictureSign 可用性启用兼容代码，只扩展有可视媒体的告示牌的渲染包围盒。保留原方块盒和普通牌行为。复用 `PictureSignRenderer.getDimensions`、`getOffset` 的几何计算，按 `PictureRenderer.render` 的平移和 Y、X、Z 旋转顺序变换正反面各自的四角。图面局部 Z 为 1，宽高从 0 起算。给零厚度方向留小余量后合并。只读本地牌面数据，不在可见性判定里读取链接内容。缓存以方块状态和两面文字变化为失效条件，避免逐帧解析。纯音频、无效或非有限参数回退原框。

优先用有限合并框，保留深度测试和距离限制。偏移特别大时，合并框会覆盖中间空白，实际测到额外开销后再考虑分别检查木牌和图片。实机需单测正反面、墙牌、悬挂牌、跨区段、改字后立即生效、普通牌及远距。Create 0.5.1.j 的活动结构通过 `BlockEntityRenderHelper` 调用渲染器，整车还有独立的可见性判定，静止牌的结论不直接外推到列车。与 C28 画面位置和 C92 图片格式问题分开验证。

## 列车和其他 Create 活动结构

本包 Create 0.5.1.j、Flywheel 0.6.11-13 另有两道判定。即使静止牌已经修好，整节车厢或装置离开画面时，仍可能连带剔除大幅偏移或超出车体的图片。

- `CarriageContraptionEntityRenderer.shouldRender` 和 `OrientedContraptionEntityRenderer.shouldRender` 都经 `ContraptionEntityRenderer` 到达 `EntityRenderer.shouldRender`。在普通视锥路径，实体的 `getBoundingBoxForCulling()`（`m_6921_`）向外扩 0.5 格后参与测试。所查车厢与活动结构继承实体的默认实现，取值来自车体自身。
- `ContraptionRenderInfo.beginFrame` 先清空矩阵，拿同一接口返回的框外扩 2 格做测试。未通过时，结构不在本帧可见列表内，无法正常准备渲染矩阵。`ContraptionRenderDispatcher.renderFromEntity` 遇到矩阵未就绪会返回。只放行实体渲染器仍可能丢图。Flywheel 实例化路径也调用了这段帧准备逻辑。
- 结构内的木牌由 `Contraption.getSpecialRenderedBEs()` 和 `BlockEntityRenderHelper` 交给方块实体渲染器。车厢过传送门时，`CarriageContraption` 会筛选这个集合。不要一律把全车所有木牌算进来。
- Embeddium 的 `SodiumWorldRenderer.isEntityVisible` 还可检查可见区段。EntityCulling 的 `NMSCullingHelper.getCullingBox` 对普通实体也读取 `m_6921_`。静止牌的跳过遮挡检查规则不能外推到整辆车。上述两项与墙体遮挡、已加载范围、距离限制需另行实测。

### 运动样例

使用实际 Forge 视锥函数和上述两种外扩量，模拟四组车体姿态，每组 360 个。前三组图片宽 16 高 6，局部横向偏移 −23 格。升降组宽 6 高 18，纵向偏移 −21 格。各组均故意让图片伸出结构。沿用静止组图面采样，姿态和车体框为几何样例，未运行 Create 游戏场景。

| 场景 | 已知图面入画 | 0.5 格漏判 | 2 格漏判 | 合并后任一处漏判 | 0.5 格合并框额外放行 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 横移 | 219 | 22 | 2 | 0 | 116 |
| 转弯并倾斜 | 209 | 48 | 38 | 0 | 112 |
| 轴承旋转 | 125 | 125 | 125 | 0 | 60 |
| 升降 | 245 | 90 | 70 | 0 | 44 |

已知入画 798 个姿态。两道检查的漏判有重合，合计漏掉 285 个不同姿态，合并后为 0。最后一列按所有姿态统计，与车体框和图片框各外扩 0.5 格后分别检查再取或相比，合并框多放行 332 次。偏移越大，中间空白和旋转带来的保守范围越值得注意。该数字只反映几何判定，不能折算为帧率损失。

### 建议实现边界

1. 共用静止牌的局部四角计算。只为含可视媒体且越界的结构补充客户端渲染范围。按结构重建、牌面变更和过门筛选更新局部数据。无图片时沿用原路径，避免每帧遍历全部方块。
2. 在可见性判定前，按 `ContraptionRenderInfo.setupMatrices` 的帧间插值平移和 `applyLocalTransforms` 还原当前姿态，将木牌局部坐标和图片四角变到世界坐标。勿直接复用尚未就绪的矩阵或仅套用上一帧的位置。每帧重复查询复用结果，非渲染线程只读安全快照。
3. 优先在活动结构的 `getBoundingBoxForCulling()` 统一提供有限扩展框，保留原框、车厢就绪与挂载等条件。避免改动实体物理盒、`Contraption.bounds`、碰撞、点选、追踪距离和服务器逻辑。若大偏移空白造成实机开销，再在两处视锥测试中分别检查车体和图框。不要关闭全局剔除。
4. 实机在车体刚出画、仅有图片一角入画、两者都出画三种状态间来回切换。覆盖直轨、弯坡、轴承、升降、装拆、跨区段和穿门，比较有无图片的对照车、遮挡与快速运动边缘闪烁。静态和运动样例都尚未验证实机、光影或性能。

## 行先本地实现与验证范围

2026-12-29 在行先 master 的 fa37d9b（1.6.0.fo）基础上实现，前述 beta11 含 1.6.0.fn，用于复现基线。代码位于行先 `src/main/java/com/ashbill/yukisaki/` 下的 `compat/picturesign/` 和 `mixin/picturesign/`。三个 Mixin 仅在客户端注册，按模组存在性启用。

- `SignBoundsMixin` 在牌面文字对象或方块状态变化时重算两面局部顶点。`PictureSignGeometry` 经 Connector 映射后的 PictureSign 私有方法读取尺寸和朝向。若升级后无法绑定，保留原渲染范围，日志可查 `PictureSign geometry unavailable`。
- `ContraptionFrameMixin` 在 Create 每帧检查之前通过 `ContraptionPictures` 重算当前可渲染木牌的图片范围，`ContraptionBoundsMixin` 将其并入渲染专用盒。未改物理包围盒、距离或网络行为。
- 本轮仅通过 Java 17 语法解析、注册项、依赖签名及差异检查。前文的离线数字来自独立几何样例。用户要求先不构建，尚未验证编译、混淆后方法名、Connector 实际反射访问、Mixin 运行、实机画面或性能。未更新实例或发布。
