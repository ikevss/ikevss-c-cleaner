---
name: ikev-cleaner
description: C盘满了、磁盘空间不足、想清理缓存时使用。扫描 Windows 12 组占用目标（含 Installer、ProgramData、回收站，以及 Ollama/Docker/WSL/conda 等 AI 开发缓存），按「可放心清 / 需你判断 / 建议卸载」三色分级，生成网页报告，绿色项可一键移到回收站。全程只读扫描，删除前必确认，删错可从回收站恢复。
when_to_use: 用户说「磁盘满了」「C盘满了」「D盘满了」「空间不够」「帮我清理一下C盘」「清理磁盘」「清缓存」「哪些东西占地方」「看一下存储空间」「电脑空间满了」「帮我想想怎么清理」，或询问磁盘空间被谁吃了、哪些缓存能删、Windows 存储分析。英文触发词：disk cleanup、disk full、storage analysis、free up space、clear cache。不适用于问运行内存/RAM 占用高（那是内存不是硬盘）。
allowed-tools: Bash, Read, Write, Edit, Glob, Grep
node_name: C盘清理助手
---

# ikev-cleaner · C盘清理助手

> ikev-cleaner · C 盘智能清理 · 纯 Python 标准库 · 零依赖

纯 Windows 只读存储分析，交互式 HTML 报告 + 一键清理。由 [ikevss](https://github.com/ikevss) 原创开发，专为 Windows 10/11 用户设计。

---

## 目录

- [速览](#速览)
- [约束规则](#约束规则)
  - [铁律](#铁律)
  - [确认门](#️-确认门)
  - [异常处理](#异常处理)
- [执行流程](#执行流程)
  - [Step 1 快速扫描](#step-1-快速扫描可选-05s-内)
  - [Step 2 全量扫描](#step-2-全量扫描)
  - [Step 3 分析与分级](#step-3-分析与分级)
  - [Step 4 启动交互式服务](#step-4-启动交互式服务并自动打开)
  - [Step 5 摘要总结](#step-5-摘要总结)
- [附录A：分析检查清单](#附录a分析检查清单)
- [附录B：analysis JSON 模板](#附录banalysis-json-模板照此结构写)
- [FAQ](#faq)
- [依赖](#依赖)
- [长期建议](#长期建议写入报告-long_term)
- [更新日志](#更新日志)

---

| 阶段 | 谁执行 | 做什么 | 产出 |
|------|--------|--------|------|
| Step 1-2 | `scan.py` 脚本 | 只读扫描 12 组目标，算大小 | `%TEMP%\storage_scan.json` |
| Step 3 | **Agent (你)** | 读参考→探查→三灯分级→写 JSON | `%TEMP%\storage_analysis.json` |
| Step 4 | `server.py` 脚本 | 启动本地服务 → 交互式网页 | `http://127.0.0.1:端口/` |
| Step 5 | **Agent (你)** | 用 preview_url 打开 + 对话给摘要 | 浏览器预览 + 文字结论 |

> **速览**：用户说"磁盘满了" → 跑 `scan.py --quick`(0.3s) 看概况 → 需要详情再跑全量(9s) → 按[附录A](#附录a分析检查清单)模板写分析JSON → `server.py` 启动交互式服务 → **自动用 preview_url 打开** → 给用户一句话摘要。**全程只读扫描，交互式网页支持一键清理。**

---

## 约束规则

### 铁律

- **全程只读扫描。** 只能跑 `os.scandir` / `shutil.disk_usage` / 列目录。
- **删除命令只展示，不执行。** 报告里的清理命令供用户在终端确认后运行。
  即使用户在对话里说"帮我删"，也要先停下确认，不要直接代跑。
- **系统目录保护。** `C:\Windows` 除了 Installer / Temp / SoftwareDistribution
  之外不扫描不操作。
- **回收站警告。** 清空回收站前必须明确告知空间释放量。
- **长路径处理。** Windows 路径 >260 字符时使用 `\\?\` 前缀。

### ⏸️ 确认门

Step 3 完成后，**必须暂停**，向用户展示：

1. **Top 5 摘要**（表格：排名/名称/大小/分级/一句话说明）
2. **三灯汇总**（🟢 X 项约 Y GB / 🟡 X 项约 Y GB / 🔴 X 项约 Y GB）
3. **问用户**："分级结果如上，是否继续生成报告？还是需要调整？"

**用户同意后才进入 Step 4。** 如果用户要求调整，只调用户指定的项，不要推翻全部分级。

### 异常处理

| 异常场景 | 处理方式 |
|----------|----------|
| Python 未安装 | 提示用户安装 Python 3.10+：`winget install python3` 或从 python.org 下载。不要用 `python3` 命令，Windows 上是 `python` 或 `py -3`。 |
| scan.py 输出为空 | 检查 `%TEMP%\storage_scan.json` 是否存在且非空。为空则重新扫描并加 `2>&1` 捕获 stderr 排查错误。 |
| 扫描结果全 0（空盘） | 报告直接给摘要"磁盘基本为空，无需清理"。不跑 Step 3 分析。 |
| 某个 target 目录不存在 | 跳过，不给 denied。如 `C:\Windows\Installer` 在某些精简版 Windows 上不存在。 |
| server.py 端口被占用 | `server.py` 使用端口 0（随机），不会冲突。如遇异常，检查防火墙/杀毒软件是否拦截 127.0.0.1 本地回环。仅在用户要求服务模式时使用。 |
| build_report.py 写入桌面失败 | 检查桌面路径是否可写，如被 OneDrive 同步占用则改写到 `%USERPROFILE%` 或 `%TEMP%`。 |
| 浏览器打不开 | 手动复制终端输出的 URL 到浏览器。或用 `--no-browser` 参数跳过自动打开。 |
| recycle_bin 扫描为空 | 原因：普通用户无权读 `C:\$Recycle.Bin`。给提示："回收站大小无法直接读取，请右键桌面回收站查看属性"。 |
| 磁盘接近满（<1GB 可用） | 优先使用 `--quick` 模式避免扫描写出大量 JSON 占用最后空间。写 analysis JSON 时确认 `%TEMP%` 有足够空间。 |
| 权限拒绝（denied） | 扫描结果中 `denied` 标注的目录，在报告中列出并说明"可能遗漏体量"。不要尝试 `runas` 提权。 |

---

## 执行流程

### Step 1 快速扫描（可选，0.5s 内）

```bash
python scripts/scan.py --quick > %TEMP%\storage_scan.json
```

仅扫描一级子目录大小（跳过递归），大文件自动聚合显示。
适用场景：快速判断"有没有大问题"。

### Step 2 全量扫描

```bash
python scripts/scan.py > %TEMP%\storage_scan.json
```

扫描 12 组目标（详见 [references/windows.md](references/windows.md)），耗时约 9-15s（SSD）。
读不到的目录标 `denied`。
`--min-mb` 控制最小上报体积（默认 50MB），全局统一生效。

### Step 3 分析与分级

先读 [references/windows.md](references/windows.md) 了解布局规则，再读扫描 JSON。

按 **[附录A](#附录a分析检查清单)** 的 6 条检查清单逐条执行，按 **[附录B](#附录banalysis-json-模板照此结构写)** 的模板写出 analysis JSON。

核心决策规则（详见[附录A](#附录a分析检查清单)）：
- 🟢 **可自动清理** — 纯缓存/临时文件/可再生，正例：`pip Cache`，反例：`node_modules`
- 🟡 **需人工判断** — 含用户数据或需判断成本，正例：`WeChat Files`，反例：`Windows\System32`
- 🔴 **建议卸载** — 大应用/重复安装，正例：不再用的 `MobileAppEngine`，反例：`C:\Windows`
- 其他 → 不展示（归蓝色）

### Step 4 启动交互式服务并自动打开

使用 PowerShell `Start-Process` 以独立进程启动（不受 Bash 超时影响）：

```powershell
Start-Process -FilePath "python" -ArgumentList "scripts/server.py","%TEMP%\storage_analysis.json","--no-browser","--port-file","%TEMP%\storage_server_url.txt" -WindowStyle Hidden
```

启动后：
1. 等待 2 秒读取 `%TEMP%\storage_server_url.txt` 获取 URL
2. 健康检查 `GET /health` 确认服务正常
3. **用 `Start-Process` 在用户默认浏览器中打开 URL**（不要用 `preview_url`，内嵌浏览器无法正确执行交互式功能）
4. 同时可用 `preview_url` 在内嵌面板中预览（仅查看，一键清理功能需在真实浏览器中使用）

这是默认模式，交互式网页支持：
- 🟢 **一键清理全部** — 确认面板 + 逐项串行删除 + 进度反馈
- 🟢 单项移到废纸篓 / 直接删除
- 🟡 在资源管理器打开 / 安全子路径移废纸篓
- 🔴 在资源管理器打开（去卸载）
- 折叠卡片、锚点导航、命令复制

**可选：静态报告模式**（仅查看，不能操作删除）：
```bash
python scripts/build_report.py %TEMP%\storage_analysis.json %USERPROFILE%\Desktop\storage-report.html
```
纯静态只读 HTML 文件，不含删除功能。仅在用户明确要求静态报告时使用。

### Step 5 摘要总结

报告打开后，给一段结论先行的摘要：总可释放估算、最该先清的 2-3 项、风险最高的一项。细节让用户看网页。

---

## 附录A：分析检查清单

逐条执行，每完成一条在脑中打勾。

- [ ] **1. 挑 Top 5**：按 size_kb 排序全部 groups 条目，取前 5，判定类型标签。
  标签按优先级从高到低匹配，命中即停止，后面的不再考虑：

  | 优先级 | 标签 | 释义 | 判定依据 |
  |--------|------|------|----------|
  | 1 | **系统文件** | 操作系统运行依赖的核心文件与组件仓库，误删可能导致系统不稳定、功能异常或无法启动 | `C:\Windows` 下除 Temp/SoftwareDistribution 外的全部子目录, `C:\Boot`, EFI 分区, `pagefile.sys`, `hiberfil.sys` |
  | 2 | **应用程序文件** | 应用程序安装目录下的全部文件（含 exe/dll/资源/配置），删除将导致对应应用无法运行 | `C:\Program Files\*`, `C:\Program Files (x86)\*`, `%LOCALAPPDATA%\Programs\*` 下的应用目录 |
  | 3 | **虚拟机镜像** | 虚拟机/模拟器的磁盘镜像文件，删除将导致虚拟机数据完全丢失且不可恢复 | EmulatorSdk 镜像, WSL vhdx, Hyper-V 虚拟硬盘, VMware .vmdk, VirtualBox .vdi |
  | 4 | **应用数据** | 应用产生的不可再生或具有持久价值的用户个人数据，通常位于 AppData 及其子目录 | `WPS 模板`, `微信聊天记录`, `钉钉消息`, `邮箱本地数据` |
  | 5 | **应用缓存** | 面向最终用户的应用产生的可再生临时文件，删除不影响功能、不丢用户数据 | `浏览器 Cache`, `缩略图缓存`, `微信/QQ 图片缓存`, `%TEMP%\*`, Office 最近文件索引 |
  | 6 | **开发缓存** | 包管理器/构建工具/IDE 产生的可再生中间文件，删除后可通过重新下载或构建恢复 | `pip Cache`, `.npm`, `.gradle`, `.m2/repository`, `Cargo target/`, `Yarn cache`, `NuGet packages` |
  | 7 | **用户文件** | 用户主动创建/编辑/保存的个人文档、工程文件、自建图片等 | `Desktop`, `Documents`, `Pictures`, `WorkBuddy\*` 项目目录 |
  | 8 | **媒体内容** | 从网络下载或应用缓存的消费型音视频文件，常见于 Downloads/Videos/Music 及各 App 离线目录 | `Downloads` 里的 `.mp4/.mkv/.avi`, App 离线视频缓存, `Music\` |
  | 9 | **下载内容** | Downloads 目录下用户通过浏览器/下载器获取后未整理的文件（安装包、压缩包、文档等） | `Downloads\*.exe`, `Downloads\*.msi`, `Downloads\*.zip` |
  | 10 | **回收站** | Windows 回收站内容 | `C:\$Recycle.Bin`, 各盘符 `\$Recycle.Bin` |
  | 11 | **其他** | 以上均不匹配的兜底分类 | — |

  > **互斥规则**：按优先级 1→11 依次匹配，命中即停。例如：`Downloads` 下的安装包优先匹配 9（下载内容），而非 8（媒体内容）；`%TEMP%` 下的编译中间文件优先匹配 6（开发缓存），而非 5（应用缓存）。

- [ ] **2. 探查神秘大目录**：对名称含 UUID/GUID/SSID 的目录、大小 >1GB 的
  ProgramData 子目录、不明用途的隐藏目录 → `ls` 查看内部结构，查出归属。
  例：`kingsoft/wps_international/addons` 实为国际版 WPS 的冗余插件。

- [ ] **3. 三灯分类**（只分"存在清理决策"的项，正常应用/系统文件归蓝色不展示）：

  **🟢 可自动清理** — 纯缓存/临时文件/安装包残留/可再生不丢用户数据
  - ✅ 正例：`浏览器 Cache`、`%TEMP%\*`、`--updater 目录`、`pip Cache`（开发缓存可再生）、`IntelliJ IDEA caches`
  - ❌ 反例：`node_modules`（项目依赖，删了项目跑不了）、`AppData\Roaming\Microsoft`（Office 设置不可再生）、`微信聊天记录`（用户数据）
  - 必填 `trash_paths[]`、`commands[{label,cmd}]`、`kill_processes[]`。
  - ⚠️ `trash_paths` 不能为空，漏了按钮就不出现。

  **🟡 需人工判断** — 含用户数据或有判断成本
  - ✅ 正例：`WeChat Files`（聊天记录含重要数据）、`Downloads` 文件夹（可能有重要文件未整理）、`WPS 模板`（含自定义）、`VMware 虚拟机镜像`（大小巨大但可能还在用）
  - ❌ 反例：`C:\Windows\Installer` 不能手删（用 DISM 清理）、`C:\Windows\WinSxS` 不能手删（系统组件仓库）、`C:\Windows\System32` 不能手删
  - 必填 `content_profile`、`why_manual`、`disposal`、`risk`。
  - 有核实过的安全子路径时 → `trash_paths`（🟡 只能移废纸篓，永不给 rm）。
  - 目录是 App 内部格式 → `open_note` 字段说明。
  - ⚠️ 口吻中性如产品说明，不写"我发现/提醒注意"。

  **🔴 建议卸载（别手删）** — 大应用/重复安装/想卸载的项
  - ✅ 正例：不再用的 `MobileAppEngine`（7.6GB）、`EdrawSoft`（1.2GB）、`Autodesk`（2GB+）
  - ❌ 反例：`C:\Windows`（操作系统本身）、`Microsoft Office`（如果还在用）、`dotnet`（系统运行时依赖）、`Git`（开发必备工具）
  - 必填 `why_keep`、`indirect_release`（具体卸载步骤，可照做不是空话）、`app_paths[]`。
  - 不给删除按钮，只给"在资源管理器打开（去卸载）"。

- [ ] **4. 数量检查**：green+yellow+red 的总信息量应「一眼能看完」。
  如果某级超过 10 项，挑最重要的列，其余合并到 summary。

- [ ] **5. 大小字段规范**：用"约 14 GB""合计约 8.6 GB"格式。
  "约"已表示估算，不要再加"（估算）"。

- [ ] **6. 按[附录B](#附录banalysis-json-模板照此结构写)模板写出完整 analysis JSON。**
  `tier_stats` 的 green/yellow/red 必须是可解析的 GB 数字开头（如"约 27.8 GB"）。

---

## 附录B：analysis JSON 模板（照此结构写）

```json
{
  "generated_at": "2026-06-03 17:00:00",
  "scan_seconds": 9.3,
  "system": {  /* 从 scan.json 的 system 字段直接复制 */ },
  "top5": [
    {"rank": 1, "tier": "red", "size": "约 7.6 GB", "type": "应用程序文件",
     "name": "MobileAppEngine", "path": "C:\\Program Files\\MobileAppEngine",
     "note": "华为手机助手模拟器，EmulatorSdk 占 7.4 GB"}
  ],
  "green": [
    {
      "name": "WorkBuddy 桌面端更新缓存",
      "path": "C:\\Users\\xxx\\AppData\\Local\\@genieworkbuddy-desktop-updater",
      "size_estimate": "约 450 MB",
      "kill_processes": [],
      "trash_paths": ["C:\\Users\\xxx\\AppData\\Local\\@genieworkbuddy-desktop-updater"],
      "commands": [
        {"label": "PowerShell 移入回收站",
         "cmd": "Remove-Item -Path \"$env:LOCALAPPDATA\\@genieworkbuddy-desktop-updater\" -Recurse -Force"}
      ]
    }
  ],
  "yellow": [
    {
      "name": "WPS 双版本插件/模板",
      "path": "C:\\Users\\xxx\\AppData\\Roaming\\kingsoft",
      "size": "约 4.4 GB",
      "content_profile": "WPS 中文版+国际版数据。wps/addons 2.2GB，wps_international/addons 1.9GB。",
      "why_manual": "涉及两个版本的共用数据，无法自动判断主要用哪版。",
      "disposal": "只用中文版：wps_international/addons 1.9GB 可安全删除。",
      "risk": "删除 wps_international 后国际版 WPS 启动时会重新下载插件。",
      "trash_paths": ["C:\\Users\\xxx\\AppData\\Roaming\\kingsoft\\wps_international"]
    }
  ],
  "red": [
    {
      "name": "MobileAppEngine（华为手机助手）",
      "path": "C:\\Program Files\\MobileAppEngine",
      "size": "约 7.6 GB",
      "why_keep": "7.4GB 为 EmulatorSdk Android 模拟器镜像。如果不用华为手机连电脑可卸载。",
      "indirect_release": "设置→应用→已安装的应用→搜索 MobileAppEngine→卸载。释放约 7.6GB。",
      "app_paths": ["C:\\Program Files\\MobileAppEngine"],
      "auto_reclaim": "否，需手动卸载"
    }
  ],
  "denied": [],
  "summary": {
    "overview": "C 盘仅剩 4.3GB，最大占用是华为手机助手 7.6GB + WPS 数据 4.4GB。可立刻释放约 1.8GB。",
    "tier_stats": {"green": "约 1.8 GB", "yellow": "约 15.0 GB", "red": "约 12.4 GB"},
    "priority": [
      "最优先：清除更新缓存 5 项约 1.8GB，零风险",
      "其次：清理 WPS 国际版插件 1.9GB"
    ],
    "long_term": [
      "启用存储感知：设置→系统→存储→存储感知→开",
      "定期 DISM：DISM /Online /Cleanup-Image /StartComponentCleanup",
      "大文件迁移至 D 盘：D 盘还有 218GB 可用"
    ]
  }
}
```

**注意事项**：
- `system` 字段直接复制 scan.json 的 `system`，不要改动结构。
- `trash_paths` 必须是真实存在的绝对路径数组，不能为空数组。
- 🟡 项的 `trash_paths` 只放核实过安全可移的子路径（如旧备份目录），不是整个 `path`。
- 🟡 项如果没有安全子路径，`trash_paths` 留空或不写。
- `commands[].cmd` 写完整的可执行命令，用户可以直接复制到 PowerShell。

---

## FAQ

### 扫描相关

**Q: 扫描需要多久？**
A: 快速模式 `--quick` 约 0.3 秒（仅一级目录），全量扫描约 9-15 秒（SSD）。加上 `--cache` 参数后二次扫描 <0.1 秒。

**Q: 回收站扫描结果为空是怎么回事？**
A: 普通用户无权读取 `C:\$Recycle.Bin` 的内容。右键桌面回收站 → 属性，可查看各盘回收站占用大小。

**Q: 扫描会修改我的文件吗？**
A: 不会。全程只读操作（`os.scandir` + `shutil.disk_usage`），不创建、不修改、不删除任何文件。

### 清理相关

**Q: 🟢 绿色项删除后数据能恢复吗？**
A: 默认使用"移到回收站"模式（`SHFileOperationW` + `FOF_ALLOWUNDO`），可撤销。仅当你手动勾选"直接删除"选项时才是永久删除。

**Q: 点删除提示"文件正在被其他程序使用"怎么办？**
A: 说明该文件正被别的程序占用（编辑器、IDE、终端等）。关掉占用它的程序后重试，
或点"重试 N 项"。若程序一时关不掉，系统会把它登记为「下次开机自动删除」。

**Q: 点删除提示"该路径不在本次报告的白名单里"？**
A: 说明这个路径和报告里记录的不一致（常见于盘符大小写、尾反斜杠写法不同）。
刷新报告页面重新生成即可；仍然不行说明该项本就不在清理范围内。

**Q: 清理 Windows Installer 目录安全吗？**
A: 不能手动删文件，必须用 DISM 命令：`DISM /Online /Cleanup-Image /StartComponentCleanup /ResetBase`。手动删除可能导致 Windows Update 和软件卸载功能异常。

**Q: WinSxS 占了十几 GB，能删吗？**
A: **绝对不能手删。** WinSxS 是 Windows 组件存储，手动删除会导致系统不可用。可用 DISM 安全释放部分空间（通常能释放 2-5GB）。

**Q: pagefile.sys 和 hiberfil.sys 能删吗？**
A: 不能直接删。可以关闭休眠（`powercfg /hibernate off`）释放 hiberfil.sys，pagefile.sys 可在"系统属性→高级→性能设置→虚拟内存"中调整大小。

### 服务相关

**Q: server.py 启动后别人能访问我的报告吗？**
A: 不能。server.py 绑定 `127.0.0.1`（仅本机），且有七层安全校验，外部网络无法访问。

**Q: 为什么一键清理按钮在静态报告中不显示？**
A: 静态报告（`build_report.py` 生成）只展示信息，不含删除功能。需用 `server.py` 启动服务模式才能使用一键清理。这是安全设计——防止他人打开静态 HTML 误删你的文件。

### 开发相关

**Q: 需要安装什么依赖？**
A: 零依赖。仅需 Python 3.10+，全部使用标准库（`os`, `shutil`, `json`, `http.server`, `ctypes` 等）。

**Q: 支持 Windows 7 吗？**
A: 未测试。开发目标为 Windows 10/11。Win7 上 `os.scandir` 可能不可用（Python 3.5 才加入）。

---

## 依赖

- Python 3.10+ (纯标准库，零 pip install)
- Windows 10 / 11（Windows 7 未测试）

## 平台状态

- **Windows 10/11**：完整实现并实测（扫描/报告/一键删除全验证）。
- 覆盖 12 组扫描目标：用户目录、AppData、Downloads、Program Files、Installer、ProgramData、回收站、Windows Temp、SoftwareDistribution、开发缓存 × 16 种、系统文件检测。WinSxS 组件存储**不扫描**（绝不能手删），只在长期建议里给 DISM 命令。

## 与社区版 storage-analyzer 的差异

| 维度 | 社区版 | ikev-cleaner |
|------|--------|--------------|
| 平台 | macOS + Windows | Windows only |
| 扫描目标 | 7 组 (Win) | 12 组 + dev_caches |
| macOS 代码 | ~150 行 | 0 行 |
| 盲区 | ~65 GB | 已覆盖 |
| --quick 模式 | 无 | 有 |
| --cache 缓存 | 无 | 有 |
| 健康检查 | 无 | GET /health |
| 长路径处理 | 无 | `\\?\` 前缀 |
| 回收站查询 | 无 | Windows API |
| hiberfil/pagefile | 未检测 | 已检测 |
| AI 开发缓存 | 未覆盖 | Ollama / Docker / WSL / conda / HuggingFace |
| 安全校验层数 | 3 层 | 7 层 |
| 确认门机制 | 无 | 有（Step 3 强制暂停） |
| 标签体系 | 3 级 | 11 种互斥标签 + 正反例 |

## 长期建议（写入报告 long_term）

- Windows 自带：`cleanmgr`(磁盘清理)、存储感知(设置→系统→存储)
- DISM 清理：`DISM /Online /Cleanup-Image /StartComponentCleanup /ResetBase`
- 第三方工具：WizTree（免费）、SpaceSniffer（免费）、TreeSize
- 大文件迁移至 D/E 盘；休眠关闭：`powercfg /hibernate off`
- 聊天软件缓存：微信/企微/钉钉定期在 App 内清理

## 更新日志

### v1.8.1 — 渠道与仓库信息更新 (2026-12-15)

- 仓库描述与 Topics 更新为新品牌与搜索向文案
- 推广渠道清单同步到当前版本（官网、报告页、skills.sh 均已核对可访问）

### v1.8.0 — 报告页改版 + GitHub 入口 + 升级提示 (2026-12-15)

- 报告页换成官网同款白底 / 黑色主按钮 / 浅灰卡片风格，品牌统一为 `ikev-cleaner`
- 报告页侧边栏底部、手机顶栏新增 GitHub 仓库入口
- 打开报告时对比 GitHub 最新 Release：有新版本会在左下角提示，可点「去升级」
- 版本号由 `_meta.json` 注入报告页，无需手动同步

### v1.5.0 — 品牌简化 + 面向小白用户重写 (2026-12-15)

- 技能品牌名从 `ikevss-c-cleaner` 简化为 **`ikev-cleaner`**（仓库名与安装命令不变）
- 元信息改用 Anthropic 官方标准字段：`name` / `description` / `when_to_use` / `allowed-tools`
- `description` + `when_to_use` 合计 393 字符（官方上限 1536）
- README 全面重写：3 步安装引导、场景表、安全说明表格、Star 引导
- 官网升级：新品牌名、面向小白的 Hero、Star 引导区块

### v1.4.0 — 删除功能修复 (2026-12-15)

修复「点击删除无法删除」的一组问题，实测回归 21 项断言全绿。

**修复**：
- 批量删除不再整批回滚：原先一条不合格整请求 403，且已删的路径也不算数，
  用户看到的是「点了完全没反应」。现在逐条处理并返回每条结果
- 批量结果行 id 错位（前端核心 bug）：弹窗行 id 用可清理项序号，
  执行时却用 `DATA.green` 下标查找元素 → ✓/✗ 落不到任何行上，点了没反馈
- 白名单路径比较改为不区分大小写（Windows 语义），尾反斜杠一并处理
- 移除「降级即永久删除」隐患：原先回收站失败码 120/124 会静默永久删除，
  现改为提示手动处理，不替用户做不可逆决定
- 占用中的文件改为登记为「下次开机自动删除」（`MoveFileExW` + `MOVEFILE_DELAY_UNTIL_REBOOT`）

**新增**：
- 错误信息全部中文人话（如「文件正在被其他程序使用，关掉占用它的程序后重试」）
- 批量结果区分成功/部分完成/全部失败，逐条列原因 + 「重试 N 项」按钮
- 路径越界双重校验：规范化路径 + `realpath` 解析后

**安全**：七层校验逻辑不变，批量容错只作用于「哪些条目执行」，不放松任何一条校验。

### v1.3.0 — AI 开发缓存扩展 + 缺陷修复 (2026-12-15)

**新增**：
- 开发缓存新增 4 类 AI 开发大头：Ollama 模型（`~/.ollama`）、Docker 虚拟磁盘
  （`%LOCALAPPDATA%\Docker\wsl\*\ext4.vhdx`）、WSL 发行版磁盘
  （`%LOCALAPPDATA%\Packages\*\LocalState\ext4.vhdx`）、conda 包缓存（`~\*conda3\pkgs`）
- 扫描器支持通配路径与单文件（`.vhdx` 是单个大文件）
- 补齐 MIT `LICENSE` 文件 + 新增 `CHANGELOG.md`

**修复**：
- `--include-hidden` 定义了但从未使用（隐藏目录本就在范围内），改为显式标注保留兼容
- 扫描目标自带的体积阈值（floor）是死代码，实际被全局 `--min-mb` 覆盖，现统一由 `--min-mb` 控制

**文档**：
- 修正「覆盖 WinSxS」的错误说法：该目录**从不扫描**（绝不能手删），只在长期建议里给 DISM 命令
- 开发缓存数量由 12 种更新为 16 种

### v1.2.0 — 报告视觉重设计 (2026-08-14)

基于 /idesign 对报告模板进行视觉重设计，参考现代 SaaS 浅色风格。

**视觉改动**：
- 新基调：浅蓝灰 #F4F7FA 背景 + 白色卡片 + 亮蓝 #0456FC 强调色
- 三灯分级改为克制呈现：色点 + 浅底徽章 + 顶部小图标，移除左侧 4px 彩色边条
- 侧边栏升级：亮蓝 logo + 图例色点导航 + 选中浅蓝 pill
- 图标全面替换为内联 SVG（check/alert/trash/导航）
- 磁盘状态条细化为 12px 圆角分段条，移除加载 width 动画
- 进度条改 transform scaleX 动画（避免 layout thrash）
- 命令块深蓝黑底 + 亮蓝复制按钮
- 通过 idesign 机械检测（0 findings）

**报告模板**：report_template.html 视觉层重写，功能/JS 逻辑 100% 保留。

### v1.1.0 — 交互设计精炼 (2026-07-30)

基于 `/idesign` 系列命令对报告模板进行多轮设计优化。

**设计改进**：
- 视觉做减法：移除卡片圆角（`border-radius`）、移除单侧 3px 彩色边框（改为 `inset box-shadow`）、移除悬停阴影和 `translateY` 动效
- 布局居中：`.app` 增加 `max-width: 1200px; margin: 0 auto`，内容区不再左贴边
- 间距节奏统一：增大磁盘卡片/总结卡片的 padding，分区间距从 32→40px，清单项行高从 12→14px
- 三灯卡片改用 1px 栅格线分隔（`gap: 1px; background: var(--line)`），视觉更干净
- 字号微调：数据数值 18→20px，正文基准 14px，行高 1.6→1.55
- 色彩克制：图例文字色从 `--sub` 降为 `--muted`，色块从 10×10→12×12px
- 键盘可访问性完成：Escape 关闭模态框、展开卡片支持 Enter/Space、模态框焦点管理
- 弃用 API 替换：`escape()`/`unescape()` → `TextEncoder`/`TextDecoder`
- 品牌一致性：title/h1/footer 统一为 ikevss

**报告模板**：`report_template.html` 从 926 行重构为 962 行，Nielsen 启发式评分从 21/40 提升至 ~30/40。

### v1.0.0 — 首发 (2026-07-30)

作为 ikevss 系列工具正式发布。基于对社区版 storage-analyzer 的逆向分析和质量审查后，重构为原创独立技能。

**核心特性**：
- 12 组扫描目标，覆盖率 ~90%（vs 社区版 ~35%）
- 快速模式 `--quick`（0.3s）+ 24h 缓存
- 11 种互斥标签体系（含优先级链 + 正反例）
- 三灯分级（🟢可自动清 / 🟡需判断 / 🔴建议卸载）
- 交互式 HTML 报告 + 本地 HTTP 服务一键清理
- 七层安全校验（Content-Length → Host → JSON → Token → 白名单 → 路径 → 根目录）
- 确认门机制：Step 3 强制暂停，用户批准后才生成报告
- 9 场景异常处理表 + FAQ

**技术栈**：
- 纯 Python 3.10+ 标准库，零第三方依赖
- `scan.py`（384 行）：只读扫描器，14 个函数
- `server.py`（408 行）：HTTP 服务 + 删除 API，10 个函数
- `build_report.py`（101 行）：静态报告生成 + JSON 验证
- `report_template.html`（926 行）：交互式前端界面

**目录结构**：
```
ikevss-c-cleaner/
├── SKILL.md                      # Skill 定义（本文件）
├── README.md                     # 用户手册
├── _meta.json                    # 版本元数据
├── scripts/
│   ├── scan.py                   # 只读扫描器
│   ├── build_report.py           # 报告生成器
│   └── server.py                 # HTTP 服务
├── assets/
│   └── report_template.html      # 交互式 HTML 模板
└── references/
    ├── index.md                  # 参考文档导航
    └── windows.md                # Windows 数据布局参考
```
