import { Component, type ReactNode } from "react";
import { CircleAlert, RotateCcw } from "lucide-react";

/** 全局兜底：任何渲染异常显示错误卡片，绝不白屏 */
export default class ErrorBoundary extends Component<
  { children: ReactNode },
  { error: Error | null }
> {
  state = { error: null as Error | null };

  static getDerivedStateFromError(error: Error) {
    return { error };
  }

  componentDidCatch(error: Error, info: unknown) {
    console.error("[Jarvis] 渲染异常已被拦截:", error, info);
  }

  render() {
    if (this.state.error) {
      return (
        <div className="min-h-screen flex items-center justify-center bg-[#F5F5F7] dark:bg-black p-6">
          <div className="max-w-md w-full bg-white dark:bg-neutral-900 rounded-3xl shadow-lift border border-black/[0.06] dark:border-white/10 p-8 text-center">
            <div className="w-12 h-12 mx-auto rounded-2xl bg-red-500/10 flex items-center justify-center text-red-500 mb-4">
              <CircleAlert size={24} />
            </div>
            <h1 className="text-[17px] font-semibold mb-2">界面出了点小问题</h1>
            <p className="text-[13px] text-neutral-500 leading-6 mb-5 break-words">
              {this.state.error.message || "未知渲染错误"}
            </p>
            <button
              onClick={() => {
                this.setState({ error: null });
                window.location.href = "/";
              }}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-[#007AFF] text-white text-[14px] font-medium hover:opacity-90 transition"
            >
              <RotateCcw size={14} /> 返回对话
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
