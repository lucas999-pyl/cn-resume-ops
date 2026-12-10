import argparse
import importlib.util
import os
import platform
import shutil
import subprocess
import sys
import tempfile


def setup_utf8_console():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def find_browser():
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    for cmd in ("google-chrome", "chromium", "chromium-browser", "msedge", "chrome"):
        found = shutil.which(cmd)
        if found:
            return found
    return None


def main():
    setup_utf8_console()
    ap = argparse.ArgumentParser(description="CN-Resume-Ops 一键环境自检与冒烟测试")
    ap.add_argument("--smoke", action="store_true", help="用内置样例执行一次完整的 PDF 渲染冒烟测试")
    args = ap.parse_args()

    print("=== CN-Resume-Ops 环境体检 (doctor.py) ===")
    ok_all = True

    # 1. Python version
    ver = sys.version_info
    if (ver.major, ver.minor) >= (3, 9):
        print(f"[OK] Python {ver.major}.{ver.minor}.{ver.micro} ({platform.system()})")
    else:
        print(f"[FAIL] Python {ver.major}.{ver.minor} 版本过低，请安装 Python 3.9+")
        ok_all = False

    # 2. Required Python packages
    missing_pkgs = []
    for mod, pkg in [("fitz", "pymupdf"), ("docx", "python-docx"), ("playwright", "playwright")]:
        if importlib.util.find_spec(mod) is not None:
            print(f"[OK] 依赖已安装: {pkg}")
        else:
            print(f"[FAIL] 缺少依赖: {pkg}")
            missing_pkgs.append(pkg)
            ok_all = False

    if missing_pkgs:
        print(f"  -> 一键修复命令: pip install {' '.join(missing_pkgs)} -i https://pypi.tuna.tsinghua.edu.cn/simple")

    # 3. Browser
    browser = find_browser()
    if browser:
        print(f"[OK] 检测到本机浏览器: {browser}")
    else:
        print("[WARN] 未在默认路径检测到 Chrome/Edge，将尝试使用 Playwright 内置 Chromium")
        print("  -> 若渲染报错请运行: playwright install chromium")

    # 4. Optional smoke test
    if args.smoke and ok_all:
        skill_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        sample_json = os.path.join(skill_dir, "examples", "sample_campus_resume.json")
        if not os.path.isfile(sample_json):
            print("[WARN] 未找到冒烟样例 JSON，跳过冒烟测试。")
        else:
            with tempfile.TemporaryDirectory() as tmpd:
                out_pdf = os.path.join(tmpd, "smoke_test.pdf")
                render_py = os.path.join(skill_dir, "scripts", "render_pdf.py")
                res = subprocess.run([sys.executable, render_py, sample_json, "--out", out_pdf], capture_output=True, text=True)
                if res.returncode == 0 and os.path.isfile(out_pdf):
                    print(f"[OK] 冒烟测试通过！已成功生成单页中文 PDF ({os.path.getsize(out_pdf) // 1024} KB)")
                else:
                    print(f"[FAIL] 冒烟测试失败:\n{res.stdout}\n{res.stderr}")
                    ok_all = False

    if ok_all:
        print("\n全部检查通过，可以立刻开始使用 CN-Resume-Ops！")
        sys.exit(0)
    else:
        print("\n存在未就绪项，请按上方提示修复后重试。")
        sys.exit(1)


if __name__ == "__main__":
    main()
