# Atelier 前端

这里维护 [Atelier](https://mc1.ashbill.com:25572/v3/atelier/) 的页面、布局、模型展示与操作。静态资源版本为 `1080200`。角色目录、头像、衣装缩略图和 GLB 仍由已发布的静态站提供。无需安装 Python、转换模型或下载完整素材库。

## 本地预览

在本目录使用 Node.js 24 和 npm。Windows 下可直接在 PowerShell 执行以下命令。

```powershell
npm.cmd ci
npm.cmd test
npm.cmd run build
powershell.exe -NoProfile -File ..\preview.ps1 -Atelier
```

打开 <http://127.0.0.1:18762/v3/atelier/>。预览沿用官网的本机 Nginx，首次使用会下载 Nginx。只有传入 `-Atelier` 才会挂载本地前端。改动后运行 `npm.cmd run build` 并刷新即可。预览需要能访问官网的静态资源。资源不可达时，页面不能完整展示模型，直接双击 HTML 也无法读取目录。

## 自适应改动入口

- [studio.html](studio.html) 是主页面，[salon.html](salon.html) 是角色、衣装条和全览。
- 先看 [salon.css](salon.css) 的 `--column`、`--rim`、`--head` 和网格布局，再看 [salon-details.css](salon-details.css)。底层样式按 `common.css → studio.css → atelier.css → gallery.css → salon.css → salon-details.css` 的顺序加载。
- [salon.js](salon.js) 控制图册与切换，[tool-rail.js](tool-rail.js) 控制工具栏。[salon-camera.mjs](salon-camera.mjs) 和 [viewer.js](viewer.js) 负责镜头与画布。调整面板宽高时，同时检查模型中心、旋转支点、缩放和退出图册后的镜头恢复。
- [model-source.mjs](model-source.mjs) 从 `data-assets` 对应目录按需加载。保留线上同款 GLB 读取路径。这里没有模型生成服务、Unity 资源、Python 接口或发布凭据。

## 迁入基线与发布边界

2026-12-23 从 MLTD-Tools 提取正式页用到的模板片段和样式，保留字标、前端所需字体及 OFL 许可。构建时把 Three.js 许可和字体许可放入 `build/licenses/`。测试用角色编号和类型替代完整目录，仅审查前端行为，完整卡牌数据核对留在原工程。

迁入时独立构建与已发布版本的校验记录一致。以下为基线，改版后文件名和摘要会变化。

```text
3ac800665fa1fd610c95759e961bc23d4542a7a8f0480013077a23dc1fc823e2  index.html
aa60c28105d060b02c3fb8a98759422def244ac49accd10e07633408cb9ca109  atelier-aa60c28105d0.js
```

本地 `build/` 是前端输出目录。只取当前 `index.html` 引用的脚本和相应许可。不要用它覆盖 NAS 上的整个站点，也不要在官网 `dist/` 下建立同名目录。独立发布和回滚见[部署说明](../入口与部署计划.md#atelier)。
