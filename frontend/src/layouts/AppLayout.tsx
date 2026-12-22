import { useEffect, useRef, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Bot,
  Check,
  Database,
  Plus,
  Settings,
  Sparkles,
  Moon,
  Sun,
  X,
} from "lucide-react";
import { useAppState } from "../hooks/useAppState";
import { chatApi } from "../services/api";
import type { ConversationMeta } from "../types";

const navItems = [
  { to: "/", label: "智能问答", icon: Bot },
  { to: "/knowledge", label: "知识库", icon: Database },
  { to: "/models", label: "模型管理", icon: Sparkles },
  { to: "/settings", label: "系统设置", icon: Settings },
];

function HeaderBar() {
  const { knowledgeBaseName, modelName, conversationTitle, connection, update } = useAppState();
  const location = useLocation();
  const isChat = location.pathname === "/" || location.pathname.startsWith("/chat");

  // 周期性健康检查（轻量）
  useEffect(() => {
    const ping = () => {
      fetch("/api/health")
        .then((r) => update({ connection: r.ok ? "ok" : "down" }))
        .catch(() => update({ connection: "down" }));
    };
    ping();
    const t = setInterval(ping, 30000);
    return () => clearInterval(t);
  }, [update]);

  return (
    <header className="h-14 glass border-b border-border dark:border-white/10 flex items-center px-5 flex-shrink-0 z-10">
      {/* 左侧 Logo */}
      <div className="flex items-center gap-2 w-52">
        <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-accent to-blue-400 flex items-center justify-center text-white">
          <Bot size={15} />
        </div>
        <span className="font-semibold text-[14px] tracking-tight">Jarvis</span>
      </div>

      {/* 中间对话名称 */}
      <div className="flex-1 text-center">
        {isChat && (
          <span className="text-[13px] text-muted dark:text-dark-muted truncate max-w-xs inline-block">
            {conversationTitle}
          </span>
        )}
      </div>

      {/* 右侧：知识库 / 模型 / 连接状态 */}
      <div className="flex items-center gap-2 w-52 justify-end text-[12px]">
        <span className="px-2.5 py-1 rounded-lg bg-black/[0.04] dark:bg-white/[0.06] text-muted dark:text-dark-muted max-w-[90px] truncate">
          {knowledgeBaseName || "无知识库"}
        </span>
        <span className="px-2.5 py-1 rounded-lg bg-black/[0.04] dark:bg-white/[0.06] font-medium max-w-[110px] truncate">
          {modelName || "无模型"}
        </span>
        <span
          title={connection === "ok" ? "后端已连接" : connection === "down" ? "后端未连接" : "检查中"}
          className={`w-2 h-2 rounded-full flex-shrink-0 ${
            connection === "ok"
              ? "bg-green-500"
              : connection === "down"
                ? "bg-red-500"
                : "bg-amber-400 pulse-dot"
          }`}
        />
      </div>
    </header>
  );
}

export default function AppLayout() {
  const { dark, update } = useAppState();
  const [conversations, setConversations] = useState<ConversationMeta[]>([]);
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const confirmTimer = useRef<number | null>(null);
  const navigate = useNavigate();
  const location = useLocation();

  const refreshConversations = () => {
    chatApi.list().then(setConversations).catch(() => {});
  };
  useEffect(refreshConversations, []);

  const askDelete = (id: string) => {
    if (confirmTimer.current) clearTimeout(confirmTimer.current);
    setConfirmDeleteId(id);
    confirmTimer.current = window.setTimeout(() => setConfirmDeleteId(null), 2500);
  };

  const deleteConversation = async (id: string) => {
    if (confirmTimer.current) clearTimeout(confirmTimer.current);
    setConfirmDeleteId(null);
    try {
      await chatApi.remove(id);
    } catch {
      return;
    }
    setConversations((cs) => cs.filter((c) => c.id !== id));
    // 删掉的正是当前打开的对话时，回到新对话
    const current = new URLSearchParams(location.search).get("conv");
    if (current === id) navigate("/");
  };

  return (
    <div className="flex h-screen overflow-hidden">
      {/* Sidebar */}
      <aside className="w-64 flex-shrink-0 glass border-r border-border dark:border-white/10 flex flex-col">
        <div className="px-5 pt-6 pb-4">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-accent to-blue-400 flex items-center justify-center text-white shadow-lift">
              <Bot size={20} />
            </div>
            <div>
              <div className="font-semibold text-[15px] leading-tight">Jarvis</div>
              <div className="text-xs text-muted dark:text-dark-muted">工业智能知识问答</div>
            </div>
          </div>
        </div>

        <div className="px-4 pb-2">
          <NavLink
            to="/"
            className="flex items-center gap-2 w-full px-3 py-2.5 rounded-xl bg-accent text-white text-sm font-medium shadow-lift hover:opacity-90 transition"
          >
            <Plus size={16} /> 新建对话
          </NavLink>
        </div>

        <nav className="px-4 py-3 space-y-1">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm transition ${
                  isActive
                    ? "bg-black/5 dark:bg-white/10 font-medium"
                    : "text-muted dark:text-dark-muted hover:bg-black/5 dark:hover:bg-white/5"
                }`
              }
            >
              <Icon size={17} /> {label}
            </NavLink>
          ))}
        </nav>

        <div className="flex-1 overflow-y-auto px-4 py-2">
          <div className="text-xs text-muted dark:text-dark-muted px-3 pb-2">历史对话</div>
          {conversations.map((c) => (
            <div key={c.id} className="group relative">
              <NavLink
                to={`/?conv=${c.id}`}
                className="block px-3 py-2 pr-8 rounded-lg text-[13px] text-muted dark:text-dark-muted hover:bg-black/5 dark:hover:bg-white/5 truncate transition"
              >
                {c.title || "新对话"}
              </NavLink>
              <button
                title={confirmDeleteId === c.id ? "再次点击确认删除" : "删除对话"}
                onClick={(e) => {
                  e.preventDefault();
                  e.stopPropagation();
                  if (confirmDeleteId === c.id) {
                    deleteConversation(c.id);
                  } else {
                    askDelete(c.id);
                  }
                }}
                className={`absolute right-1.5 top-1/2 -translate-y-1/2 w-6 h-6 rounded-md flex items-center justify-center transition ${
                  confirmDeleteId === c.id
                    ? "opacity-100 bg-red-500/10 text-red-500"
                    : "opacity-0 group-hover:opacity-100 text-muted/60 hover:text-red-500 hover:bg-red-500/10"
                }`}
              >
                {confirmDeleteId === c.id ? <Check size={13} /> : <X size={13} />}
              </button>
            </div>
          ))}
        </div>

        <div className="p-4 border-t border-border dark:border-white/10">
          <button
            onClick={() => update({ dark: !dark })}
            className="flex items-center gap-2 text-xs text-muted dark:text-dark-muted hover:text-foreground dark:hover:text-dark-foreground transition"
          >
            {dark ? <Sun size={14} /> : <Moon size={14} />}
            {dark ? "切换到浅色模式" : "切换到深色模式"}
          </button>
        </div>
      </aside>

      {/* Main */}
      <div className="flex-1 flex flex-col min-w-0">
        <HeaderBar />
        <main className="flex-1 overflow-hidden">
          <Outlet context={{ refreshConversations }} />
        </main>
      </div>
    </div>
  );
}
