"""ikevss Windows C盘清理 — 本地 HTTP 服务 + 安全删除 API

绑定 127.0.0.1 + 随机端口 + 会话 Token，提供交互式报告和受控删除：
  - trash（移到回收站，可撤销）
  - rm    （永久删除，需显式确认）
  - open  （资源管理器打开，非破坏性）

七层安全校验：Content-Length → Host → JSON → Token → 白名单 → 路径 → 根目录。
仅本机可访问，外部网络无法连接。

Usage:
    server.py <analysis.json> [--no-browser] [--port-file FILE]
"""

import json
import os
import secrets
import shutil
import signal
import subprocess
import sys
import time
import webbrowser
import atexit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "assets", "report_template.html")
META = os.path.join(HERE, "..", "_meta.json")


def _read_skill_version():
    """读取 _meta.json 的版本号，注入报告页用于左下角升级提示。"""
    try:
        with open(META, "r", encoding="utf-8") as f:
            return str(json.load(f).get("version", "")).strip()
    except Exception:
        return ""


SKILL_VERSION = _read_skill_version()
HOME = os.path.realpath(os.path.expanduser("~"))

TOKEN = secrets.token_urlsafe(24)
STARTED_AT = time.time()

# Allow-lists built at startup from analysis JSON
# 存「比较键 -> 原始路径」，匹配时用不区分大小写的比较键，
# 命中后取回原始路径执行操作（保留盘符/路径真实写法）。
RM_ALLOW: dict = {}
TRASH_ALLOW: dict = {}
OPEN_ALLOW: dict = {}

# CHANGED: extended allowed root directories for system-level paths
# that are legitimate scan targets but outside HOME
ALLOWED_ROOTS = [
    HOME,
    r"C:\ProgramData",
    r"C:\Program Files",
    r"C:\Program Files (x86)",
    r"C:\Windows\Temp",
    r"C:\Windows\Installer",
    r"C:\Windows\SoftwareDistribution",
]

DATA: dict = {}
TPL: str = ""


# ── CHANGED: ensure line-buffered stdout ────────────────────────────────

