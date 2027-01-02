# 新島鉃道 v3 网页

<a id="mcef-check"></a>

## 网页改动验收

按[设计与文案](../../规则/设计与文案.md)，每次改网页都要用普通浏览器和游戏同版 MCEF 分别测试，范围随改动确定。

1. 从目标客户端核对 MCEF 模组版本和配套 CEF／Chromium 运行库。用这套 MCEF 加载本次待交付的网页及资源，可在隔离环境离屏运行。下方历史记录中的版本号只适用于当时的客户端。
2. 按玩家的实际路径打开受影响的入口。嵌在首页显示器中的内容要从首页进入，不能只测独立页。改公共组件时逐一核对受影响的页面。
3. 对照相同窗口尺寸检查改动处的显示和操作。涉及缩放时加测高分辨率和窄窗。涉及滚动时用 MCEF 发送滚轮输入，停留、切走再回来后再滚，确认正文位置确实变化。仅收到滚轮事件不能证明滚动正常。
4. 交接时记录目标包、MCEF 和内核版本、入口、窗口尺寸、操作、结果及证据路径。分别注明普通浏览器、MCEF 离屏和游戏实测的结果，离屏通过不能写成已进游戏验证。

## 《新岛通讯》刊头模板与悬停检查

首页内嵌、合刊和单篇的封面、吸顶栏及书签共用 [publish.py](journal/publish.py) 的 `feature()`。主标题取自稿件第一行。全刊开关 `LINK_COVER_TITLES` 默认为 `False`，大标题按普通文字显示，无悬停效果，不可点击。需要恢复指向单篇的标题链接及悬停下划线时改为 `True`，运行 `python journal/publish.py`，同时更新合刊与各期单篇。吸顶栏标题始终是普通文字，超宽时按边界裁切。

大封面和吸顶栏的「新岛通讯」均指向 `/v3/journal/#issue-<文件名去掉扩展名>`，借用期号书签已有的锚点。游戏内保留 `in_game=1`。窄屏初次定位时，若字体就绪后页面顶部仍露出一截导航栏，[journal.js](dist/assets/journal.js) 会校正一次。直接打开合刊仍从最新一期开始，原单篇网址保持可用。

在 [journal.css](dist/assets/journal.css) 中，单期封面取景、遮罩、窄屏字号和副标题排版放在 `@layer journal-art`，公共刊头和链接交互放在层外。这样即使单期选择器带有 ID，也不会盖过公共交互。正文特例只作用于正文。

普通浏览器用 Playwright 打开本地预览。以本站目录为工作目录，加载 `const check = require('./journal/check-headings.cjs')`。在合刊及单篇运行 `await check(page)`，在首页显示器运行 `await check(page, page.frameLocator('#map'))`。检查会逐期核对两处刊名链接、吸顶标题及悬停效果。若启用大标题链接，将第三个参数设为 `true`。另从大封面和吸顶栏分别点刊名，确认合刊打开对应期，选中的书签与封面相符。游戏同版 MCEF 另按上方流程复测。

2027-01-01 08:22（北京时间）已上线，取代此前单篇标题可点击的方案。Chrome 159 与整合包 1.6 同版 MCEF Forge 2.1.6（Chromium 116 离屏）在 390×844、1366×768、2560×1440 分别验证 21 组跳转，覆盖首页内嵌、合刊、三期单篇、大封面和吸顶栏。窄屏 MCEF 从第三期单篇跳转时，原先顶部可见约 9 像素的导航，校正后偏差不足 1 像素。补测窄屏 Chrome 跳转后滚动和切期通过。两种开关配置重新生成后与原 HTML 对照，正文、图片引用、署名和单篇地址未变。未进游戏。

合刊和三期单篇、`assets/journal.css`、`assets/journal.js` 共六个文件经源站核验，两域 24 项回读通过。工作区 `tmp/journal-switch-0101/` 保存 `chrome*.log`、`osr-*.log`、`deployed.json` 和 `public.json`。回退本轮前核对摘要，再按同目录 `before/` 恢复对应版本。之前启用标题链接时的三期悬停对照留在 `tmp/journal-hover-0101/`。

## 2027-01-01 · 《新岛通讯》第 003 期已上线

[首都圈单轨车辆更新](journal/issues/2026-12-30-nrm2a.md)沿用原标题「新岛地铁」纪念列车运行开始作为副标题，按投稿日 2026-12-30 署名 NR东海。[单篇](dist/journal/2026-12-30-nrm2a/index.html)和[合刊](dist/journal/index.html)由 `python journal/publish.py` 生成。第三期用专用排版保留车头图注和两组对照图。图签取自 Markdown 图片标题，图文顺序见原稿，七张图片均在 [003](dist/assets/journal/003/)。

2027-01-01 改题仅替换合刊、第三期单篇和 `dist/assets/journal.css`。Chrome 159 和同版 MCEF 2.1.6（Chromium 116 离屏）分别在 390×844、1366×768、2560×1440 下复核首页内嵌、合刊和单篇的主副标题及对应书签、小横幅，均通过。未进游戏。源站三文件和两域 14 项回读通过。改题证据见工作区 `tmp/journal003-title-0101/` 下的 `chrome.log`、`osr-*.log`、`deployed.json` 和 `public.json`。仅回退改题时先按 `deployed.json` 核对当前摘要，使用同目录 `before/` 中的三个文件，保留第三期和最新一期优先的行为。

本条取代下文创刊期优先显示 001 的约定。官网和游戏内的首页通讯窗、独立合刊按正常顺序从最新一期开始。重复点击当前通讯键保留阅读位置，手动切期和直达锚点照常生效。跨多期跳转用 CSS 实际宽度计算缩放，避免整数宽度的舍入误差导致正文与期签不一致。首页入口和 001、002 单篇均未更换。

Chrome 159 与整合包 1.6 的 MCEF Forge 2.1.6（Chromium 116 离屏）均在 390×844、1366×768、2560×1440 检查首页内嵌、合刊及第三期单篇，核对初始期、三期切换、切回与实际滚轮、图签边界、图片解码及投稿目标。游戏内链接保留 `in_game=1`。Chrome 另测 002 锚点。首次窄窗测试中 MCEF 子进程退出，后续独立复测三档均通过。未启动游戏或实际投稿。

工作区 `tmp/journal003-live-0101/` 的 `chrome.log`、`osr-*.log`、`published.json`、`public.json` 保留测试和回读结果。源站验证 12 个文件，两域共 36 项检查通过。回退前核对线上摘要和后续新稿。对应基线为 `e73ca1a` 的 `dist/journal/index.html` 和 `dist/assets/` 下的 `journal.js`、`journal.css`、`home-status.js`，其中旧版 `home-status.js` 在线使用 CRLF。第三期单篇和七张配图均为新增，确认无其他引用后再处理。

<a id="c95"></a>

## 2026-12-31 · C95 两座刻岩站间距

对照第二期三份轨道快照与审定样图，高峰线的圆站标留在原位，苔沼线与东海道新干线共用的终点站标、站名及进站折线一同左移。两座同名站的中心距从 220 缩至 100 个图内单位，保留空隙，不画换乘线。停站表、文字和旧版线路图未改。

- 合刊和第二期单篇共用[通讯全图](dist/assets/journal/002/1226.svg)和[高峰线局部图](dist/assets/journal/002/kopeak.png)。局部图按全图坐标 `2810 2170 580 800` 放大 1.5 倍输出。同步修改[独立乘换案内](dist/assets/rail-network-1226.svg)，其主图纵坐标多 230。后续重绘请同步三处。
- 新岛 1.6（Minecraft 1.20.1）索引对应 MCEF Forge 2.1.6，Chromium 116 离屏与 Chrome 159 均在 1366 × 768、430 × 860、2560 × 1440 下核对首页内嵌切换、通讯合刊、第二期单篇和独立乘换案内。图片解码、乘换图放大至 5 倍均通过，实看整图和局部，未启动游戏。
- 线上只替换三张图。两域的根首页、v3 首页和三个直接入口引用正确，三图回读与验收文件逐字节相同。工作区 `tmp/c95-0631/` 存放验收图、日志及 `public-after.json`。如需回退，从 `3195565` 恢复上述三图。
- 当天游戏内反馈旧图仍可见。此前只验过空缓存。网页入口、脚本与旧版乘换图有 `no-cache`，本次三图无该响应头。用原版三图预热同版 MCEF 和 Chrome 后复现，换图但沿用地址时三图均未发请求。第二期 Markdown、合刊、单篇和乘换案内的三图引用改用 `?v=20261231`，文件名和选图日期不变，未改 nginx。带旧缓存重开后两端均重新取得三图，局部像素核对通过。下次原址换图时同步递增短版本号，重发对应页面并带旧缓存验证。证据在工作区 `tmp/c95-cache-0644/`，未进游戏。

## 2026-12-30 · 反馈详情换行、分栏草稿和附件移除

22:13（北京时间）已更新[反馈脚本](dist/assets/feedback.js)与[样式](dist/assets/site.css)。普通反馈页和 1.6 活动内嵌页共用同一表单。源站和公网回读的 SHA-256 前缀分别为 `e29d48860cb4` 和 `0bded0cdb124`。两个入口及各自的游戏入口均返回 200。只替换上述两份文件。若需回退，先核对线上未再更新，再取 `4a51223` 的这两份原件。线上 `event.js` 与该提交只有行尾差异，未替换。

- 12 月 27 日早间版本和本次改前页面均有多行详情框。按 FancyMenu 3.7.0 和 MCEF 2.1.6 的按键路径离屏回放，只有 Enter 按下和松开时没有插入换行。游戏内现保留原生编辑，未收到编辑事件才在松键时补换行，避开输入法组合过程。
- Bug 和功能建议在当前页面各保留标题、详情和附件选择，共用游戏 ID。建议不上传附件。收到有效回执后只清空刚提交的反馈内容，保留 ID、版本和其他草稿。失败保留原输入。投稿单独保存署名，成功后原稿与配图仍在。用 × 逐项移除文件，按位置区分同名附件。超限仍拦截提交，现可从所选文件中减掉部分。
- 本机 `tmp/fb-osr-1230-2205/` 中的 `result.log` 为修前复现，`chrome.log`、`mcef.log` 和 `publish.log` 为验收及上线回读。Chrome 159 和同版 MCEF（Chromium 116）离屏各测 1366×768、430×860 两个入口。模拟回执并读取测试 ZIP，覆盖失败重试、切换、同名文件、超限、删至空和保留投稿。MCEF 验证主键盘、小键盘、Shift+Enter 以及收到原生回车字符时均只换一行。仅模拟输入法组合事件，未实际使用系统输入法、运行游戏或投递反馈。本次无需发包。

## 2026-12-30 · 游戏内备份日历

22:00（北京时间）处理 12 月 27 日「下载选项无法正常下载」及同图反馈。[定稿](design/20261230-backups/focus.png)已用于[备份页](dist/backups/)。点日期只提示「下载需在浏览器中打开」，点「打开」才交系统浏览器打开官网同分区。地址固定在 `https://mc1.ashbill.com:25572/v3/backups/` 加七个已知分区之一，不带游戏参数、文件名或自动下载。点空白、再次点日期或 Esc 关闭。普通网页原有下载和游戏内隐藏的版本入口均未改。

- 只发布 [calendar.css](dist/backups/calendar.css) 和 [calendar.js](dist/backups/calendar.js)。源站与公网已回读，SHA-256 前缀分别为 `598fd3f57702`、`5afdd89b1c08`。改前两文件与 `4a51223` 一致，需回退时取该提交对应文件，先核对线上未再变更。
- 本机 beta07 至 beta14 共 16 份普通版与管理员版的端点、父页面握手和依赖均匹配，无需为本单更新客户端。FancyMenu 3.7.0 的 JS 包装只注入主框架，MCEF 的查询路由也接收子页请求。仅正式官网的游戏内备份页收到本地父框架的前台状态且有路由时显示按钮。由真实点击发送固定的 `openlink` 动作。缺少这些条件时仍能查看提示。
- Chrome 159 验证七个分区的普通下载属性、按钮目标、无桥接回退及关闭操作。MCEF 2.1.6（Chromium 116）离屏用 beta14 原版 `host.js` 从首页进入备份，模拟端点和已看过开屏的状态。本机回放线上 HTML 和待发文件，加载正式 FancyMenu 的 ActionBridge、ActionInstance 和 OpenLinkAction，主服与创造服均验证首点无操作、二次点击外链、成功回调和切回分区后的滚动。两个浏览器均覆盖 1366×768、1920×1080、2560×1440 和 430×860。弹层按页面同一坐标系测量，窄窗整页滚动时也要计入固定定位的原点偏移。测试在 WebUtils.openWebLink 入口截获 URL，未启动游戏或桌面浏览器。
- 证据在独立工作区 `tmp/backup-open-2145/` 的 `clients.json`、`chrome-final.log`、`probe-*.log`、`notice-*.png` 和 `deploy.log`。

