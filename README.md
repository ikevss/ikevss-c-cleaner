<p align="center">
  <img src="docs/assets/illustration-1-disk-sweep.svg" width="140" alt="">
</p>

<h1 align="center">ikev-cleaner · C盘清理助手</h1>

<p align="center">
  <b>电脑空间满了？让 AI 帮你看一眼，告诉你哪些能删、哪些别碰。</b>
</p>

<p align="center">
  <a href="#怎么用"><b>🚀 怎么用（3 步）</b></a> ·
  <a href="#它能帮我做什么"><b>💡 能帮我做什么</b></a> ·
  <a href="#安全吗"><b>🔒 安全吗</b></a> ·
  <a href="https://ikevss.github.io/ikevss-c-cleaner/">🌐 官网</a>
</p>

<p align="center">
  <a href="https://www.skills.sh/ikevss/ikevss-c-cleaner/ikev-cleaner"><img src="https://www.skills.sh/b/ikevss/ikevss-c-cleaner/ikev-cleaner" alt="skills.sh"></a>
  <a href="https://github.com/ikevss/ikevss-c-cleaner/stargazers"><img src="https://img.shields.io/github/stars/ikevss/ikevss-c-cleaner?style=social" alt="GitHub stars"></a>
  <img src="https://img.shields.io/badge/平台-Windows_10%2F11-blue?style=flat" alt="Windows">
  <img src="https://img.shields.io/badge/难度-小白友好-brightgreen?style=flat" alt="小白友好">
  <img src="https://img.shields.io/badge/依赖-零_纯标准库-green?style=flat" alt="零依赖">
  <img src="https://img.shields.io/badge/协议-MIT-lightgrey?style=flat" alt="MIT">
</p>

***

## 你可能遇到过这个

C 盘弹窗说空间不够了。打开一看，几百 G 的硬盘只剩十几个 G。

你不知道空间被谁吃了，也不敢乱删——万一把重要文件删了呢。于是关掉弹窗，过两天它又来。

**其实是这些东西在偷偷长大：** AI 工具留下的缓存（npm 包、pip 下载、浏览器内核）、几十个应用的更新残留、还有 Ollama 模型、Docker 和 WSL 的虚拟磁盘。它们散落在硬盘各个角落，加起来能占几十 G，但你根本不知道它们在哪。

**ikev-cleaner 就是来解决这件事的**：装好后跟 AI 说一句话，它帮你把整个 C 盘扫一遍，**用三种颜色告诉你什么能删、什么要想一想、什么绝对别碰**。

***

## 怎么用（3 步）

> 前提：你电脑上已经有 AI 助手。

### 支持哪些 AI 助手

以下都可以（只要它支持 Agent Skills 就行）：

**Claude Code** · **Cursor** · **Trae** · **WorkBuddy** · **豆包** · **千问** · **Qoder** · **OpenCode** · **Codex** · **Windsurf** · 以及其他兼容 Agent Skills 标准的工具

> 装好后，技能在 AI 里叫 **`ikev-cleaner`**。跟 AI 说「帮我清理一下 C 盘」就能触发。

### 第 1 步：装（一条命令）

把这个仓库地址发给 AI 助手，让它帮你装：

```
帮我在 Claude Code 中安装 ikev-cleaner 这个技能，用这个命令：npx skills add ikevss/ikevss-c-cleaner
```

<details>
<summary>不想用 AI 装？自己敲一条命令也行</summary>

```bash
npx skills add ikevss/ikevss-c-cleaner
```

或者手动下载：

```bash
git clone https://github.com/ikevss/ikevss-c-cleaner.git %USERPROFILE%\.claude\skills\ikevss-c-cleaner
```
</details>

### 第 2 步：说一句话

在 AI 助手里输入：

```
帮我清理一下 C 盘
```

### 第 3 步：照着报告点

十几秒后，浏览器自动打开一份报告。你会看到：

