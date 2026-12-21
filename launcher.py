"""Jarvis 一键启动器（双击 Jarvis.exe 使用）。

- 在项目目录内启动 FastAPI 后端（前端已静态托管到同一端口）
- 等待端口就绪后自动打开浏览器
- 关闭本窗口即可停止 Jarvis
"""
import os
import socket
import subprocess
import sys
import time
import webbrowser

PORT = 8000


def project_dir() -> str:
    if getattr(sys, "frozen", False):
        # PyInstaller 打包后，exe 所在目录即项目根目录
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def wait_for_port(port: int, timeout: float = 90) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                return True
        except OSError:
            time.sleep(0.5)
    return False


def main() -> None:
    base = project_dir()
    os.chdir(base)

    python = os.path.join(base, ".venv", "Scripts", "python.exe")
    if not os.path.exists(python):
        print("[Jarvis] 未找到 Python 环境 .venv，请先运行安装步骤。")
        input("按回车退出…")
        sys.exit(1)

    print("=" * 44)
    print("  Jarvis - 工业智能知识问答平台")
    print("=" * 44)
    print("正在启动服务，请稍候…\n")

    # 端口已被占用时直接打开浏览器（可能已在运行）
    if wait_for_port(PORT, timeout=0.6):
        print(f"检测到服务已在运行，直接打开 http://127.0.0.1:{PORT}")
        webbrowser.open(f"http://127.0.0.1:{PORT}/")
        input("\n按回车退出本启动器（不影响已在运行的服务）…")
        return

    proc = subprocess.Popen(
        [python, "run_server.py"],
        cwd=base,
    )

    if wait_for_port(PORT):
        print(f"启动完成！浏览器即将打开 http://127.0.0.1:{PORT}\n")
        print("关闭此窗口即可停止 Jarvis。")
        webbrowser.open(f"http://127.0.0.1:{PORT}/")
    else:
        print("启动超时，请查看上方日志排查问题。")

    try:
        proc.wait()
    except KeyboardInterrupt:
        proc.terminate()


if __name__ == "__main__":
    main()