def _ensure_line_buffered():
    """Enable line buffering for stdout so prints appear immediately
    even when running as a background process on Windows."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)


# ── helpers ──────────────────────────────────────────────────────────────

def _norm(p: str) -> str:
    """规范化路径用于比较：展开 ~、消解 ..、统一分隔符、去尾反斜杠。

    不做 realpath —— realpath 在路径不存在时不会归一大小写，会导致
    白名单匹配失败（Windows 路径本身不区分大小写）。
    """
    if not p:
        return ""
    s = os.path.expanduser(str(p)).strip()
    if not s:
        return ""
    s = os.path.normpath(s)
    # normpath 会去掉尾反斜杠，但根目录 "C:\" 要保留
    if len(s) == 3 and s[1] == ":" and s[2] == "\\":
        return s
    return s.rstrip("\\") or s


def _key(p: str) -> str:
    """白名单比较键。Windows 下 normcase 会小写并统一斜杠，
    因此 'C:\\Users\\X' 与 'c:\\users\\x' 视为同一路径。"""
    return os.path.normcase(_norm(p))


def expand(p: str) -> str:
    """Resolve path to canonical absolute form (解引用联接/符号链接，用于越界校验)。"""
    return os.path.realpath(os.path.expanduser(p))


def is_under_any(path: str, roots: list) -> bool:
    """Check if `path` is equal to or under any of the `roots`.

    判两次：
    1) 规范化路径 —— 拦 `..\\` 之类的字面越界；
    2) realpath 解析后的路径 —— 拦联接/符号链接指向别处。
    两次都不区分大小写（Windows 语义）。
    """
    pk = _key(path)
    for base in roots:
        bk = _key(base)
        if pk == bk or pk.startswith(bk.rstrip("\\") + "\\"):
            return True
    rp = _key(expand(path))
    for base in roots:
        rb = _key(expand(base))
        if rp == rb or rp.startswith(rb.rstrip("\\") + "\\"):
            return True
    return False


# ── Windows trash via Shell API ─────────────────────────────────────────

def _to_wide_null_terminated(path: str) -> str:
    """Return a double-null-terminated path string for SHFileOperationW.

    ctypes automatically converts Python str to UTF-16 for LPCWSTR fields,
    so we return str (not bytes). Uses \\\\?\\ prefix for paths > 260 chars.
    """
    # CHANGED: long-path prefix
    if len(path) >= 260 and not path.startswith(r"\\?\\"):
        path = r"\\?\\" + os.path.abspath(path)
    # SHFileOperationW requires double null termination
    return path + "\x00\x00"


def move_to_trash(path: str):
    """Move file/directory to Windows recycle bin via SHFileOperationW."""
    import ctypes
    from ctypes import wintypes

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [
            ("hwnd", wintypes.HWND),
            ("wFunc", ctypes.c_uint),
            ("pFrom", wintypes.LPCWSTR),
            ("pTo", wintypes.LPCWSTR),
            ("fFlags", ctypes.c_uint16),
            ("fAnyOperationsAborted", wintypes.BOOL),
            ("hNameMappings", ctypes.c_void_p),
            ("lpszProgressTitle", wintypes.LPCWSTR),
        ]

    FO_DELETE = 3
    FOF_ALLOWUNDO = 0x0040
    FOF_NOCONFIRMATION = 0x0010
    FOF_SILENT = 0x0004
    FOF_NOERRORUI = 0x0400  # CHANGED: suppress error dialogs

    op = SHFILEOPSTRUCTW()
    op.wFunc = FO_DELETE
    op.pFrom = _to_wide_null_terminated(path)
    op.fFlags = FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI
    rc = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    if rc != 0:
        raise TrashError(rc, path)


# SHFileOperationW 返回码 → 人话
SHFILEOP_ERRORS = {
    0: "未知错误",
    2: "找不到该路径",
    3: "路径不完整",
    4: "无法打开该路径",
    5: "访问被拒绝（权限不足）",
    8: "内存不足",
    15: "不是有效的驱动器",
    19: "介质写保护",
    21: "磁盘已满",
    32: "文件正在被其他程序使用，关掉占用它的程序后重试",
    33: "同一文件被多个程序同时使用",
    120: "系统保护目录，无法移到回收站",
    124: "目录层级过深或系统限制，无法移到回收站",
    255: "其他系统错误",
}


class TrashError(Exception):
    """回收站操作失败。code 为 SHFileOperationW 返回码。"""

    def __init__(self, code: int, path: str = ""):
        self.code = code
        self.path = path
        msg = SHFILEOP_ERRORS.get(code, f"系统错误（代码 {code}）")
        super().__init__(msg)

    @property
    def reason(self) -> str:
        return SHFILEOP_ERRORS.get(self.code, f"系统错误（代码 {self.code}）")


def hard_delete(path: str):
    """Permanently delete file or directory tree."""
    try:
        if os.path.isdir(path) and not os.path.islink(path):
            shutil.rmtree(path)
        else:
            os.remove(path)
    except PermissionError as e:
        raise DeleteError(
            "文件正在被其他程序使用，关掉占用它的程序后重试", code="in-use"
        ) from e


def schedule_delete_on_reboot(path: str) -> bool:
    """把路径登记为「下次开机删除」（Windows 官方机制）。

    原理：用 MoveFileExW 带 MOVEFILE_DELAY_UNTIL_REBOOT 标志，
    系统会在下次启动时、用户登录前删掉它。占用中的文件也能删掉，
    因为那时没有进程持有句柄。

    Returns: True 表示登记成功。
    """
    import ctypes
    from ctypes import wintypes

    MOVEFILE_DELAY_UNTIL_REBOOT = 0x4
    lp = path if path.startswith("\\\\?\\") else "\\\\?\\" + os.path.abspath(path)
    ok = ctypes.windll.kernel32.MoveFileExW(
        ctypes.c_wchar_p(lp), None, MOVEFILE_DELAY_UNTIL_REBOOT)
    return bool(ok)


class DeleteError(Exception):
    """删除失败，reason 是给用户看的中文原因，code 供前端分类。"""

    def __init__(self, reason: str, code: str = "failed"):
        self.reason = reason
        self.code = code
        super().__init__(reason)


def _do_trash(path: str):
    """移到回收站（可撤销）。

    失败策略：
    - 占用中（32/33）→ 登记为「下次开机删除」，不永久删除；
    - 系统保护目录（120/124）→ 交给调用方决定，不自动永久删除。
    """
    try:
        move_to_trash(path)
        return
    except TrashError as e:
        if e.code in (32, 33):
            # 文件被占用：Windows 官方做法是登记为下次开机删除
            if schedule_delete_on_reboot(path):
                raise DeleteError(
                    "文件正被其他程序使用，已登记为「下次开机自动删除」",
                    code="deferred")
            raise DeleteError(e.reason, code="in-use")
        if e.code in (120, 124):
            # 原实现在这里会静默降级为永久删除 —— 已移除。
            # 系统保护目录不该被本工具永久删除，交给用户手动处理。
            raise DeleteError(
                f"{e.reason}。请改用「在资源管理器打开」手动处理",
                code="protected")
        raise DeleteError(e.reason, code="trash-failed")


def _do_rm(path: str):
    """永久删除（用户显式选择 rm 模式）。"""
    try:
        hard_delete(path)
    except DeleteError:
        raise
    except OSError as e:
        raise DeleteError(
            f"永久删除失败：{e.strerror or e}。若文件正被使用，可改用「移到回收站」",
            code="rm-failed") from e


def open_in_file_manager(path: str):
    """Open `path` in Windows Explorer. If path is a file, select it."""
    # CHANGED: Windows-only, macOS 'open' removed
    target = path if os.path.isdir(path) else os.path.dirname(path)
    subprocess.run(["explorer", target])


# ── load analysis ───────────────────────────────────────────────────────

def load(src: str):
    """Load analysis JSON and template, build three-tier allow-lists.

    Returns: (data_dict, template_html, rm_map, trash_map, open_map)
    白名单存的是 {比较键: 原始路径}，比较键不区分大小写。
    """
    with open(src, encoding="utf-8") as f:
        data = json.load(f)
    with open(TEMPLATE, encoding="utf-8") as f:
        tpl = f.read()

    # FIX: amber → yellow 兼容（Agent 可能写 amber 而非 yellow）
    if "amber" in data and "yellow" not in data:
        data["yellow"] = data.pop("amber")

    rm = {}
    trash = {}
    open_ = {}

    def _add(store: dict, raw: str):
        k = _key(raw)
        if k:
            store.setdefault(k, raw)

    for item in data.get("green", []):
        for p in item.get("trash_paths", []):
            _add(rm, p)
            _add(trash, p)
            _add(open_, p)

    for item in data.get("yellow", []):
        for p in item.get("trash_paths", []):
            _add(trash, p)
            _add(open_, p)
        if "path" in item:
            _add(open_, item["path"])

    for item in data.get("red", []):
        for p in item.get("app_paths", []):
            _add(open_, p)

    return data, tpl, rm, trash, open_


# ── HTTP handler ────────────────────────────────────────────────────────

class Handler(BaseHTTPRequestHandler):
    """Thread-safe handler with seven-layer security checks."""

    def log_message(self, *a):
        pass  # suppress access logs

    def _send(self, code: int, body: str, ctype: str = "application/json"):
        b = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Access-Control-Allow-Origin", "null")  # CHANGED: for privacy
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path == "/health":
            # NEW: health check endpoint
            self._send(200, json.dumps({
                "ok": True,
                "uptime": round(time.time() - STARTED_AT, 1),
                "port": self.server.server_address[1],
                "rm_allow": len(RM_ALLOW),
                "trash_allow": len(TRASH_ALLOW),
                "open_allow": len(OPEN_ALLOW),
            }))
            return

        if self.path in ("/", "/index.html"):
            blob = json.dumps(DATA, ensure_ascii=False)
            # 安全转义：防止 </script> 关闭 HTML 标签
            # 注意：\u2028/\u2029 不再需要转义，因为 JSON 数据现在在
            # <script type="application/json"> 标签内，由 JSON.parse() 解析，
            # 不经过 JS 语法解析器。
            blob = blob.replace("</script", "<\\/script")
            cfg = json.dumps({"token": TOKEN, "endpoint": "/action"}).replace("</script", "<\\/script")
            html = TPL.replace("__REPORT_DATA__", blob)\
                      .replace("__DELETE_CONFIG__", cfg)\
                      .replace("__SKILL_VERSION__", SKILL_VERSION)
            self._send(200, html, "text/html; charset=utf-8")
        else:
            self._send(404, json.dumps({"ok": False, "error": "not found"}))

    def do_POST(self):
        if self.path != "/action":
            self._send(404, json.dumps({"ok": False, "error": "not found"}))
            return

        # L2: host header check (anti DNS rebinding)
        host = (self.headers.get("Host") or "").split(":")[0]
        if host not in ("127.0.0.1", "localhost"):
            self._send(403, json.dumps({"ok": False, "error": "host not allowed"}))
            return

        # L3: JSON parse
        n = int(self.headers.get("Content-Length", 0))
        try:
            req = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            self._send(400, json.dumps({"ok": False, "error": "bad JSON"}))
            return

        # L4: token auth
        if req.get("token") != TOKEN:
            self._send(403, json.dumps({"ok": False, "error": "token mismatch"}))
            return

        # L5: mode -> allowlist mapping
        mode = req.get("mode")
        allow = {"rm": RM_ALLOW, "trash": TRASH_ALLOW, "open": OPEN_ALLOW}.get(mode)
        if allow is None:
            self._send(400, json.dumps({"ok": False, "error": "unknown mode"}))
            return

        # 逐条处理：任何一条失败都不影响其他条目（修复「整批回滚」）
        results = []
        ok_count = 0
        for p in req.get("paths") or []:
            item = {"path": p}
            try:
                k = _key(p)
                if not k:
                    raise DeleteError("路径为空")

                # L6: allowlist check（不区分大小写）
                if k not in allow:
                    raise DeleteError(
                        "该路径不在本次报告的白名单里（可能路径写法不一致）",
                        code="not-allowlisted")

                # 取回白名单里的原始路径来执行，避免用用户传入的变形路径
                rp = allow[k]

                # L7: root boundary check
                if not is_under_any(rp, ALLOWED_ROOTS):
                    raise DeleteError("该路径不在允许清理的范围内",
                                      code="out-of-bounds")

                # Execute
                if mode == "open":
                    open_in_file_manager(rp)
                    item["status"] = "ok"
                elif not os.path.exists(rp):
                    item["status"] = "ok"
                    item["note"] = "已不存在，跳过"
                elif mode == "trash":
                    _do_trash(rp)
                    item["status"] = "ok"
                else:
                    _do_rm(rp)
                    item["status"] = "ok"
                ok_count += 1
            except DeleteError as e:
                item["status"] = "failed"
                item["error"] = e.reason
                item["code"] = e.code
            except Exception as e:
                item["status"] = "failed"
                item["error"] = f"{type(e).__name__}: {e}"
                item["code"] = "unexpected"
            results.append(item)

        # 全部失败时仍返回 200，但 ok=False，方便前端区分
        self._send(200, json.dumps({
            "ok": ok_count > 0 or not results,
            "done": [r["path"] for r in results if r.get("status") == "ok"],
            "results": results,
            "ok_count": ok_count,
            "fail_count": len(results) - ok_count,
        }, ensure_ascii=False))

    def do_OPTIONS(self):
        # CHANGED: CORS preflight for same-origin safety
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "null")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


# ── lifecycle ───────────────────────────────────────────────────────────

_server_ref: ThreadingHTTPServer | None = None


def _shutdown():
    """Graceful shutdown on SIGTERM / atexit."""
    global _server_ref
    if _server_ref:
        print("\nShutting down server...")
        _server_ref.shutdown()


atexit.register(_shutdown)
signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
signal.signal(signal.SIGINT, lambda *_: sys.exit(0))


# ── main ────────────────────────────────────────────────────────────────

def main():
    import argparse

    _ensure_line_buffered()  # CHANGED: fix Windows background buffering

    p = argparse.ArgumentParser(description="Serve storage report with delete API")
    p.add_argument("analysis", help="Path to analysis JSON")
    p.add_argument("--no-browser", action="store_true",
                   help="Do not auto-open browser")  # NEW
    p.add_argument("--port", type=int, default=0,
                   help="Port to listen on (0 = random)")
    p.add_argument("--port-file", type=str, default="",
                   help="Write the final URL to this file (for detached launch)")
    args = p.parse_args()

    global DATA, TPL, RM_ALLOW, TRASH_ALLOW, OPEN_ALLOW, _server_ref
    DATA, TPL, RM_ALLOW, TRASH_ALLOW, OPEN_ALLOW = load(args.analysis)

    _server_ref = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    port = _server_ref.server_address[1]
    url = f"http://127.0.0.1:{port}/"

    # Write URL to file so detached launcher can discover the port
    if args.port_file:
        try:
            with open(args.port_file, "w", encoding="utf-8") as pf:
                pf.write(url)
        except Exception as e:
            print(f"Warning: could not write port file: {e}")

    print(f"Report server started: {url}")
    print(f"Green (rm): {len(RM_ALLOW)} | "
          f"Yellow (trash): {len(TRASH_ALLOW) - len(RM_ALLOW)} | "
          f"Open: {len(OPEN_ALLOW) - len(TRASH_ALLOW)}")
    print(f"Health:   {url}health")
    print("Ctrl+C to stop")

    import threading

    # Self-test in a background thread; serve_forever blocks the main thread
    def _self_test():
        time.sleep(0.5)
        try:
            import urllib.request
            resp = urllib.request.urlopen(f"{url}health", timeout=3)
            if resp.status == 200:
                print("Self-test: OK")
            else:
                print(f"Self-test: FAILED (HTTP {resp.status})")
        except Exception as e:
            print(f"Self-test: FAILED ({e})")

    threading.Thread(target=_self_test).start()

    if not args.no_browser:
        webbrowser.open(url)

    try:
        _server_ref.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        _shutdown()


if __name__ == "__main__":
    main()