- 最上面一条**彩色进度条**——绿色是可自动清的，黄色要想一想，红色别碰
- 下面每一条都写清楚了：**这是什么、多大、为什么能删**
- 绿色的项，点一下 **「移到回收站」** 就清掉了

***

## 它能帮我做什么

| 你遇到的情况 | 它会怎么做 |
|---|---|
| C 盘满了，不知道谁吃的 | 全盘扫描，按占用大小排序，直接告诉你哪几个最占地 |
| 想清但怕删错 | 三色分级：绿色的放心删，黄色的告诉你里面是什么，红的只给「打开文件夹」让你走正规卸载 |
| 装了一堆 AI 工具，缓存爆了 | 专门覆盖 Ollama 模型、Docker 镜像、WSL 虚拟磁盘、conda、npm、pip、Playwright 等 16 种开发缓存 |
| 想长期保持干净 | 报告底部给出 Windows 存储感知、DISM 清理、迁移大文件到 D 盘等一次性优化建议 |
| 文件正被占用删不掉 | 自动登记为「下次开机删除」，不用你手动去折腾 |

***

## 安全吗

**能放心用。** 这个工具的设计前提就是「普通人也能安全用」：

| 环节 | 保护措施 |
|---|---|
| 扫描 | **全程只读**，一个字节都不改、不删、不动你的文件 |
| 分级 | 红色的项**根本不给删除按钮**，只给「在资源管理器打开」 |
| 删除 | 默认**移到回收站**而不是永久删除——后悔了随时能拖回来 |
| 服务 | 本地服务只绑定 `127.0.0.1`，**外部网络访问不到**，还有 7 层校验挡住越界删除 |

> ⚠️ 一句话前提：**只删「缓存」类文件**。你的文档、照片、项目代码都不会被自动处理，黄色项永远由你自己决定。

***

## 给开发者看

- 纯 Python 3.10+ **标准库**，零第三方依赖，不需要 `pip install` 任何东西
- Windows 10 / 11 实测，Linux/macOS 不适用（用了 Windows Shell API 回收站机制）
- 扫描 12 组目标，开发缓存 16 种
- 详细的分级规则见 [SKILL.md](SKILL.md)，Windows 目录布局见 [references/windows.md](references/windows.md)
- 更新日志见 [CHANGELOG.md](CHANGELOG.md)

***

## ⭐ 帮个忙

如果它帮你省下了一次「磁盘满了」的崩溃时刻，**点一下 Star** ⭐

这不只是个数字——它会让我知道这个工具真的帮到人了，也就更有动力继续维护、继续加新功能（比如手机照片清理、D 盘体检、开机自启清理）。

<a href="https://github.com/ikevss/ikevss-c-cleaner/stargazers">
  <img src="https://img.shields.io/github/stars/ikevss/ikevss-c-cleaner?style=for-the-badge&label=⭐%20点个Star支持我" alt="Star">
</a>

**遇到问题或者想要新功能？** 提 [Issue](https://github.com/ikevss/ikevss-c-cleaner/issues) 就行，不用客气。

***

## 目录结构

```
ikev-cleaner/
├── SKILL.md                      # 技能定义（AI 看的操作手册）
├── README.md                     # 本文件（你看的）
├── LICENSE                       # MIT 许可证
├── CHANGELOG.md                  # 更新日志
├── _meta.json                    # 版本元信息
├── scripts/
│   ├── scan.py                   # 只读扫描器
│   ├── build_report.py           # 报告生成器
│   └── server.py                 # 本地服务 + 删除接口
├── assets/
│   └── report_template.html      # 交互式报告模板
├── docs/
│   ├── index.html                # 官网首页
│   └── assets/                   # 官网素材
└── references/
    ├── index.md                  # 参考文档导航
    └── windows.md                # Windows 目录布局参考
```

***

## 许可证

MIT License · Copyright © 2026 [ikevss](https://github.com/ikevss)

## 联系

📮 [ihuass@agent.qq.com](mailto:ihuass@agent.qq.com)
