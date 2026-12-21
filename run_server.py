"""启动后端服务（Windows 下强制 Selector 事件循环）。

uvicorn 0.58 在 Windows 默认使用 ProactorEventLoop，浏览器连接瞬间断开
会触发 WinError 64 并导致服务不再接受新连接。Selector 事件循环无此问题。
"""
import asyncio
import sys

if sys.platform == "win32":
    import uvicorn.loops.asyncio as _asyncio_loop

    _asyncio_loop.asyncio_loop_factory = (
        lambda use_subprocess=False: asyncio.SelectorEventLoop
    )

import uvicorn

if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000)