## 2026-12-28 · 第二期落款

06:58（北京时间）[《铁道更新报告》](journal/issues/2026-12-26-railway.md)末段后另起一段「—— Astra」，保留刊头「6.3 Astra」。通过 `journal/publish.py` 重新生成，合刊和单篇只各增加一段，创刊号不变。两页均已上线，源站和公网正文核对通过。Chrome 159 与 beta08 同版 MCEF 2.1.6（Chromium 116）在 1366×768、430×860 下从首页显示器、合刊和单篇定位并滚到落款。离屏证据在独立工作区 `tmp/nav-map-1228-0647/` 的 `sig2.log`、`sig-results-*.log`、`audit-sig*.png` 和 `journal-release.log`。未启动游戏。

## 2026-12-28 · 游戏内导航、退出与乘换案内

06:55（北京时间）已更新并回读官网和游戏联网页的 `navigation.css`、`navigation.js`、`game-entry.js` 和 [12 月 26 日线路图](dist/assets/rail-network-1226.svg)。游戏内隐藏主导航「下载」，折叠时按可见按键量宽。普通浏览器保留下载。仅首页「更多」改为「退出游戏」再「确认退出游戏」，开屏和二次确认时序不变。包内离线页的三份脚本和样式随下版交付，未重发 beta08。梅库线补白边，北库段的五道透明斜切口同时切断白边和色线。种别表底色为 `#faf5e8`。历史图和通讯插图未改。

独立工作区 `tmp/nav-map-1228-0647/` 保留测试结果。Chrome 159 核对 12 个导航入口、首页内嵌和单独线路图、离线及联网菜单、旧宿主与模拟退出，见 `navsize.log` 前九页、`navend.log` 后三页、`menu.log` 及 `full.png`。beta08 同版 MCEF 2.1.6（Chromium 116.0.5845.190）离屏核对 1366×768 和 430×860 的 12 个联网入口及离线首页，3826×2022 加测首页和线路图。按同一缩放容器比对边界。部分页面初始布局有 ResizeObserver 通知延后，最终按键和线路图显示正常。见 `batch-1366x768.log`、`results-*.log` 和 `audit-*.png`。未启动游戏。

## 2026-12-28 · 再点新岛通讯回到 001

06:28（北京时间）已更新 [home-status.js](dist/assets/home-status.js) 和 [journal.js](dist/assets/journal.js)，源站和公网回读一致。下文创刊期规则同样适用于官网和游戏首页再次点击左侧通讯键。此前显示器记住了已打开标记，选服或乘换案内返回后会跳过定位，原页重按也没有触发加载。现移除该标记，同页重按由首页通知合刊重新定位。仍保留手动切期、直达链接与历史返回，2027-01-10 北京时间零点停止优先展示 001。只改联网脚本，已打开的首页需重新加载。

Chrome 159 与 MCEF 2.1.6（Chromium 116）离屏复测通过，覆盖 3826×2022、1366×768 下重按和切回、手动选 002、滚轮及 1920×1080 截止边界。Chrome 另验直达链接。未启动游戏。独立工作区 `tmp/entry-1228-0504/` 的 `origkey-wheel-key-3826-2022.log`、`fixkey-wheel-key-3826-2022.log` 与 `keyfix/` 保留前后结果。Chrome 首轮模拟游戏未跳过开屏，补齐该状态后见 `keyfix/game.log`。

## 2026-12-28 · 通讯初始期、显示器缩放与退出

05:53（北京时间）已发布并回读 [journal.js](dist/assets/journal.js) 和 [journal.css](dist/assets/journal.css)。官网首页、游戏首页和独立合刊首次进入默认定位到 001，至北京时间 2027-01-10 00:00 自动恢复最新一期。截止前即使加刊仍定位到 001。直达链接、历史返回、读者已开始操作和单篇不覆盖。此处取代下方仅官网首屏、限两期的旧约定。

游戏内 Chromium 116 在 3826×2022 窗口给通讯子页 2308px 宽，父页 iframe 的布局宽度为 1233px。新版 Chrome 同处为 1233/1233。嵌入的通讯用两者比值补足缩放，按实际阅读区设高度。校验覆盖 4K、1366×768 及竖窗，含停留 20 秒后滚动、反向、切期及截止时间。仅闲置时滚动正常。独立 MCEF 2.1.6 离屏复测在“通讯 → 选服 → 通讯”后收到 wheel，正文位置仍不变，点击切期有效。06:02 已更新并回读脚本，游戏显示器内由正文消费垂直滚轮并按内页比例换算。保留期签、图片对话框和浏览器默认行为。前面文章加载时保持首期位置，读者操作后停止。三种尺寸复测切页、连续滚动和反向滚动通过，4K 含后台 30 秒及模拟状态刷新。未运行游戏。证据在工作区 `tmp/entry-1228-0504/` 的 `repo-trace-trace-3826-2022.log`、`preview-wheel-trace-3826-2022.log`、`j2/browser28.log` 与 `j2/wheel.json`。

[游戏首页](dist/assets/game-entry.js)和包内副本只在 host.js 声明 `homeQuit` 时把退出放在更多菜单的多人游戏下方。沿用开屏二次确认，宿主只处理当前前台页，进入主页后只接受独立的 `home-quit`。显示器电源键保留选服功能。工作区 `menu.cjs` 离线验证本地、联网、旧宿主、普通浏览器，退出使用模拟接口。联网脚本已于 06:02 回读，beta07 及更早的宿主仍隐藏此按钮。包内宿主见本地提交 `763353e`，发行以公测交付记录为准。

## 2026-12-28 · v3 游戏内复查和发布

