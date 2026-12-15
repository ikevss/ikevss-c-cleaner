# 更新日志

本项目遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循[语义化版本](https://semver.org/lang/zh-CN/)。

## [未发布]

## [1.3.0] - 2026-12-15

### 新增

- 开发缓存新增 4 类 AI 开发大头：**Ollama 模型**（`~/.ollama`）、**Docker 虚拟磁盘**
  （`%LOCALAPPDATA%\Docker\wsl\*\ext4.vhdx`）、**WSL 发行版磁盘**
  （`%LOCALAPPDATA%\Packages\*\LocalState\ext4.vhdx`）、**conda 包缓存**（`~\*conda3\pkgs`）。
- 扫描器支持通配路径与单文件（`.vhdx` 是单个大文件，不再按目录处理）。
- 补齐 MIT `LICENSE` 文件（README 一直声明 MIT，仓库内此前没有许可证文件）。
- 新增 `CHANGELOG.md`。

### 修复

- `--include-hidden` 参数定义了但从未被使用（隐藏目录本来就在扫描范围内）。
  现改为显式标注「保留兼容、无额外效果」，避免误导。
- 每个扫描目标自带的体积阈值（floor）是死代码，实际被全局 `--min-mb` 覆盖。
  现统一由 `--min-mb` 控制，行为不变。

### 文档

- 修正「覆盖 WinSxS」的错误说法：WinSxS 组件存储**从不扫描**（绝不能手删），
  只在长期建议中给出 DISM 命令。涉及 `SKILL.md`、`references/windows.md`、
  `references/index.md`、`scripts/scan.py` 注释。
- 开发缓存数量由 12 种更新为 16 种。

## [1.2.0] - 2026-08-14

报告视觉重设计，参考现代 SaaS 浅色风格。功能与 JS 逻辑完全保留。

### 变更

- 新基调：浅蓝灰 `#F4F7FA` 背景 + 白色卡片 + 亮蓝 `#0456FC` 强调色。
- 三灯分级改为克制呈现：色点 + 浅底徽章 + 顶部小图标，移除左侧 4px 彩色边条。
- 侧边栏升级：亮蓝 logo + 图例色点导航 + 选中浅蓝 pill。
- 图标全部替换为内联 SVG（check / alert / trash / 导航）。
- 磁盘状态条改为 12px 圆角分段条，移除加载 width 动画。
- 进度条改 `transform: scaleX` 动画，避免 layout thrash。
- 命令块改为深蓝黑底 + 亮蓝复制按钮。

## [1.1.0] - 2026-07-30

交互设计精炼。

### 变更

- 视觉做减法：移除卡片圆角、单侧彩色边框、悬停阴影与 `translateY` 动效。
- 布局居中：内容区 `max-width: 1200px`，不再左贴边。
- 间距与字号统一：分区间距 32→40px，清单项行高 12→14px，数据数值 18→20px。
- 三灯卡片改用 1px 栅格线分隔。
- 键盘可访问性：Escape 关闭模态框、展开卡片支持 Enter/Space、模态框焦点管理。
- 弃用 API 替换：`escape()` / `unescape()` → `TextEncoder` / `TextDecoder`。
- 品牌一致性：title / h1 / footer 统一为 ikevss。

## [1.0.0] - 2026-07-30

首发。基于对社区版 storage-analyzer 的分析，重构为原创独立技能。

### 新增

- 12 组扫描目标，覆盖率约 90%（社区版约 35%）。
- 三灯分级：🟢 可自动清 / 🟡 需判断 / 🔴 建议卸载。
- 交互式 HTML 报告 + 本地 HTTP 服务一键清理（默认进回收站，可撤销）。
- 七层安全校验：Content-Length → Host → JSON → Token → 白名单 → 路径 → 根目录。
- 确认门机制：分析完成后强制暂停，用户批准才生成报告。
- 快速模式 `--quick` 与 24 小时缓存 `--cache`。
- 11 种互斥标签体系、9 场景异常处理表与 FAQ。
