<div align="center">
  <img src="./src/assets/nogubird-icon.png" alt="不咕鸟地图管理 Logo" width="120" />
  <h1>不咕鸟地图管理 (MapDeck)</h1>
  <p>本地优先（Local-First）的 TTRPG / D&D 跑团战术地图管理工具</p>

  <p>
    <a href="./LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-blue.svg" alt="License: GPL-3.0" /></a>
    <img src="https://img.shields.io/badge/Version-v2.5.0-d4af37.svg" alt="Version: v2.5.0" />
    <img src="https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6.svg" alt="Platform: Windows" />
    <img src="https://img.shields.io/badge/Stack-Vue%203%20%2B%20Python%20WebView2-42b883.svg" alt="Tech Stack" />
  </p>
</div>

---

专为海量跑团地图的毫秒级检索、多维标签分类与 **Obsidian + Atlas VTT** 联动备战而设计。纯本地运行、开箱即用、支持任意中文路径。

## ✨ 核心特性

- **纯本地优先（Local-First）**：扫描本地文件夹并自动生成缩略图缓存（保存在程序同级 `data/` 目录），不上传、不收集任何本地文件与隐私数据。
- **任意中文路径支持**：可执行文件及工作目录支持任意中文、空格路径，单文件随处存放双击即用。
- **极速检索与多维筛选**：
  - 支持名称即时模糊搜索与常见汉字拼音首字母检索（如 `jg` 搜酒馆、`dl` 搜地牢）。
  - 支持网格（有网格 / 无网格）、时段、天气、自定义标签与地图源多维过滤。
- **高效备战工作流**：
  - **临时手牌抽屉**（`T` 键快速暂存备选地图）、批量打标 / 移动 / 安全移入系统回收站。
  - 一键复制 `[[文件名]]` 维基链接，无缝对接 **Obsidian Atlas VTT** 创建战斗场景。
- **双主题与内置指南**：支持「暗夜炭黑」与「羊皮纸明亮」主题；顶部 **「指南与关于」** 按钮内置 Atlas VTT 详细中文指南、快捷键速查、作者社群与合规声明。

---

## 📦 快速使用（普通用户）

1. 前往本仓库的 **[Releases 页面](https://github.com/jeffdyuyi/nogubird-mapdeck/releases)** 下载最新单文件程序 **`不咕鸟地图管理.exe`**。
2. 将 `不咕鸟地图管理.exe` 放入任意文件夹（支持中文路径）双击运行，程序会自动在同级目录创建 `data/` 文件夹用于存放索引与缩略图缓存。
3. 点击右上角 **「导入地图源」** 选择你的本地地图文件夹即可开始使用。

> **提示**：本工具**不内置、不提供任何地图素材**，所有地图图片请由用户自行准备。

---

## 🎲 与 Obsidian Atlas VTT 联动

1. 在 **不咕鸟地图管理** 中筛选地图，点击右侧属性栏 **「复制 Atlas VTT 维基链接」**（或在临时手牌中批量复制），生成 `[[文件名]]` 格式链接。
2. 在 Obsidian 中打开 **Atlas VTT**（`Ctrl/Cmd + P` 搜索 `Atlas VTT: Open Asset Manager`），粘贴文件名快速定位素材并点击 **Create scene** 即可开跑。
3. 软件内 **「指南与关于 → Atlas VTT 联动指南」** 中附有完整的战争迷雾、墙体光照、棋子遭遇、双屏玩家视图（Player View）及快捷键中文速查。

---

## 🛠️ 本地开发与打包（开发者）

### 环境要求
- Node.js 18+
- Python 3.10+（推荐 Python 3.13）

### 1. 构建前端
```bash
npm install
npm run build
```
构建产物将输出至 `frontend_dist/`。开发调试前端可运行 `npm run dev`（需配合后端端口 `38888`）。

### 2. 安装 Python 依赖并运行桌面端
```bash
pip install -r requirements.txt
python desktop_app.py
```

### 3. 打包单文件 `.exe`
```bash
npm run build
pyinstaller MapDeck.spec --clean -y
```
生成的可执行文件位于 `dist/不咕鸟地图管理.exe`。

---

## 👤 作者与社群

- **作者**：不咕鸟（哈基米德）
- **不咕鸟创作交流群 (QQ)**：`261751459`
- **成都秘密基地 TRPG 俱乐部群 (QQ)**：`691707475`
- **俱乐部网址**：[http://nogubird.top](http://nogubird.top)
- **自愿赞赏支持 (爱发电)**：[https://ifdian.net/a/nogubird](https://ifdian.net/a/nogubird)

---

## 📜 开源协议与免责声明

- 本项目基于 **[GNU General Public License v3.0 (GPL-3.0)](./LICENSE)** 开源协议发布。任何基于本项目的修改或衍生版本在对外分发时，**必须同样以 GPL-3.0 协议开源全部源码**，并**保留原作者（不咕鸟 / 哈基米德）的原始版权声明与署名**，严禁闭源套壳或抹除作者归属标识。
- 本工具仅作为本地文件管理辅助软件，与 Obsidian 及 Atlas VTT 官方无任何隶属、代理或商业授权关系。
- 用户导入本工具的一切地图与模组素材版权归原作者或出版方所有，请勿将受版权保护的第三方素材随软件打包传播或用于商业牟利。
- 本工具免费开放使用，不设付费功能锁；页面中的爱发电链接仅代表自愿、无对价的赠与支持。