公共导航按未缩放宽度判断折叠，窄屏和短屏保留正文滚动。首次嵌入为零尺寸时等有尺寸再计算缩放。通讯在首页显示器内自行滚动，切期保留外层，修饰键点击也不再跳出。第二期的两张图保留图内日期。乘换案内的 12 月 26 日图去掉全图白底和图内日期，保留白色线站与日期选择器。外卖活动恢复全站缩放，标题改用阴影描边，避免旧内核白描边盖字。选服人数见[状态联动](../../版本发布/公测白名单与状态联动-20261226.md)，独立入口见 [Atelier](入口与部署计划.md#atelier)。

MCEF 2.1.6 / Chromium 116 离屏检查了 15 个入口的 6 种尺寸与嵌入组合，含重定向。首页通讯实测滚轮、切期和保留首页，短屏另查键位页。公共文件和 13 个使用缩放片段的页面已在官网回读。包内对应源码已同步，未重新发行。未操作真实游戏、下载备份或提交反馈。工作区 `tmp/entry-1228-0504/` 留有检查脚本、报告和上线摘要。公共修改前的仓库基线为 `87fb28e`，回退按文件比对线上后续改动，不整站覆盖。

## 2026-12-28 · 根首页切换至 v3

北京时间 04:39，官网根目录的 `index.html` 已改为指向同目录 `index-preview.html` 的相对软链接。`v3/index.html` 仍指向 `../index-preview.html`。今后发布 [首页](dist/index.html) 时更新 `index-preview.html`，保留两处链接。旧首页原样存为 `index.old.html`，可在核对现场并获授权后用它原子恢复根首页，不必改动 v3。

源站与公网核对通过，`/`、`/index.html` 和 `/v3/` 返回相同的完整 HTML。旧首页摘要与切换前一致，20 项静态资源和 4 个入口可访问。切换入口时未改脚本。

04:51 已上线[通讯脚本](dist/assets/journal.js)和[样式](dist/assets/journal.css)。网页版 `/`、`/index.html`、`/v3/` 的首页显示器首次打开通讯都定位到创刊号 001，保留下文截止条件。滚动后才显示紧凑刊头，大封面的刊名、投稿按钮和间距不再受文章排序影响，保留各期配图及渐变。手机吸顶栏高度包含上下内边距，切回 002 不再留出 8px 空隙。

独立无头浏览器用线上合刊和本次发布文件验证桌面、手机、切回、锚点、游戏内参数、截止和模拟第三期等场景，独立合刊仍从 002 开始。源站和公网两项文件均与本地一致。回退时只需核对并恢复 `0de09f9` 中这两个文件。

## 2026-12-28 · 乘换案内与通讯头像已上线

[乘换案内](dist/rail-network.html)默认显示 [2026.12.26 主页图](dist/assets/rail-network-1226.svg)，3900 × 3230，左上嵌停站图。原 11 个图版和 `mapdate` 直链保留。第二期文章继续使用分开的主图和停站图。下方 12 月 27 日的「独立图未改」仅指当时的发布。
[发刊脚本](journal/publish.py)为封面和吸顶栏头像生成圆形取景框。[通讯样式](dist/assets/journal.css)将第二期 Astra 头像从左 28%、上 19% 起取边长 46% 的正方形，替代依赖 `object-view-box` 的裁切。原 PNG 不变。改模板后重新生成合刊和两期单篇。
已核对整图、停站图和两期头像的本地排版校样。公网回读 6 个发布文件通过，未在游戏内验收。回退可从 `d646c7f` 恢复 `dist/rail-network.html`、`dist/assets/journal.css` 和 `dist/journal/` 下当时的三个 index.html。新 SVG 独立存放，先核对后续引用。

**2026-12-28 · [下载页主表接入](入口与部署计划.md#自有下载与主表)**。浏览器从同源 `/launcher/packs/latest.json` 读取四项自有下载。维护时参照[发行流程](../../整合包更新流程.md#网页下载与切换)，不要为每个版本改 HTML。Modrinth 继续直达项目页。已在 beta06 上线。PCL 和两款安装器可用，FCL 暂未发布。

首页可用 `?tab=bluemap`、`?tab=rail-network`、`?tab=create-cn-rail-map` 或 `?tab=train-cn-rail-map` 指定初始显示器。省略、留空、无效或指定 `?tab=journal` 时显示「新岛通讯」，通常从最新一期开始。手动切图保留地址栏原样，刷新会重新读取原参数。

反馈页也用 `tab` 选择初始标签：`/v3/feedback/?tab=bug` 打开 Bug 反馈，`?tab=suggestion` 打开功能建议，`?tab=journal` 打开通讯投稿。省略或传入未知值时显示 Bug 反馈。

## 2026-12-27 · Bug 反馈版本栏（本机，未部署）

仅 Bug 页有 130 px 的「整合包版本」。构建时 `scripts/build.ps1` 以最终 versionId 在暂存的 niijima-pack.json 写入 displayVersion（带 v）。行先 1.6.0.fn 起，受信任的表单可通过 feedbackPack 读取当前包的显示版本、登记编号和渠道，沿用 playerName 的来源与父框架限制。有效编号缺省渠道按 master 解释，未登记时不推断渠道。老包或普通浏览器可手填或留空。预填成功后只读，迟到的答复不覆盖输入。

反馈 ZIP 内 feedback.json 仅在有值时增加 displayVersion、pack-id、channel。它们是玩家端提供的排障线索，不用于身份或权限判断。功能建议和通讯投稿不带这些字段。同步网页需一起更新 feedback/index.html 及 assets 下的 feedback.js、feedback-core.js、site.css。beta03 原件和旧行先均不提供自动版本。离线证据见[公测交付](../../版本发布/1.6公测交付-20261226.md)。

## 2026-12-27 新岛通讯前两期（已发布至 v3）

创刊期最初仅在网页版 `/v3/` 首页显示器首次载入通讯时自动滚到 001 封面。正文、书签及独立合刊仍按 002、001 排列。到北京时间 2027 年 1 月 10 日零点，或合刊不再恰好是这两篇时，自动恢复从最新一期开始。届时无需重新部署。规则在 [journal.js](dist/assets/journal.js)，不改文章源文件或发刊顺序。

本次仅更新线上 `/v3/assets/journal.js`。桌面与手机宽度实测封面定位、滚动、书签及投稿入口，独立合刊仍从 002 开始。已核对 1.5 根首页和 v3 首页软链接未变。截止时间和加入第三期的情况已在本地模拟验证。

[《久等了喵》](journal/issues/2026-12-25-nanwan.md)沿用 AshBill 的逐句稿。文中「00：00」是按作者要求保留的写法，成片 49B 开头约十秒及填时刻表仍用了手录。

两期已按 AshBill 授权发布。[/v3/](https://mc1.ashbill.com:25572/v3/) 的显示器引用[通讯合刊](https://mc1.ashbill.com:25572/v3/journal/)，按第 002、001 期排列。单篇链接为 [001](https://mc1.ashbill.com:25572/v3/journal/2026-12-25-nanwan/) 和 [002](https://mc1.ashbill.com:25572/v3/journal/2026-12-26-railway/)。旧站入口、v3 首页软链接、乘换案内独立图及收件配置未改。

大图版在署名后紧接期号、副标题、封面和头像四行，空一行后写正文。配图放在 [dist/assets/journal/001/](dist/assets/journal/001/)，沿用网站字体。按下文人工发刊流程运行 `python journal/publish.py`，会同时更新首页显示器和独立页。旧稿不加这四行仍按普通版排版。

大封面在作者名下显示文件名中的发布日期，创刊号为 2026.12.25，第二期为 2026.12.26。吸顶栏不重复显示日期。

开头、结尾和署名默认按普通段落排版。只有当篇特意指定时才在头像后的元数据里逐行选填样式。「开篇：高亮」给首段手动加粗的文字加黄底。「结尾：落款」让末段单独的斜体署名靠右，并在它前面单独加粗的一段上方加分隔线、放大该段字号。

### 新岛通讯配图模板

2026-12-27 起，带封面的新稿默认沿用创刊号的逐行环绕，原有的 `插图：环绕` 可以省略。宽屏普通插图占正文宽度的 45%，与所选行开头对齐。原稿换段仍留段距，文字到图底下一行便恢复全宽。手机上环绕图改为单栏。其他特殊排版逐篇讨论。

| 排法 | Markdown 写法 |
| --- | --- |
| 默认环绕 | 将 `![街景](/v3/assets/journal/001/street.jpg)` 单独写在目标段落前。第一张靠右，之后左右交替。 |
| 指定左或右 | 用 `![街景](/v3/assets/journal/001/street.jpg "左")` 或 `"右"`。在段内用时，把标记放到目标行行首，后面紧接该行文字。 |
| 双图横排居中 | 同一段只放两张图，每张写一行，中间不空行，整组独占一段。 |
| 大图居中 | 将 `![街景](/v3/assets/journal/001/street.jpg "居中")` 单独成段。 |

位置标记不会显示给读者。正文默认静态排版。以 YYYY.MM.DD 为替代文字的居中大图会生成日期图注。日期图各自独占一段，普通双图不触发日期切换。

大图版的刊名和投稿入口由 `dist/assets/journal.js` 从当篇封面复用到吸顶栏。切篇沿用自然滚动，停用自动滚动和拉伸封面。桌面端下一期封面顶行与吸顶栏等高，窄屏保留两行。

第二期[《铁道更新报告》](journal/issues/2026-12-26-railway.md)署名 6.3 Astra。封面是从本期线路图抽出的无字线路，头像沿用视频的格子衫立绘，来源和许可见 [NOTICE](dist/assets/journal/002/NOTICE.txt) 和 [LICENSE](dist/assets/journal/002/LICENSE)。正文用「地元爱」号，停站图刻意保留「寂寞爱号」。文章插图依次使用 `1111.png`、`1226.svg` 两幅全图，另列 `1226-stops.svg` 停站图。旧稿的 `1226.png`、`cover.svg`、`mishima.svg` 均未发布。

书签采用 D 版。点击只换正文并标记当前篇，指针仍在书签上时保持原位，移开后延迟 500 毫秒按余弦曲线回中，首尾夹紧。到头时停掉该方向的边缘提示。切篇不牵引正文滚动，下一篇接近时让上一篇的小横幅提前退场。百篇试样仅留在独立工作区 tmp/nt-preview-001/journal/mock/，不随站点发出。用本地无界面 Chromium 核对了官网内嵌、独立阅读、窄屏、日期切换、拖动与关闭、左键悬停和两期跳转。

### 第二期发布数据与验收（2026-12-27）

定稿依据 12 月 26 日 17:15:45 的主服铁路存档，按时刻表和站台匹配选车。11 月版收录 45 列，12 月版 53 列，共同 40 列，三岛为 14 列与 24 列。12 月 26 日六份取样用于核对运行情况。整理依据在独立工作区 `tmp/nt-1226-recheck/compare-final/`，梅库线全长 29,200 格，文章分图与测距数据见 `tmp/nt-1226-recheck/issue-002/`。下方 49 列稿是早期样稿。

本次仅部署 21 个文件，清单与检验记录在独立工作区 `tmp/nt-release-1227/`。远端逐件校验通过。上一版 `dist/journal/index.html` 与 `dist/assets/journal.css` 可从 `1b7924bc1715e7b9545c1fb988cbd71e8851d9d9` 取回，另 19 项均为新增。回退前先核对后续发布情况。内网经正式域名 HTTPS 验证首页、合刊、两期单篇、桌面与窄屏投稿跳转及表单校验。测试提交在本机拦截，未实际投递。首页 iframe 会缩放，自动化点击按 iframe 的实际显示尺寸换算。

### 第二期早期试稿数据（2026-12-26，仅留档）

- 沿用[11 月 11 日制图记录](../../服务端/Navigator运营线路图综合分析-20261111.md)的 v15 底图。主服北京时间 05:45:45、05:50:45、05:55:45 各读取同一次保存的 Create 轨道和 Navigator 两份 NBT，每次复读比对并完整解析。只在本地保留原始数据与校验值，勿将存档、账户或连接信息放入 dist。未替换乘换案内的独立地图。
- 本机独立工作目录下的 新岛通讯/002-铁道数据/ 保存 a、b、c 三组文件与各自 meta.json。以工作目录为当前路径，依次用 Python 3.12 运行该目录的 review.py b、review.py c、facts.py、build.py、assets.py（最后一个参数传本站 dist/assets/journal/002 目录），沿用 crn-analysis-20261111/ 的 v15 程序和数据。绘图用 Pillow 和 Noto Sans SC。build.py 中的布局和附表按本期校对，不可直接套到下一期。综合铁道图-1226 下存有 PNG、SVG、主图来源清单，7 列附表在同级上层的 supplement.json。验证站名标签避让、主附表列车并集、两期列车 ID 和对应时刻表目标的发车更新，详见 valid.json 和 departure-changes.json。
- 末次快照共 157 个列车实体。核对司机、时刻表、暂停、完成、脱轨、所属轨道图、目的站及在途导航，要求速度非零或区间用时变化，排除航空线。49 列均有对应站发车时间更新，42 列入主图、7 列无明确线路标记按车名附列。主图保留旧有按车名归组，LNER A2 亦为车名。11 月与本期共有 37 列，原始停站序列全部相同。两期分别独有 8、12 列。三岛按时刻表含三岛站名的列车去重，含 NM1，11 列重合、3 列本次未见、10 列本次才见。样本时段不同，不能由此断言开通、停运、班次或客流。小林等同名站在主图按名称归并，不能推断站内可换乘。

已在本机验证首页内嵌、独立页、桌面及手机端下载跳转、空刊和多期归档。未验证线上环境。

## 2026-12-24 默认键位（C21）

[线上键位页](https://mc1.ashbill.com:25572/v3/keys/)在「更多」中紧跟 nsy。窄屏折叠的反馈、备份排在其后。见[桌面定稿](design/20261224-keys/desktop.png)和[手机定稿](design/20261224-keys/mobile.png)。

- [内部键位规划](../../玩法与配置/键位规划.html)与[公开页](dist/keys/index.html)共用 [bindings.js](dist/keys/bindings.js)。改动键位时在这一处更新场景、分组和按键，再核对 [i18n.js](dist/keys/i18n.js) 的英日译文。内部页直接打开时需保持相对目录结构。网页只展示默认操作，不改游戏配置。
- 2026-12-24 语言修订（C81）。默认键位和远程启动沿用页面声明的简体中文，不根据浏览器语言切换。键位页保留显式的 `?lang=en`、`?lang=ja` 预览。先前的三语检查未覆盖英文标题在部分宽度下换行和按钮文字贴边，英文排版与全站统一切换留待后续处理。
- 内部保留乘坐汽车和驾驶汽车。公开页用继承乘客操作的驾驶场景显示「汽车」，在驾驶专用操作前注明适用条件，旧乘车链接自动对应新场景。16 个场景不分组。米白表示有绑定，灰色表示无绑定。悬停预览，单击固定，点空白或按 Esc 取消。手机可横滑主键区，导航键、小键盘和鼠标另排一行。
- 首次发布包括 `dist/keys/` 下五个文件、`dist/_includes/header.html` 和 `dist/assets/navigation.js`。本机 Chromium 验证 320 至 1920 像素宽度、触摸与悬停、64 种场景和修饰键组合的 747 个可选位置及中英日排版。线上通过 HTTPS 核对 v3 首页与键位页导航顺序、页面内容和静态文件。该检查仅覆盖网页。

## 2026-12-23 美团外卖双倍报酬活动

活动页位于 [dist/events/delivery-v1.6/](dist/events/delivery-v1.6/)。[桌面定稿](design/20261223-delivery/desktop.jpeg)与[手机定稿](design/20261223-delivery/mobile.jpeg)采用红白格封签和中文指令。页面使用公共导航、页脚、字体及橙色胶带。插画为本次活动生成的配送服造型。手机端导航按官网实际可用空间折叠。

首页在反馈之后显示外卖入口。[活动索引](dist/events/index.json)提供 442 × 162 的 JPG，首页模板另提供 884 × 324 的同构图版本。游戏内从首页进入时保留 `in_game=1`。固定入口 `/v3/events/` 仍由 `dist/config/activity.json` 指向反馈。

2026-12-23 已单独发布 `dist/assets/home.js`。官网和游戏内联网首页每次加载都用 `cache: "no-cache"` 校验活动索引，不轮询。已打开的页面需重新加载。旧版可能直接沿用只有反馈的列表。本机 Chrome 用旧缓存验证了更新后显示两项、未变化时返回 304，以及游戏内链接保留 `in_game=1`。正式站 HTTPS 回读脚本一致，未进游戏复测。

更新时先放置活动目录及首页模板，再更新活动索引。检查 `/v3/` 和 `/v3/events/delivery-v1.6/`，确认反馈入口仍可用，并在游戏内另验新接订单的结算倍率。下架时先从索引移除 `delivery-v1.6`，再撤下首页对应模板和活动目录。网页不控制游戏倍率。

## 2026-12-23 Atelier

「更多」里的 [Atelier](https://mc1.ashbill.com:25572/v3/atelier/) 是独立部署的 MLTD 模型查看器。[前端源码、自适应布局入口与本地预览](atelier/README.md)放在 `atelier/`。发布 `dist/` 时保留服务器上的 `atelier` 符号链接。见 [NAS 目录、源码恢复与回滚](入口与部署计划.md#atelier)。

## 2026-12-22 官网与收件箱

新版静态文件已发布到 `/v3/`，旧站未加入口。反馈和投稿分别映射到 Copyparty 的 `/niijima/feedback-inbox/`、`/niijima/journal-inbox/`，网页仍通过 `/feedback-upload/`、`/journal-upload/` 收件。见[部署和回滚记录](入口与部署计划.md#2026-12-22-v3-与收件箱迁移)。

## 2026-11-28 进入游戏的三色磨砂玻璃

v3 首页与包内 base 使用相同的玻璃图层。主服橙色和测试服浅绿透出 15%–39% 的底图，左下深绿透出 10%–26%。细高光在色块内侧，节点和按钮单独绘制。

更换地图时，从 `dist/assets/game-entry-map.jpg` 居中裁出宽屏 983×690 和窄屏 710×830 两张底图。当前素材使用 Sharp 的 cover 缩放，随后应用 3.4 像素高斯模糊、0.82 饱和度，以质量 88 导出为 `game-entry-glass-wide.jpg` 与 `game-entry-glass-tall.jpg`。离线冻结脚本 `scripts/build-game-menu.py` 会随页面收录两张图。

## 2026-11-19 通讯、投稿与轨道实况（本地实现）

主服「轨道实况」已选定[三岛全景](design/20261119-mishima/track-map.png)。主服分发配置 `server/create-cn/config/create-track-map.json` 的 `map_view` 采用主世界、中心 X 73 / Z −1221、Zoom 1。参考图的显示器为 1145 × 814，约覆盖 X −213 至 360、Z −1425 至 −1018。网页读取模组的默认视角。

2026-11-19 主服视角已上线。写入前两次通过主服 `list` 确认 0/20 人，随后执行 `ctm reload`。从服务器经正式 HTTPS 入口核对 `/create-cn-rail-map/api/config.json` 已返回上述三岛参数。旧配置备份在主机 `~/.local/state/minecraft-backup/track-map/create-cn-before-mishima-20261119T122628187548Z.json`。

网页主页左键顺序为新岛通讯、乘换案内、三维地图、轨道实况。轨道实况左键只有一盏灯，跟随右上角菜单选中的服务器。切到其他画面时，灯立即恢复反映主服状态，再进入也打开主服。乘换案内切出后，再进入会打开默认版本并恢复初始视角。带服务器或线路图日期的直链只指定首次进入时的画面，刷新后重新读取。右上角菜单沿用乘换案内日期菜单的样式。游戏内主页仍先显示进服画面，返回进服画面同样视为切出。

旧切换案（仅存档）：左键原拟放上下两盏相邻的小灯，各略小于普通灯。初次点亮上灯，再按左键切到下灯。沿用红灯及红闪规则，按钮上不解释双灯含义。

通讯首页为 `/v3/journal/`。主页显示器引用同一页，点刊名可打开独立页。最新一期展开全文，往期和每篇文章均有独立链接。还没有刊物时仅展示刊名和投稿入口。

**收稿**。通讯页的「投稿」直达 `/v3/feedback/?tab=journal`。字段为署名、标题、正文（至少 100 个非空白字符）和至少一张配图。沿用附件合计 10 MiB、最终 ZIP 11 MiB。投稿 ZIP 中的 `journal.json` 保存署名、正文和原始文件名，配图放在 `attachments/`。部署时将两个现有反馈配置样例中新加的投稿段并入对应服务，准备 NAS 目录 `/synology/MCShare/niijima/journal-inbox`，并按既有反馈收件流程检查匿名只写及大小限制。网页提交到同源 `/journal-upload/?j=`，收件服务与公开站点分开。

<a id="journal-byline"></a>

**编辑部署名**（2026-12-22）。AshBill 和 astra 协作完成的 AshBill 个人文章署名 **AshBill**，保留作者自己的口吻。也可以由 astra 独立选题、取材、撰写和编排，以自己的视角写，署名 **astra**。两种稿件沿用同一套审阅和发刊流程。

**人工发刊**。编辑从 NAS 取稿，审阅、校对、排版后将定稿保存为 `journal/issues/YYYY-MM-DD-slug.md`。首行为 `# 标题`，次行为 `署名：作者`，其后空一行写 Markdown 正文。图片使用已发布的同站绝对路径，原始投稿保持私有。安装 `journal/requirements.txt` 中的编辑端依赖后，在本目录执行 `python journal/publish.py`，将生成的 `dist/journal/`、定稿和配图一并保存，按网站原流程部署。文件名按日期倒序，同日多篇可在日期后加两位顺序号。撤稿时同时移除该期已生成的独立目录和线上副本。收件不会触发发刊。

**评论区（规划，2026-12-22）**。《新岛通讯》的文章可以开设评论区。评论和投稿一样，提交后先进入后台，仅供编辑审核。编辑审核通过后，评论才会在对应文章下公开显示。

## 2026-11-11 乘换案内接入

首页链接 `?tab=rail-network&mapdate=2026-11-14` 直接显示 11.14 规划图；独立页 `/v3/rail-network.html?mapdate=2026-11-14` 同样有效。无日期、空值或未知版本默认显示 11.11。手动选择日期保留地址栏原样。2025-10-13 同日两版分别用 `2025-10-13` 和 `2025-10-13-plan`；2024 年两版用 `2024-end` 和 `2024-early-plan`。

2026-11-14 已上线日期倒序菜单，首项为 11.14 规划图，默认显示 11.11。所有版本的背景网格随承载图片的 `.sheet` 一起缩放和平移。已在本地 Chromium 用横图、竖图和模拟历史 PNG 核对初始、偏心缩放和拖动共九个画面的格线位置，并从公网核对 CSS、脚本及默认项。

2026-11-14：乘换案内切换日期时，地图区域复用控制台样式显示「地图加载中。。。」；日期菜单可继续操作，仅在当前版本图片解码完成后显示地图。现行图中小林旁原标「未命名」的站点更新为「刻岩」，同步更新图内字体。

状态更新：页面现用 v15 同源 SVG，移除画布白底及内嵌日期，沿用右上角独立日期。灰底黑色细方格覆盖整个视口。以下 PNG 为此前版本。MSPT 刻度纸加入轻微斑驳及边缘泛黄。

后续调色将网格改为浅灰底配稍深的灰色细线，间距 44px。表纸的浅黄旧痕集中在左下角，向刻度区逐渐淡出。 方格以图心为锚，随线路图按同一倍率缩放。网页 SVG 将御殿场线「茉莉町—双峰」整段绘在两条横线之上，替代 v15 的矩形裁剪补绘，以消除放大后的接缝。

乘换案内按钮沿用地图 iframe 切换，加载 `rail-network.html`。网页图片 `assets/rail-network-v15.png` 来自原 v15 绘图脚本，省略绘制日期的一行，尺寸仍为 3600 × 2960。绘图日期 2026.11.11 来自原图，更新地图时同步修改页面 time 元素。全图居中补白，以初始适配大小为 100%，滚轮在光标处缩放至 500%，放大后可拖动。已在内置浏览器从首页按钮验证缩放、平移及缩回全图。

## 2026-11-11 仪表与计数器的响应式尺寸

刻度圆弧与指针转轴共用 SVG 坐标 (158, 218)。两个计数窗各留六个段位，按窗口尺寸等比缩放；仪表底板跟随所在列宽，由内容决定高度。五块面板共用上下螺钉留边，紧凑桌面布局缩小螺钉及其留边。此状态取代下节的计数器专用尺寸。内置浏览器核对六组尺寸，桌面右面板与侧栏右缘齐平，390px 移动布局与网格右缘齐平。

## 2026-11-11 数码管面板四角净空

上节只修绘制层级，未解决实际几何相交。最新：数码管面板上下预留26px，最低180px高；两组显示分配剩余高度，数字窗最低32px。隐藏侧孔板不再强制40px最小高度；桌面高度预算280→340px，低矮超宽屏收窄居中。最紧凑的桌面铭牌缩字、单行，避免换行侵入净空。

按实际包围盒核对四枚螺钉与两铭牌、两数字窗：1100×720、2560×600及390px移动布局均0处相交；两个桌面尺寸均无页面滚动。仅移动布局保留正常纵向滚动。截图industrial-web-20261111/fastener-clearance-final.jpg。未提交。


## 2026-11-11 面板螺钉层级修正

紧凑桌面下螺钉因transform/filter建立层叠上下文，压在未定位的数码管外框上。现panel及map-section使用isolation:isolate，fastener使用z-index:-1：保留在面板背景之上、内容之下；装饰与控件相交时由控件遮住，不反向遮挡。未改变面板尺寸和已确认响应式比例。

IAB 1100×720检查与截图相近的158px宽数码管面板，螺钉已处于铭牌、窗口后方，页面无横纵向溢出；恢复默认预览。截图独立目录industrial-web-20261111/fastener-layer-fixed.jpg。用户要求等待乘换案内接入后一起提交，本轮未commit。


## 2026-11-11 采用萌娘百科矢量字形

最新状态：第二次imagegen仍复制像素块，未采用。随后找到Wikimedia Commons的Moegirlpedia favicon.svg（来源萌娘共享大萌字.svg）；用户查看原SVG后明确要求提取中间绿色主体并改黑。现icons/moegirl.svg仅保留最上层绿色字形path，fill改为#000，移除外围黑白轮廓；原字形路径与viewBox保留。底栏引用新SVG，与原QQ、B站SVG一致。前述ICO锐化及生成方案均为历史，现已替代。

来源：https://commons.wikimedia.org/wiki/File:Moegirlpedia_favicon.svg ，下载：https://upload.wikimedia.org/wikipedia/commons/e/ec/Moegirlpedia_favicon.svg 。署名萌娘百科，页面标示PD-textlogo，商标权利保留。原文件及提取脚本在仓库外industrial-web-20261111/moegirl-upstream.svg、extract-moegirl.cjs。

验证：本地渲染确认仅黑色主体、无外围描边；IAB确认底栏加载moegirl.svg。未提交部署。


## 2026-11-11 生成萌图标方案撤回

用户要求原图标包括原字体完全保留，只锐化。此前用imagegen输入原萌ICO与QQ/B站SVG参考，要求重建清晰笔画，输出改变了字形；用户明确拒绝，已撤回moegirl-gen-v1.png引用，恢复原ICO轻微锐化的moegirl-sharp.png。QQ/B站仍原SVG。生成版不能作为已选定素材使用。原16px素材存在细节上限，不应以重设计替代锐化。

生成尝试采用内置imagegen，原图保留.codex/generated_images/01a09b23-92c8-76a2-a672-9a47b28f436a/exec-1162adb2-0805-43d4-90bd-2d6f2fc629ba.png；提示要求“Reconstruct only original 萌 emblem, solid black, match QQ/Bilibili sharpness, preserve structure, transparent background”，其中重建笔画导致偏离用户所需。已停止此路线。未提交部署。


## 2026-11-11 恢复原图标和窄屏字号

最新状态：用户取消三图标二值化；QQ和B站恢复最初SVG，萌基于原ICO生成18px moegirl-sharp.png，仅对透明度边缘作轻微锐化、保留抗锯齿与原轮廓，首页仍显示黑色；image-rendering恢复auto。此前手绘、二值化及pixel PNG引用记录均过时。转换脚本为仓库外industrial-web-20261111/restore-smooth-icons.ps1。

最窄两列按钮原被10px上限限制，现提高至18px；保留可用空间测量，放不下才缩小，继续禁止换行。390px实际四键均18px单行，无文字溢出。已在IAB核对原SVG与萌锐化资源加载，恢复桌面预览。未提交部署。


## 2026-11-11 图标轮廓纠正

状态更新：上一节手工重新设计三图标属于误解，已废弃。用户要求保留原轮廓，仅转二值位图。现qq-pixel.png、bilibili-pixel.png由原SVG经resvg栅格化为18px后按alpha>=128二值化；moegirl-pixel.png来自原16px ICO按最近邻映射到18px并同样二值化。像素只含纯黑和完全透明，无手工补笔或改变设计。既有响应式布局改动保留。转换脚本及工具位于仓库外industrial-web-20261111/restore-original-icons.cjs、binarize-original-icons.ps1和icon-tools。

IAB复核页面已加载原轮廓版本；不再采用上一节compact-controls.cjs中的手工网格，不能用该旧脚本覆盖现素材。仅本地预览，未提交部署。


## 2026-11-11 二值图标及窄屏控件修正

状态更新：底栏三图标重绘为18×18像素PNG（qq-pixel、bilibili-pixel、moegirl-pixel），只有不透明纯黑和完全透明像素，CSS pixelated；旧SVG/ICO留作来源。替代上节萌16px滤镜方案。像素网格和PNG生成脚本保存在仓库外industrial-web-20261111/compact-controls.cjs。

侧面圆孔板按可用高度计算行数，少于两排时visibility:hidden并清空SVG，保留布局空间避免隐藏后重新分配高度造成反复显隐；空间充足恢复。显示器横向百叶不受此门槛影响。

640px及以下导航不再收成菜单，保留下载和更多；反馈、备份按原顺序移入更多的前两项，其后为原有项目。放宽恢复原位置，使用同一链接节点。按钮文字禁止换行，ResizeObserver按LED右边缘加8px至按钮右内缘10px的空间测量并缩小字号，不放大超过原字号。

验证：IAB 620px四列、390px两列按钮均单行且无横向溢出；打开更多检查反馈、备份及原项目顺序，恢复桌面后链接归位；默认视口原一排圆孔板消失。JS语法/diff检查通过。截图industrial-web-20261111/compact-controls-preview.jpg。未提交或部署。

## 2026-11-11 底栏萌图标清晰度

状态更新：QQ/B站为SVG，萌娘百科图标仅16×16 ICO。此前18px放大及brightness(.35)造成柔化和偏灰；首页改为16px原尺寸、brightness(0)纯黑，保留原图案和透明边缘。替代此前压暗方案。IAB已核对实际尺寸及底栏截图；素材仍是低分辨率位图，不宣称具有SVG的任意缩放清晰度。截图独立目录industrial-web-20261111/footer-icons-fixed.jpg。未提交或部署。


## 2026-11-11 超宽屏居中与圆孔缺陷增强

状态更新：宽度超过900px的桌面控制台宽度同时受视口高度限制，max-width取2560px与(100svh - 280px) × 2.4的较小值；侧栏各15%，间距和内部字号随容器调整，空间不足时整组居中、两侧保留背景。保留完整内容，不以隐藏溢出裁剪页面；手机布局沿用原规则。替代此前只随屏幕宽度增长、侧栏堆叠可能撑高页面的布局。

用户选定约每10孔一处明显缺陷。旧约1/97的微小划痕方案已过时：改为每行每10孔一处、逐行错位的缺口及不规则孔沿，并描绘浅色掉漆露金属边；其余圆孔保持规整。默认视口当前每侧12孔，其中1处缺陷。孔数仍随空间变化。

验证：IAB在3440×1440、2560×1080、3440×720、2560×600均无页面横纵向溢出；恢复默认2396×1142后复核缺陷孔实际出现。极矮桌面下长按钮名称可能换行。JS语法与diff格式检查通过。截图独立目录industrial-web-20261111/desktop-fit-defects-preview.jpg。仅本地预览，未提交或部署。

## 2026-11-11 横向百叶采用与刻字可读性修正

用户选定显示器参考C横向百叶，已改为三道横向开口，随宽度调整分段竖肋数量；桌面约四段，手机一段。沿用ResizeObserver确定性绘制，金属唇边与暗部在SVG中完成，孔带高度34px；未把整张生成参考当作可拉伸图片铺上。侧面疏圆孔板保持。

用户指出金属刻字过细过浅，已将字重500→600、颜色#393b35→#22251f，并减弱亮边，保留刻印感但优先识读。替代上一节500字重记录。

验证：JS/diff检查通过；IAB宽屏和390px手机实看，手机宽度/scrollWidth375/375，三道百叶完整显示。截图独立目录industrial-web-20261111/louvers-readable-preview.jpg。未提交或部署。

## 2026-11-11 金属按钮定稿与散热孔分区

状态更新：用户选定拉丝金属，结束左键材质比较；四键统一button-sand-v4.jpg，文字深灰#393b35、字重500，0.6px微弱亮边模拟激光刻印，不烘焙文字，保留字号、按钮行为与灯位置。此前三种机器键帽和其他材质均为历史候选，不再引用。

用户确认侧面板用圆孔板但不要太密，显示器另出参考。侧面孔阵步距12→18px、半径约3.2px，独立金属底板保留；当前宽屏每侧26孔。显示器槽阵保持原样，尚未套用新参考。

显示器专用参考A直肋格栅、B单排圆头冲孔、C横向百叶，均嵌入深橄榄色下边框；仅生成示意，用户待选。内置imagegen原图路径在本机.codex/generated_images/01a09b23-92c8-76a2-a672-9a47b28f436a，A exec-80b313ba-712d-42c5-86d0-81d0f067bda4.png，B exec-995d2365-615a-480f-9fbc-d97ed22ecb83.png，C exec-fdeb71e4-8645-47ea-8112-f1eb6b531668.png。共通提示：bottom bezel of1980s industrial railway monitor,sliver of glass at top,long low14:1 vent integrated flush,dark olive-charcoal textured casing,slotted screws,front orthographic3:1,no text/neon/separate beige plate；结构分别vertical ribs/round-ended slots/horizontal louvers.

验证：JS语法与diff格式通过，IAB实际检查四键均使用同一纹理与字色字重；孔阵计数26/26，未改几何布局。截图独立目录industrial-web-20261111/metal-selected-preview.jpg。未提交、未部署。

## 2026-11-11 机器按钮、内屏比例与散热参考（当前预览）

状态更新：用户允许调整外按钮比例，以内屏221:81加边框和内衬计算外尺寸，替代上节固定外比例及三种fit对比。已移除临时fit-preview，恢复一条真实活动和三个空屏；厚边框、玻璃与1.045倍hover保留。左右键采用同样的内尺寸占位，桌面八键均290×118.953，内屏270×98.953；手机内屏157.5×57.719，保持原图比例，完整显示无额外留边。

下载按钮默认黄绿交替，0.666667秒一周期（1.5Hz），hover暂停并保持黄色；其他导航键默认绿、hover黄。prefers-reduced-motion时不闪烁。背景花纹900px（上一版540），每条凸纹长宽均放大约1.67倍。侧面孔区增加独立平滑金属板底，暂保留程序孔阵。

左前三键换为生成的机器按钮面：米黄凹面细纹、灰绿侧边防滑筋、棕黑电木；第四键保留拉丝金属button-sand-v4.jpg。新资源button-{ivory,sage,graphite}-v5.jpg，884×295；原图保留本机.codex/generated_images/01a09b23-92c8-76a2-a672-9a47b28f436a：exec-198c2f30-8f79-4782-88e2-f27244bf30e5.png、exec-45013a3f-5871-4b0a-a905-ca9e0cbfd99a.png、exec-9ef95cae-6deb-4d09-a1fb-6b81aefdb577.png。共同prompt：full-bleed real machine pushbutton cap,1980s railway desk, orthographic3:1, no text/lights/panel, tactile details at280x100；三款分别ivory thermoset shallow dish/molded stipple/polished finger wear，sage ABS/vertical grip ribs on outer strips/pebbled face，brown charcoal Bakelite/fine fibers/semi-gloss dish/chamfer.

散热参考另生成三款，尚未选定或应用为孔阵：横向冲压百叶exec-3248ad6d-0aa4-4cca-b2dd-e43893ad171c.png、圆孔网板exec-aefe4355-16c1-4681-8b99-5b0e33bbea91.png、双排长槽exec-8d7573dc-f49d-4dd9-8455-e8fa2cf9300c.png，路径同上。prompt：removable beige1980s railway console grille, slotted screws, realistic recesses/filter mesh, frontal3:1, no text/rust/scifi；三款分别horizontal stamped louvers,round perforations,two rows vertical rounded slots。已向用户澄清这批主要是侧面板参考；显示器下沿需单独低矮横带结构。选项框待决定两处结构，不能视为已选定。

验证：JS语法/diff格式通过；内置浏览器宽屏与390px手机检查，根宽/scrollWidth均375px；hover实测animation:none及黄色，默认周期0.666667s。截图独立目录industrial-web-20261111/machine-buttons-v5-preview.jpg。仅本地预览，未提交或部署。前节历史保留，以本节替代比例、材质和导航灯色结论。

## 2026-11-11 厚屏幕恢复与第四轮材质（当前预览）

状态更新：上一节的薄叠加边框和四种hover比较已过时。按用户要求恢复5px厚边框、5px内衬和玻璃罩（手机3px/2px）；外按钮仍221:81。用户选定第三种轻微放大，所有活动屏幕hover为图片1.045倍，裁剪局限在内屏，边框不动。用户随后要求比较三种fitting；当前data-fit-preview=true临时将同一C3活动图放前三格，依次cover（等比裁切）、contain（完整留黑边）、fill（拉伸），第四格关闭；不是三个真实活动。尚未决定最终填充策略。

新左键材质从上至下：象牙白横向防滑筋、灰绿锤纹漆、深灰电木颗粒、砂灰拉丝金属；文件button-{ivory,sage,graphite,sand}-v4.jpg。内置imagegen生成，导出884×295 JPEG；原图保留本机.codex/generated_images/01a09b23-92c8-76a2-a672-9a47b28f436a，顺序exec-7ff3409e-35e3-4f3d-a3d1-05fa2e051800.png、exec-b7c0ca4a-b542-49ed-9144-89163123ef6d.png、exec-4a0474ce-0ecd-408c-9aa5-511fb3a767a6.png、exec-229a34d2-4040-4c5b-9187-9e0e162f722c.png。提示共通：wide3:1 full-bleed material only, texture noticeable at280×100, no text/lamps/frame/objects, orthographic neutral light, no cloudy gradients/rust；分别raised horizontal grip ribs、hammered enamel distinct dimples、mineral-speckled phenolic stipple、horizontal brushed coated metal machining lines。材质仍为候选，未确定统一方案。

背景花纹420→540px并提高可见度。侧面孔阵随剩余高度伸展36–180px，SVG绝对定位避免反向撑高布局；宽屏实测60px，窄屏保持隐藏。显示器孔带32%→62%，26px高，槽6×14px，增加嵌入框和金属亮边。侧边底部增加无文字、无交互的小检修盖板及螺钉。仪表增强纸纹、内缘与固定螺钉，刻度几何不变。顶部绿色按钮hover变琥珀色，下载键反向变绿；只改按钮帽色，保留金属框。

验证：IAB宽屏2396×1142、390px手机实看；手机clientWidth/scrollWidth均375，无横向溢出。活动hover实测matrix(1.045,0,0,1.045,0,0)；三种fit已呈现。检查中误滚动地图，已重新加载恢复初始视野。观察：灰绿锤纹更符合机柜质感，深灰材质略像石材；手机TPS字仍受显示尺寸限制。截图：独立工作目录industrial-web-20261111/texture-v4-preview.jpg。未部署、未提交。

## 2026-11-11 四格控制与悬停比较（当前预览）

左右各四格。左侧顺序主服地图、乘换案内、主服铁道图、创造服铁道图；用户确认乘换案内暂占位，aria-disabled=true，无跳转。右侧用户确认临时复制同一反馈图用于四种hover比较；index.html的data-hover-preview=true启用，非新增四个真实活动，选定效果后另按用户选择恢复。home.js正常空位补齐数为4。四种效果从上至下：图片提亮、玻璃扫光、轻微放大、扫描线；减少动态偏好下关闭动画。

比例根因：之前外按钮221:81，但活动键又扣5px边框及5px内边距，内部比例变大，contain图片出现黑边。本轮保留外尺寸221:81，活动图片占满同一比例，边框改成3px叠加层，不再挤占尺寸。宽屏实测左右8键和4张图均290×106.289，约2.728:1。手机两列排列，利用新增宽度将左键字号增到12px。右上缩为66×40（窄屏62×36），移除更多三角。

左上铭牌hover高光；右上按钮hover改色；左键只有未选中悬停亮黄灯，当前绿灯与整键背景不变。底栏既有hover保留，萌娘百科图标以CSS改为黑白，未替换品牌图。查询到其他萌娘百科字标（https://commons.wikimedia.org/wiki/File:Moegirlpedia_logo_en.svg），这轮保留既有18px站点图标。

背景新建淡米灰花纹钢板console-tread.jpg，只用于主背景，不把所有小面板都铺成地板纹；左键四种新材质依次button-ivory-v3.jpg、button-sage-v3.jpg、button-graphite-v3.jpg、button-sand-v3.jpg。深灰键用浅色字。内置imagegen生成，原图保留于本机.codex/generated_images/01a09b23-92c8-76a2-a672-9a47b28f436a：钢板exec-bd93fb27-1364-419a-993d-656e0eb77209.png；象牙白exec-f24e16fb-6a07-4de1-b798-51397eae7755.png；灰绿exec-7fe5e698-89c2-4865-813d-845d8a56ba56.png；石墨灰exec-eb385d8d-be86-401c-bf86-61bc1f4253bf.png；砂灰exec-d02745c6-cefd-4a4f-b2b9-378e61c0e8f5.png。共同提示：maintained railway signal control panel, material only, no text/objects/lamps/border, understated, no rust/large stains。钢板：seamless alternating diagonal raised lentil diamond tread, painted warm beige, shallow relief, low contrast；四键分别cool ivory molded plastic/fine silk matte，pale sage thermoset/satin eggshell，medium graphite phenolic/fine scratches，sand-gray powder-coated metal/worn satin center。网页导出768px钢板与884px宽按钮JPG，原图不入库。旧材质比较由本节替代，旧记录和资源保留。

TPS用户确认标20/16/14/12/10，每1短线每2长线（18仅长线）；按1000/TPS定位，字号8.5增至13，TPS放到20左边。保留同心几何，轻微调整相邻标签横向间距避免碰撞，纸纹稍加强。显示器孔槽增加凹部金属渐变及下沿亮边。两块数码管显示123/12345，保持八位相同机型，前导槽全部熄灭。

验证：内置浏览器宽屏/390px检查、四种hover触发、导航变色、黄灯与选中绿灯规则；手机clientWidth/scrollWidth均375px。JS语法及diff格式检查通过。截图独立工作目录industrial-web-20261111/four-controls-preview.jpg。观察：放大更像普通网页卡片，扫描线更抢眼，建议优先品鉴提亮和玻璃扫光；未替用户选定。未提交、未部署。

## 2026-11-11 仪表与设备材质细化（当前状态）

MSPT 标签25单位加粗、x=158居中，印在指针后；主刻度20单位，保留既有同心刻度和示意35MSPT。加细纸纹、轻微边缘暗部、玻璃反光、收尖指针与轴帽阴影，减薄表框。旧x=179偏右标签由本节替代。仍未接真实API。数码管亮段增加柔和红光，暗段改为近黑凹槽细边，数值仍为00000123/00012345。

散热区域取消重复背景图；home.js共用ResizeObserver按容器宽高向下取整计算完整行列，剩余空间居中。圆孔与显示器短槽共用布局，稳定坐标hash提供细微偏差及约1/97轻微缺口，不用随机刷新或轮询。宽屏两侧各69孔、显示器47槽；390px窄屏显示器9槽，两侧沿用既有隐藏规则。装饰SVG不承载交互或文案。

新增内置imagegen素材：dist/assets/console-paint-v2.jpg（米灰钢板细橘皮、稀疏划痕和小磕点）、monitor-paint.jpg（深橄榄灰铸金属漆、细皱纹与轻擦痕）、aged-screw-small.png（俯视一字镍钢螺钉、加工纹与工具磨损、透明背景）。共同提示：maintained 1980s railway control equipment, straight-on macro material, no text/objects, no large stains/rust；面板与框要求seamless uniform diffuse texture，螺钉要求isolated single slotted steel head, upper-left light, machining marks, slight tarnish。原图保留在.codex/generated_images/01a09b23-92c8-76a2-a672-9a47b28f436a，分别exec-d11df4b2-96b9-428a-a1fd-278ff73ebdc1.png、exec-9ba0e309-1b71-4ace-9bb2-fdb9041a0560.png、exec-dde330dc-4c96-4398-9957-b3fc92105468.png。网页导出768px JPG与128px透明PNG，合计313125字节（约306KiB）；生成原图不入库。

螺钉采用不同固定角度及轻微明度差；在线人数/总登录次数和底栏铭牌补两端铆钉。原左侧三种材质对比、选中仅亮灯、C3活动图保持。实际目视后已减弱过强面板颗粒及表盘聚光感。

验证：JS语法、git diff --check通过；内置浏览器宽屏及390px手机检查，无横向溢出（clientWidth/scrollWidth均375px）；完整孔列、MSPT居中、暗段退后和铭牌铆钉可见。截图在独立工作目录industrial-web-20261111/detail-preview.jpg。观察：手机TPS小字受仪表缩小限制；三种试选按键材质尚未统一。以上是设计观察，不另建待办。未提交、未部署。

## 2026-11-11 横向导航与第二轮材质对比（当前预览）

右上四个导航键改为横向约2.2:1：桌面88×40，窄屏79×36；保留原配色、标签和交互。左侧三个键从上至下临时比较米黄ABS、灰绿硬质树脂、浅灰烤漆，素材为dist/assets/button-abs-v2.png、button-phenolic-v2.png、button-enamel-v2.png。旧材质比较和方形导航由本节替代，历史记录及旧素材保留。指示灯仍固定在左侧，选中仅亮灯；右侧C3活动屏幕不变。

素材使用内置imagegen生成，原图保留于本机.codex/generated_images/01a09b23-92c8-76a2-a672-9a47b28f436a。共同提示：wide 3:1 edge-to-edge material-only orthographic macro photograph, old railway control desk, no text/symbols/lamps/frames, understated industrial surface readable at280×100, no rust/grime/cloudy marble。三项材质提示分别为warm ivory injection-moulded ABS with fine stipple and polished thumb area；muted gray-green phenolic resin with broad satin highlight and fine edge scuffs；warm gray enamel with sparse orange-peel microtexture and horizontal highlight。图片作为CSS底层，文字和灯不烘焙入图。尚未选定最终方案，未提交、未部署。验证：内置浏览器实看宽屏与390px窄屏；四键桌面尺寸均88×40，窄屏菜单展开后根宽及scrollWidth均375px，无横向溢出。diff格式检查通过。

## 2026-11-11 活动按钮图片交付约定

用户明确要求：**启动器读取较小尺寸的 JPG，以便快速加载；网页使用较大尺寸的图片。** 两端沿用同一构图与 221:81 比例，分别提供资源；不再以共用同一张大图为交付目标。具体资源选择和当前设计稿见[部署计划第 3 节](入口与部署计划.md#3-启动器活动按钮索引)。本轮仅记录约定并导出候选素材，尚未改动活动索引、网页或启动器的图片读取逻辑，也未部署。

## 2026-11-11 反馈屏幕素材纠正（当前状态）

用户指定使用另一agent已生成的option-C3-884.png，而非从活动页素材重新拼接。已将其与option-C3-221.png复制到dist/assets/feedback-button-c3-884.png及feedback-button-c3-221.png，使用srcset提供两种分辨率。原图来源：独立工作目录output/imagegen/feedback-button-20261111/；原始文件仍保留。玻璃罩、链接及熄屏状态保留，删除误用的拼接模板内容及其专用CSS，不改共享活动索引或启动器资源。下方“复用背景人物拼接”记录由本节替代。

## 2026-11-11 固定指示灯与活动屏幕（历史记录）

左侧灯改为相对按钮绝对定位：宽屏离外边缘均19px，390px手机均8px，不再随文字长度移动。删除选中时整键变色和专用阴影，选中仅改变灯；点击前后各按钮背景色、阴影经浏览器比较一致。左侧A/B/C材质仍为临时比较，将纹理显示尺寸放大至720px，使实际按钮内的纹理更容易看见。

右侧改为带黑色边框、玻璃反光和内沿的小屏幕，第一屏复用粉色反馈活动的背景、邮票、丝带、人物及原文，进入原活动页；其余两屏为禁用熄屏。玻璃罩为CSS半透明层，pointer-events:none，不拦截点击。模板按活动id匹配，其他活动仍支持索引image，未改共享活动索引和启动器图片。此前右侧D烤漆对比已由熄屏取代。

验证：JS语法与diff检查通过；内置浏览器宽屏/390px检查，三灯相对位置一致、切换地图只变灯；活动入口跳转正常，手机没有横向溢出。未提交、未部署。
## 2026-11-11 材质实物对比与方形导航（历史预览）

用户澄清“give options”指生成素材并临时应用到不同按钮比较，而非只列文字。本轮内置imagegen分别生成四张材质底图，全部保存于dist/assets：button-abs.png（细磨砂、中心磨亮ABS）、button-resin.png（半透明树脂、柔和内部反光）、button-bakelite.png（深灰电木、细微油亮与磨痕）、button-enamel.png（烤漆、微橘皮纹及小掉漆）。共同提示约束：3:1 neutral grayscale material-only orthographic surface, no text/objects/button frame, top-left soft light；四项材质描述分别对应上述特征。不是已选定最终材质，不改动其他页面。

临时对比位置：主服地图=A/ABS，主服铁道图=B/树脂，创造服铁道图=C/电木，右侧灰色空白按钮=D/烤漆；活动图片仍保留既有内容。CSS底层使用生成图，文字及图标仍是正常元素。选择指示灯继续反映地图选中状态。

右上导航改为金属包边的方形工业按钮，绿色按键帽，下载键琥珀色；桌面62×62，窄屏54×54，手机折叠菜单52×52。保留现有文案和交互；手机菜单开合正常，390px根宽375px、scrollWidth375px，无横向溢出。

MSPT字样移到指针中段右侧的留白处，表盘顶部裁去30单位，viewBox变为0 30 316 215；不改变刻度、同心轴和示意值。已向用户分析表面过平、指针缺实体感、厚外框与无玻璃层次、TPS数字拥挤的问题；印刷底纹/玻璃反光/收尖针及轴帽仅为建议，未实施、未另加待办。旧说明保留，以上为本轮替代结论。
## 2026-11-11 表盘内外圈修正（历史记录）

按用户参考调整：MSPT 主刻度在外圈，TPS 小字在内圈右侧；TPS 标签位于20左侧并避开当前指针。刻度扫角由120度收窄为100度。此前刻度圆心y=202、针轴y=208存在6px偏差；现所有圆弧、径向刻度和针轴共用(158,218)。50–100的宽红色区域和黑刻度保留，示意指针仍为35MSPT。使用确定性SVG，未增加运行逻辑；内置浏览器已目视检查。下方外圈TPS的历史说明由此替代。
## 2026-11-11 按钮材质与数码管调整

用户确认两块数码管采用同型号八位，分别示例显示 00000123 与 00012345；替代下方历史的 888／888888。字形取消倾斜并加宽，所有段位均绘制，未点亮段用暗红色显示。共用 home.js 的七段字形及数字映射，示例值写在 SVG 的 data-value 中；仍未连接真实统计数据。

所有首页机械按钮使用内置 imagegen 新生成的 assets/button-plastic.png 作为 CSS 背景底层，再叠加颜色与照明渐变；文字、图标保持正常元素，活动图片以 multiply 混合显示底部材质。没有把整枚按钮生成成图片，也不新增文案。生成提示：seamless tileable grayscale molded ABS / bakelite plastic; visible irregular fine grain, tiny scratches, mild polished wear; uniform diffuse lighting; no text, objects, frame or button outline。

已检查宽屏与390px手机：两块显示器位数及宽度相同，分别有14／17段未点亮；手机无横向溢出，亮暗段均可辨。JS语法及diff格式检查通过，未提交、未部署。

## 2026-11-11 工业控制台首页（历史实现记录）

已在本地预览应用米灰色工业设备外观：左上品牌金属铭牌、机器操作按钮、深色显示器边框、左右对称的三枚按钮、下方仪表与数码管。正确品牌字形继续复用 niijima-wordmark.svg，橙色 Logo 保留；公共栏主题仅作用于首页。

- 左右六枚按钮统一 221:81；左侧灯显示当前地图，右侧复用启动器活动图片，不足三项用灰色空白禁用按钮补齐。超过三项目前仍顺序展示，用户提到的机械展开动画留待后续设计，未擅自隐藏活动。
- MSPT 表盘用静态 SVG 精确绘制：主刻度 0–100，50–100 为宽红色环形区域，刻度线保持黑色；右侧小字 TPS 刻度为 20／18／16／14／12／10，位置按 1000/TPS 对应 MSPT。TPS 字样放在 20 左侧。
- 数码管按用户要求暂显示 888 与 888888；MSPT 指针示意位置为 35。均未连接遥测 API，不能视为服务器实时状态。
- 宽度大于 900px 保留左右栏；不大于 900px 时按地图选择键、地图、活动键、并排双仪表排列。手机顶部沿用原有折叠菜单。
- 材质资产 console-enamel.png 由 imagegen 生成；按钮、螺丝、铭牌、七段数码管和表盘均由 CSS/SVG 确定性绘制。生成图仅作低对比度背景纹理，不承担文字或布局。新增主题为 assets/console.css，表盘为 assets/mspt-meter.svg。

验证：JS 语法、Git diff 格式检查通过；经用户授权仅使用内置浏览器，检查默认宽屏、1280、1024、768、390、320px。1024px 左右仪表均为 230px 高；默认宽屏六按钮均为 290×106.289px，左右仪表均为 320px 高；390／320px 根元素没有横向溢出。手机菜单展开／关闭、创造服地图切换、活动跳转及返回正常。未修改活动表单、地图后端或生产服务器；原先记录的主服铁道图脚本问题不属于本轮修复。

下方早期浅色首页外观与“本轮没有操作浏览器”的记录已过时，由本节替代；保留历史记录。


2026-11-06。本目录是本地可预览的静态网页源文件，`dist/` 即部署内容，无 npm 安装或构建步骤。此次不发布生产站点、不改启动器或 FM 配置；上传端留待之后连接服务器配置。首轮只做静态检查；后续经用户明确授权，已在当前内置浏览器检查融合版外观、标签切换与输入。

活动页和独立反馈页的浏览器标签标题均为「新島鉃道」。

本次用户反馈、有效做法与失败教训见 [网站制作复盘](网站制作复盘-20261109.md)。

当前拟部署到旧网站的 `/v3/`；`events/` 合并固定活动入口与具体活动目录。旧站页面及路径不动，远端尚未部署。

2026-11-10：本地已实现主页（活动 banner＋单 iframe 三地图切换），以及 SSI 顶栏／底栏。公共栏暂只接入主页，现有活动与反馈页保持原样；不新增前端框架。设计及未来备份日历范围见 [设计案](v3公共导航与底栏设计案.md)。

首页首期活动横幅已按用户反馈改为活动页同款：复用粉色背景、邮票、橙色丝带与第四版角色图，保留「v1.6 测试期间／Bug反馈／功能建议收集」原文。`index.html` 内模板按活动ID匹配；其他活动仍使用索引图片。没有改启动器的绿色banner、活动正文或索引契约。桌面及390px窄屏外观、活动跳转已通过浏览器检查。

## 2026-11-11 首页两侧按钮布局

状态更新：宽屏（至少1280px）采用左侧三个地图按钮／中间地图／右侧活动按钮；左右按钮统一221:81，与启动器按钮实测及884×324活动图一致。活动直接使用 `events/index.json` 的 `image`，移除首页的活动专用模板；下方11月10日粉色首页横幅记录已过时，活动页自身保持原样。窄屏仍按上下布局呈现，同样保留按钮比例。无新文案、无生产部署。

本轮仅做源码、JS语法及本地HTTP检查；没有操作浏览器，视觉效果待用户预览。

## 页面与配置

| 路径（相对 dist） | 用途 |
|---|---|
| `index.html` | 主页；默认主服 BlueMap，另可切换主服／测试服铁道图 |
| `_includes/header.html`、`_includes/footer.html` | SSI 公共栏；配套 `assets/navigation.css`、`assets/navigation.js` |
| `feedback/` | 活动页内嵌的反馈表单，保留独立访问能力；当前全站导航进入反馈活动页。两类反馈均需游戏内 ID，Bug 至少一份附件 |
| `events/feedback-v1.6/` | 首期活动页，内嵌上述反馈页；活动说明与奖励说明保留在外层 |
| `events/` | 游戏内固定入口；读取路由配置后跳转，FM 不需要随活动改 URL |
| `config/activity.json` | `target` 决定固定入口目标，相对该 JSON 解析；空目标或读取失败回到长期反馈页 |
| `events/index.json` | 主页与启动器共用活动索引；主页按数组顺序显示 banner，不足三项补灰色空白按钮 |
| `config/site.json` | 反馈上传地址及大小限制；不放凭据 |
| `assets/feedback-banner.svg` | 启动器活动按钮的直角原图，884×324（221:81），圆角由启动器渲染 |

活动页与反馈页共用 `assets/site.css`，活动专用外观另在 `assets/event-pink.css`，没有两套表单实现。`?in_game=1` 禁用图标的首页返回链接；活动页传递此参数给 iframe。`?embed=1` 隐藏公共导航并启用内嵌布局。这些参数不代表身份或权限。导航／内嵌类在页面头部读取参数，避免模块加载前短暂显示重复导航。iframe 初始最小高度为桌面 900px、窄屏 1040px，并通过限定来源及窗口的 `postMessage` 按内容高度加 24px 调整；加载完成主动请求一次高度，附件列表、错误提示及 textarea 改变高度时继续同步。不假定 FM 桥接自动出现在子 frame。

## 品牌与活动页外观（2026-11-06）

- 页眉使用用户提供的原始橙白 N 图标，CSS 裁成圆角矩形；不是此前的示意 N。品牌统一显示「新島鉃道」，复用启动器的 Zen Maru Gothic 矢量字标：只将填色改为网页深绿色，保留已经处理好的不出头字形。活动页与独立反馈页均已按用户要求删除底栏；资产来源见 `assets/README-brand.md`。
- 页内顶部单独一行显示完整活动标题 `~~祝整合包v1.6测试！bug报告返金倍率up期间开催中！~~`，下方正文恢复第一版「v1.6 测试期间／Bug反馈／功能建议收集」层次；波浪线是文字，不套 Markdown 删除线。奖励说明为「高质量的反馈会发放**游戏内货币奖励**！」。保留原配图，移除页面上的「活动开催中」假按钮。
- 外链符号只保留于启动器活动图片。当前主按钮既有实测为 221×81 逻辑像素、宽高比约 2.728:1、圆角 10px；具体来源及活动按钮渲染约定见部署计划。本轮只更新网页资源和计划，未修改启动器代码。
- 顶部导航采用通栏实色背景，只有左侧图标／字标返回首页；右上角重复返回链接已删除。底栏及中间的 CSS 铁轨装饰全部删除，正文上方的 `NIIJIMA RAILWAYS` 英文行也已删除。
- 文件选择仍是浏览器原生控件；其按钮／未选文件文字通常由浏览器或系统界面语言决定，不强行替换。增加左侧 12px 留白及按钮内部边距。

## 本地预览

运行本目录的 `预览.cmd`（调用 `preview.ps1`），然后访问：

- 主页：`http://127.0.0.1:18762/v3/`
- 活动页：`http://127.0.0.1:18762/v3/events/feedback-v1.6/`
- 独立反馈页：`http://127.0.0.1:18762/v3/feedback/`
- FM 入口模拟：`http://127.0.0.1:18762/v3/events/?in_game=1`

预览使用 Nginx 1.30.6 实际解析 SSI，首次运行从 nginx.org 下载到本机 `%TEMP%/niijima-v3-tools/`；运行文件和日志不进入仓库。只监听 127.0.0.1，重复运行会重载，停止命令在脚本输出中。`-Port` 可改端口；`-MapHost` 默认 `192.168.1.222`，用于只读代理旧站和地图（固定 HTTPS 25572，Host/SNI 为 mc1.ashbill.com）。代理只放行 GET/HEAD，其他方法本机返回403；这不是生产配置。

不要直接双击 HTML 或用普通 Python http.server 验收主页：前者限制配置读取，后者不展开 SSI。生产部署时需在 `/v3/` location 单独启用 SSI，明确 root 为 `/var/www/minecraft-backup`，另行审批；本次未修改服务器配置。

本次本地 HTTP 验证：SSI 已展开，主页／图标／脚本 MIME 正确，三张地图及旧下载、备份、网鱼入口均200，服务器状态入口401（需要认证）。新域名 `files.ashbill.com:25572` 仍待配置；备份已按用户确认接旧 `/备份.html#create-cn`，未来再替换为独立日历页。没有部署、上传联调或修改旧站。

2026-11-10 浏览器验收：用户另行授权后，检查1280×900桌面与390×844窄屏。菜单展开／Escape关闭、活动banner进入及返回、三地图切换正常；窄屏根元素clientWidth与scrollWidth均375（扣除滚动条），没有横向溢出。发现浏览器返回时iframe恢复旧地图而按钮状态重置，已用iframe加载事件同步选中项并复测通过。BlueMap实际地图、创造服轨道图可见；主服铁道图出现来自现有 `create-track-map.js:198` 的 `Cannot read properties of undefined (reading 'dimension')`，不能仅凭HTTP200认定地图功能全部正常。本次未修地图脚本、未进一步确认其数据根因，未自动加入待办。截图留在仓库外 `临时测试/v3-home-20261110/`。

`uploadUrl` 留空时不提交任何内容。之后由管理员在 `config/site.json` 填入 copyparty 专用上传目录 URL，再部署该配置。网页不会询问玩家上传地址，不会读未选择的文件，不会自动从日志提取 ID；不会执行客户端凭据登录或自动补传。

**附件合计最多 10 MiB，最终 ZIP 最多 11 MiB**，由 `limits.maxAttachmentBytes` 和 `limits.maxArchiveBytes` 配置。界面采用 PCL 的「错误报告」名称，实际不限制文件类型。公网通过同源 `/feedback-upload/` 收件，配置和验收见[入口与部署计划](入口与部署计划.md)。

2026-11-12 本地实现：游戏内 ID 出现英文字母、数字、下划线以外的字符时显示提醒，提交仍沿用原有必填校验。表单校验成功后才发起上传；收到有效回执或提交失败时，在活动页或独立表单的当前页面弹出结果。上传中和成功后阻止连点，编辑后允许重新提交，仅在当前表单内维护状态。

## 上传契约

1. 前端验证两类反馈的 ID、标题和详情；Bug 至少一份附件，文件选择不限制扩展名或 MIME，可选择 PCL 日志 ZIP、拍屏图片或其他文件。功能建议隐藏整个错误报告上传区域，提交时附件列表固定为空，不会夹带切换前为 Bug 选择的文件；切回 Bug 后恢复显示该区域。
2. 收集及压缩诊断日志属于 PCL／新岛启动器的职责，本网页不扫描日志目录。网页只以 ZIP 的 STORE 模式将用户所选文件原样装入外层包，不解压内层 ZIP，也不按文件类型分支处理。新岛启动器自动导出诊断包功能是否实现，以启动器实际代码为准，本轮未新增该能力。
3. 外层 ZIP 包含 `feedback.json` 及 `attachments/` 附件；不额外生成重复正文 TXT。JSON 记录类型、游戏内 ID、标题、详情、时间、反馈 ID，以及每份附件的原始 `name`、包内 `path` 和字节数 `bytes`。包内文件名加序号并清理路径字符，避免重名覆盖，原始名称仍保存在 JSON 中。
4. 选择文件时先检查附件合计大小，超过 10 MiB 就清空本次选择并在字段下提示，保留正文；提交前及封装函数内也检查此限制。最终 ZIP 连同 JSON、文件名及 ZIP 目录开销必须不超过 11 MiB；异常超限时不上传，走「提交失败，请重试」，不再增加另一种上限提示。文本框仍保留既有字符数限制。服务端也必须限制最终 ZIP，浏览器规则不能防止直接构造上传请求。
5. 发往配置目录的 `POST ?j` 使用 multipart：`act=bput`、`f=<zip>`。不发送浏览器 cookies，不使用覆盖参数，不自动重试。
6. 仅 HTTP 成功且返回 JSON `status: "OK"`、恰好一个文件、返回大小匹配时才显示成功。失败保留正文及所选文件；未知网络结果的手动重试可能重复收件，报告内保留反馈 ID 便于识别，不宣称服务端幂等。

代码依据：[copyparty HTTP API](https://github.com/9001/copyparty/blob/hovudstraum/docs/devnotes.md#write)、[handle_plain_upload](https://github.com/9001/copyparty/blob/hovudstraum/copyparty/httpcli.py)。用户服务器的实际版本、权限、响应和跨域行为尚未验证。前端校验只改善体验，不能替代服务端配额与权限。玩家填写的游戏内 ID 是联系信息，不作为身份认证。

JSZip 固定为 3.10.1，来自 [上游发布代码](https://github.com/Stuk/jszip/tree/v3.10.1)，按 MIT 选项使用；保留 `assets/vendor/JSZip-LICENSE.md` 及文件头声明。早期版本使用系统字体。2026-11-13 起，v3 页面从同站的 `assets/fonts/fonts.css` 加载 Noto Sans SC（Fontsource Variable 5.3.1，100–900 字重，按 Unicode 范围请求 WOFF2）。共用导航、首页控制台和备份页的中文与下载页一致。Zen Maru Gothic 400 和 700 来自启动器资源，按需加载，两套字体的 OFL 许可均在 `assets/vendor/`。品牌 SVG 已转曲；主服线路图 SVG 仍以独立图片加载，站名使用 SVG 自身的字体栈。

2026-11-13：用户提供的 Helvetica Regular（400）及 Bold（700）以原始 TTF 放在 `dist/assets/fonts/`，页面 CSS 使用原名 `Helvetica`。首页内联 MSPT 表盘的刻度、TPS 和 MSPT 均首选随站提供的 Helvetica。该商业字体的许可依用户购买条款，前述 OFL 仅适用于 Noto 和 Zen。

v3 的排版目标是固定字形并随站提供字体，包括独立 SVG 内的文字。本轮先调大首页地图按钮和公共顶栏导航的文字。顶栏导航字号为 16px；地图按钮以比原先大约 12% 的字号排版，最长标签按指示灯旁的可用空间缩小。 两列布局（视口宽度不超过 540px）中，四个地图指示灯的直径为 14–17px，在 320px 宽度下与最长标签仍有 8px 间距。

Helvetica 网页加载使用同目录 WOFF2。两份原始 TTF 的 glyf 表长度均漏计末尾一个实际存在的零填充字节，浏览器拒绝解码。转换时仅在内存中补正表长，已核对每个字重的 385 个字形轮廓、字符映射及水平度量一致。原始 TTF 保留原样。

2026-11-13：备份日历的年份、月份、星期、日期及容量统一使用 Noto Sans SC，数字和单位与汉字使用同一字体。首页地图离线提示的正文、数字及行首 `>` 也使用 Noto Sans SC。 早先仅指定首选字体的方案，已由下述内嵌「喵」后备方案取代。

六个 v3 内容页用 `_includes/head.html` 共用字体和导航资源标签，五个子页的导航模式脚本在首屏由 SSI 内联。备份页的 SSI block 为直接从磁盘打开的日历保留本地样式引用。Noto Sans SC 使用原名，首选随站字体，加载失败后尝试本机同款，最后回退到 Niijima Meow。Zen Maru Gothic 和 Helvetica 也保留原名；Niijima Meow 是新制后备字体本身的名称。Helvetica 使用原名，允许浏览器或操作系统自行替代；本机 Windows 的 FontSubstitutes 含 Helvetica → Arial。

`_includes/meow-font.css` 经 SSI 嵌进 HTML，内含 5,128 字节的 Niijima Meow WOFF2。其轮廓取自启动器同源的 Noto Sans SC「喵」（400 字重，OFL）；可见文字共用该轮廓，普通空格与全角空格保留间距。此字体只改变显示。更换自有字体声明时保留 Niijima Meow 作为后备。独立 SVG 图片使用内嵌的 Noto 可变字体子集和相同的「喵」数据：`rail-network-v15.svg` 的 48 个站名和 14 个线路标签，`feedback-banner.svg` 的两段文字。以后改图中文字时，按全部可见 text 元素重新生成该图片的 Noto 子集，并检查各字的覆盖。

## 后续接入边界

FM 固定地址、启动器 JSON、现有 local-test JSON 的扩展方式、Synology 路径与上传权限分离见 [入口与部署计划](入口与部署计划.md)。这些是配置／源码修改计划，当前启动器不支持示例中的新字段，未宣称已接入。

## 初期检查记录（2026-11-06，后续浏览器验证见文末）

- 品牌与版式本轮修改后的资源路径、SVG 解析、事件页／反馈页脚本语法检查通过；活动按钮原图为 221:81 且不含圆角。没有浏览器视觉验收；可刷新已有本地预览由用户检查。
- JS 语法、JSON／SVG 解析、HTML ID 与 label 对应、相对资源路径和活动索引目标检查通过。
- 初轮离线逻辑检查通过：两类反馈的必填项、限额、附件重名处理和路径清理、已压缩附件原样封装、multipart 字段，以及失败／非 JSON／大小不符的响应不会被判为成功。初轮的 100／20 MiB 建议及 DEFLATE 方案已由上方最新上传契约替代。
- 最新 10／11 MiB 规则的离线检查通过：多附件合计大小边界、实际 ZIP 大小边界（含 JSON 与封装）、异常大正文拒绝、图片／自定义后缀／无后缀附件、内层 ZIP 字节保持不变，以及 JSON 原始文件名与包内路径对应。已静态核对文件选择时清空超限选择并显示字段错误；未在浏览器实际点击验证。
- 没有打开浏览器、启动预览服务器、上传日志或连接生产服务器；排版效果、FM／MCEF 文件选择、真实 copyparty 接口及权限仍未运行验证。
- 页面资源包含本地 JSZip、品牌资产及许可，无需运行时 CDN。离线检查脚本留在仓库外 `D:\mydata\Agents\Minecraft相关\临时测试\活动网页原型-20261106\check.mjs`。

### 本地交互修复（2026-11-06）

本机 Python 预览服务将 `.mjs` 返回为 `text/plain`，不符合浏览器模块脚本的 MIME 要求，导致反馈模块未执行：标签切换无响应、文件选择保持初始禁用。已将模块改为 `feedback.js`／`feedback-core.js` 并更新 import 与 HTML 引用，继续使用 `type="module"`；不修改系统注册表或全局 MIME 设置。当前上传地址为空时只禁用提交，其他表单交互应可用。此前语法检查没有覆盖服务端响应类型，不能据此宣称浏览器交互已验证；本轮以实际 HTTP 响应检查 MIME，仍不打开浏览器。

修复后两个模块均实测返回 HTTP 200、`Content-Type: application/javascript`；脚本语法与资源引用检查通过。新部署环境也应核对模块 MIME，不能只看文件存在或 HTTP 200。此处没有进行浏览器点击验收。

当前工作聚焦活动页与长期反馈页；整站前端重构和统一已经列入总待办的 1.6 上线后阶段。火车图标底栏仅是未来候选，不属于本轮页面实现。

### Imagegen 外观候选（2026-11-06）

用户要求以当前界面截图及指定角色插画生成 5 个略有差异的日式、欢快、富活动装饰的方案。已使用内置 imagegen 生成，均为选型稿，尚未应用到网页。编号依次为：01 橙色元气祭、02 樱粉活动页、03 晴空气泡、04 青柠贴纸、05 轻快庆典。

输入图、五份 PNG、完整共用／分版提示词及来源保存在仓库外 `D:\mydata\Agents\Minecraft相关\本地资源\活动网页设计\2026-11-06\`，说明文件为 `提示词与来源.md`。本轮用户授权了获取当前页面截图，最终以用户另发的紧凑截图 `user-event-page.png` 作为五版统一输入。角色按去背景合成方式融入；这些是整页位图方案，不是已完成的透明角色素材或页面代码。落地时仍须复用真实 HTML 文案和品牌 SVG，不以生成图中的字形替换生产字标。

同时已按用户追加要求隐藏功能建议页签的整个错误报告区域，并确保该页签提交不携带之前选择的文件；脚本语法检查通过，未进行浏览器点击测试。


## 粉色融合版实现（2026-11-06）

- 活动页采用用户选中的粉色融合稿；邮票按第4版宽高比，丝带靠左上并略向左倾斜。用户后续要求背景与装饰也用 image-gen，当前背景、邮票、弯曲丝带、两种胶带均从参考图生成；不是 CSS 简易形状替代。丝带首稿因立体感偏离被撤回，现用第2版丝带局部提取稿。
- CSS 只负责页面排版、文字、表单外框和响应式布局。立绘及装饰均不接收鼠标事件。桌面为左侧表单与右侧角色轻微交错，手机为页首角色、下方通栏表单。
- 表单 HTML、feedback.js、feedback-core.js、限额和上传配置没有因本次外观调整而改变。仅压缩内嵌布局间距，保留独立页；功能建议继续隐藏整个错误报告区，Bug恢复显示。
- 已在内置浏览器查看1440px桌面与390px手机，验证标签切换、输入和无横向页面溢出；尚未验证真实上传，端点仍按用户约定留空。
- 素材源、抠图与补全边界、可选中文字、六档截图及临时叠加页见 [素材与实现记录](README-event-art.md)。当前立绘为用户确认的第四版 `event-character-v4.png`：从原图重新生成，修正裙摆缺口并采用第一版搭扣鞋；不是原像素锁定版。背景按视口固定，以 cover 等比居中铺满；内容滚动和 iframe 高度变化不影响背景尺寸。网页是直接部署的静态文件，不需要启动器构建；未部署。


## 标签标题与部署图标（2026-11-07）

活动页与独立反馈页的 HTML title 均为「新島鉃道」，特殊铁字使用鉃（U+9243）。页内品牌继续使用现有矢量字标。部署时复用现有橙色 N logo 配置 favicon 并核对实际加载；本轮只记录图标部署要求，尚未添加 favicon 或部署。

2026-11-09：固定活动入口已从 activity/ 合并至 events/。Node 模拟检查通过：/v3/ 下正常活动跳转、in_game 参数传递、index.html 入口的空目标回退、配置读取失败回退；入口资源路径与 diff 格式检查通过。未进行本轮浏览器验证，未部署。

2026-11-13 已部署标签页图标。v3 七个页面（含新首页及活动跳转入口）统一使用标题「新島鉃道」。图标仅在 dist/_includes/head.html 声明，引用 /v3/assets/niijima-logo.jpg。活动跳转页通过 v3_redirect 跳过公共导航资源。已从正式 HTTPS 核对七页的标题、单一图标声明和 JPEG 响应。

2026-11-14 已发布 MSPT 表针 135 上限：印刷刻度止于 100，读数 100–135 时指针继续沿原比例偏转，超过 135 后封顶；红灯仍随指针超过 50 点亮。已回读公网脚本核对。

本地表盘将熄灯外观烘焙为 `mspt-pilot-off.webp`。SVG 默认显示暗灯，表针的插值读数超过 50 时显示原亮灯纹理。2026-11-14 已上线，公网预览首页已输出新版 SVG，两张贴图均与本地一致；玩家浏览器的偶发现象尚未复现。

2026-11-14 共用顶栏已部署圆形玻璃指示灯，「运行」「重启」「停止」依次对应主服的绿、黄、红三态，沿用现有快照判定。最终布局为灯左字右，组间距桌面 26 px、窄屏 16 px。已从公网预览首页及其引用的 CSS 核对横排标签和两档间距。
本地预览的铭牌、灯组、按钮共用 100%／86%／74% 三档（900、760 px 切换）。640 px 及以下将反馈、备份收入「更多」。500 px 及以下先将铭牌左右留白收至 10 px，空间再不足时三组随顶栏可用宽度同比缩小，始终单行。铆钉固定 6 px，可轻微覆盖图标和字标边缘。已用本地 Chromium 在 240–1600 px 范围抽测。2026-11-14 已上线，公网 CSS 与本地验收版本一致。
