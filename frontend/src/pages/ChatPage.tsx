import { useCallback, useEffect, useRef, useState } from "react";
import { useSearchParams, useOutletContext } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import {
  ArrowDown,
  Bot,
  Check,
  CircleAlert,
  Copy,
  RotateCcw,
  ThumbsDown,
  ThumbsUp,
} from "lucide-react";
import { streamChat, chatApi, docsApi } from "../services/api";
import { useAppState } from "../hooks/useAppState";
import type { SourceRef } from "../types";
import Markdown, { sanitizeStreaming } from "../components/Markdown";
import ToolRunCard, { type ToolStep } from "../components/ToolRunCard";
import SourceCards from "../components/SourceCards";
import ChatInput from "../components/ChatInput";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: SourceRef[];
  steps?: ToolStep[];
  streaming?: boolean;
  stopped?: boolean;
  feedback?: "up" | "down" | null;
}

let msgSeq = 0;
let stepSeq = 0;
const newId = () => `local_${Date.now()}_${msgSeq++}`;
const newStep = (partial: Omit<ToolStep, "id">): ToolStep => ({ id: ++stepSeq, ...partial });

export default function ChatPage() {
  const { knowledgeBaseId, modelConfigId, update } = useAppState();
  const [params] = useSearchParams();
  const convId = params.get("conv");
  const outlet = useOutletContext<{ refreshConversations: () => void }>();

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState<number | null>(null);
  const [error, setError] = useState("");
  const [showJump, setShowJump] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const containerRef = useRef<HTMLDivElement>(null);
  const nearBottomRef = useRef(true);
  const abortRef = useRef<AbortController | null>(null);
  const currentConvRef = useRef<string | null>(null);

  // ---------- 智能滚动：用户上翻时不强制拉回 ----------
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const onScroll = () => {
      const dist = el.scrollHeight - el.scrollTop - el.clientHeight;
      nearBottomRef.current = dist < 80;
      setShowJump(dist > 300);
    };
    el.addEventListener("scroll", onScroll, { passive: true });
    return () => el.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    if (nearBottomRef.current) {
      containerRef.current?.scrollTo({
        top: containerRef.current.scrollHeight,
        behavior: busy ? "auto" : "smooth",
      });
    }
  }, [messages, busy]);

  const jumpToBottom = () => {
    containerRef.current?.scrollTo({
      top: containerRef.current.scrollHeight,
      behavior: "smooth",
    });
  };

  // ---------- 历史对话加载 ----------
  useEffect(() => {
    setMessages([]);
    setError("");
    if (convId) {
      currentConvRef.current = convId;
      chatApi
        .get(convId)
        .then((conv) => {
          update({ conversationTitle: conv.title || "历史对话" });
          setMessages(
            conv.messages.map((m: any) => ({
              id: m.id,
              role: m.role,
              content: m.content,
              sources: m.sources || [],
              steps: (m.tool_calls || []).map((t: any) =>
                newStep({ label: t.name, tool: t.name, input: t.input, status: "done" })
              ),
            }))
          );
        })
        .catch(() => {});
    } else {
      currentConvRef.current = null;
      update({ conversationTitle: "新对话" });
    }
  }, [convId]);

  // ---------- 消息操作 ----------
  const patchMessage = (id: string, patch: Partial<ChatMessage>) =>
    setMessages((ms) => ms.map((m) => (m.id === id ? { ...m, ...patch } : m)));

  const copyAnswer = (m: ChatMessage) => {
    navigator.clipboard.writeText(m.content);
    setCopiedId(m.id);
    setTimeout(() => setCopiedId(null), 1500);
  };

  const stop = () => {
    abortRef.current?.abort();
    abortRef.current = null;
  };

  const send = useCallback(
    async (rawText: string, attachments: File[] = [], opts?: { addUser?: boolean; convOverride?: string | null }) => {
      let text = rawText.trim();
      if (busy) return;

      // 附件先上传到当前知识库
      if (attachments.length) {
        if (!knowledgeBaseId) {
          setError("请先在「知识库」页面选择知识库，再上传 PDF");
          return;
        }
        setError("");
        for (const file of attachments) {
          setUploading(0);
          try {
            await docsApi.upload(file, knowledgeBaseId, setUploading);
          } catch (e: any) {
            setError(`${file.name} 上传失败：${e.message}`);
          }
        }
        setUploading(null);
        if (!text) {
          text = `请阅读并总结我刚上传的文档：${attachments.map((f) => f.name).join("、")}`;
        }
      }
      if (!text) return;

      setError("");
      setBusy(true);
      update({ agentStatus: "thinking" });

      const userMsg: ChatMessage = { id: newId(), role: "user", content: text };
      const assistantMsg: ChatMessage = {
        id: newId(),
        role: "assistant",
        content: "",
        sources: [],
        steps: [newStep({ label: "正在分析问题…", status: "running" })],
        streaming: true,
      };
      setMessages((ms) =>
        opts?.addUser === false ? [...ms, assistantMsg] : [...ms, userMsg, assistantMsg]
      );

      const abort = new AbortController();
      abortRef.current = abort;

      // 流式渲染节流：token 先缓冲，每 60ms 批量刷新一次，
      // 避免每个 token 都触发整页重绘（长回答时会造成明显卡顿）
      let pendingDelta = "";
      let flushTimer: number | null = null;
      const flushDelta = () => {
        flushTimer = null;
        if (!pendingDelta) return;
        const chunk = pendingDelta;
        pendingDelta = "";
        setMessages((ms) =>
          ms.map((m) =>
            m.id === assistantMsg.id ? { ...m, content: m.content + chunk } : m
          )
        );
      };
      const cancelFlush = () => {
        if (flushTimer !== null) {
          clearTimeout(flushTimer);
          flushTimer = null;
        }
      };

      try {
        for await (const evt of streamChat(
          {
            message: text,
            conversation_id: currentConvRef.current,
            model_config_id: modelConfigId,
            knowledge_base_id: knowledgeBaseId,
          },
          abort.signal
        )) {
          const d = evt.data;
          switch (evt.event) {
            case "message_start":
              if (d.conversation_id) currentConvRef.current = d.conversation_id;
              break;
            case "agent_thinking":
              setMessages((ms) =>
                ms.map((m) =>
                  m.id === assistantMsg.id
                    ? {
                        ...m,
                        steps: [
                          ...(m.steps || []).map((s) => ({ ...s, status: "done" as const })),
                          newStep({ label: d.step, status: "running" }),
                        ],
                      }
                    : m
                )
              );
              break;
            case "tool_start":
              update({ agentStatus: "tool" });
              setMessages((ms) =>
                ms.map((m) =>
                  m.id === assistantMsg.id
                    ? {
                        ...m,
                        steps: [
                          ...(m.steps || []).map((s) => ({ ...s, status: "done" as const })),
                          newStep({
                            label: `正在调用 ${d.tool}…`,
                            tool: d.tool,
                            input: d.input,
                            status: "running",
                          }),
                        ],
                      }
                    : m
                )
              );
              break;
            case "tool_result":
              update({ agentStatus: "thinking" });
              setMessages((ms) =>
                ms.map((m) => {
                  if (m.id !== assistantMsg.id) return m;
                  const steps = [...(m.steps || [])];
                  for (let i = steps.length - 1; i >= 0; i--) {
                    if (steps[i].tool === d.tool && steps[i].status === "running") {
                      steps[i] = { ...steps[i], status: "done", output: d.output };
                      break;
                    }
                  }
                  return { ...m, steps };
                })
              );
              break;
            case "message_chunk":
              update({ agentStatus: "streaming" });
              pendingDelta += d.delta ?? "";
              if (flushTimer === null) {
                flushTimer = window.setTimeout(flushDelta, 60);
              }
              break;
            case "source_reference": {
              // 后端载荷为 { source: {...} }，需解包；兼容直接平铺的情况
              const src =
                d && typeof d === "object" && typeof (d as any).source === "object"
                  ? (d as any).source
                  : d;
              setMessages((ms) =>
                ms.map((m) =>
                  m.id === assistantMsg.id
                    ? { ...m, sources: [...(m.sources || []), src] }
                    : m
                )
              );
              break;
            }
            case "error":
              setError(d.message || "出错了，请稍后重试");
              patchMessage(assistantMsg.id, { streaming: false });
              break;
            case "message_end":
              patchMessage(assistantMsg.id, { streaming: false });
              break;
          }
        }
        // 完成：先把缓冲的 token 全部落盘，再标记步骤完成
        cancelFlush();
        flushDelta();
        setMessages((ms) =>
          ms.map((m) =>
            m.id === assistantMsg.id
              ? {
                  ...m,
                  streaming: false,
                  steps: (m.steps || []).map((s) => ({ ...s, status: "done" as const })),
                }
              : m
          )
        );
        outlet?.refreshConversations();
      } catch (e: any) {
        if (e?.name === "AbortError") {
          setMessages((ms) =>
            ms.map((m) =>
              m.id === assistantMsg.id
                ? {
                    ...m,
                    streaming: false,
                    stopped: true,
                    steps: (m.steps || []).map((s) => ({ ...s, status: "done" as const })),
                  }
                : m
            )
          );
        } else {
          setError(e.message || "网络中断，请检查后端服务");
          patchMessage(assistantMsg.id, { streaming: false });
        }
      } finally {
        cancelFlush();
        flushDelta();
        abortRef.current = null;
        setBusy(false);
        update({ agentStatus: "idle" });
      }
    },
    [busy, knowledgeBaseId, modelConfigId, update, outlet]
  );

  const regenerate = (assistantId: string) => {
    const idx = messages.findIndex((m) => m.id === assistantId);
    if (idx < 0) return;
    const userMsg = [...messages].slice(0, idx).reverse().find((m) => m.role === "user");
    if (!userMsg) return;
    setMessages((ms) => ms.filter((m) => m.id !== assistantId));
    send(userMsg.content, [], { addUser: false });
  };

  const empty = messages.length === 0;

  return (
    <div className="relative flex flex-col h-full">
      {/* 消息区 */}
      <div ref={containerRef} className="flex-1 overflow-y-auto">
        <div className="max-w-3xl mx-auto px-6 py-8 space-y-8">
          {empty && (
            <motion.div
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5 }}
              className="pt-20 text-center"
            >
              <div className="w-16 h-16 mx-auto rounded-3xl bg-gradient-to-br from-accent to-blue-400 flex items-center justify-center text-white shadow-lift mb-5">
                <Bot size={30} />
              </div>
              <h1 className="text-[26px] font-semibold mb-3 tracking-tight">工业智能知识问答</h1>
              <p className="text-[15px] text-muted dark:text-dark-muted max-w-md mx-auto leading-7">
                上传工业 PDF 构建知识库，Agent 自主调用检索与计算工具，
                回答附来源页码引用。
              </p>
              <div className="mt-6 flex flex-wrap justify-center gap-2 max-w-lg mx-auto">
                {[
                  "根据电机手册，分析额定功率和额定电流的关系",
                  "PLC 出现通讯故障，可能是什么原因？",
                  "电机过热故障怎么排查？",
                ].map((q) => (
                  <button
                    key={q}
                    onClick={() => send(q)}
                    className="text-[13px] px-4 py-2 rounded-2xl bg-card dark:bg-dark-card border border-border dark:border-white/10 text-muted dark:text-dark-muted hover:text-foreground dark:hover:text-dark-foreground hover:shadow-lift transition-all"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </motion.div>
          )}

          {messages.map((m, i) => (
            <motion.div
              key={m.id}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.25 }}
            >
              {m.role === "user" ? (
                /* ---------- 用户气泡 ---------- */
                <div className="flex justify-end">
                  <div className="user-bubble prose-industrial">
                    <Markdown content={m.content} />
                  </div>
                </div>
              ) : (
                /* ---------- AI 回答（融入式，非气泡） ---------- */
                <div className="flex gap-3.5">
                  <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-accent to-blue-400 flex items-center justify-center text-white flex-shrink-0 mt-1">
                    <Bot size={15} />
                  </div>
                  <div className="flex-1 min-w-0">
                    {m.steps && m.steps.length > 0 && (
                      <ToolRunCard steps={m.steps} active={!!m.streaming} />
                    )}
                    <div className={`prose-industrial text-[15px] mt-1.5 ${m.streaming ? "streaming" : ""}`}>
                      {m.content ? (
                        <Markdown
                          content={m.streaming ? sanitizeStreaming(m.content) : m.content}
                        />
                      ) : m.streaming ? (
                        <div className="thinking-dots">
                          <span /><span /><span />
                        </div>
                      ) : null}
                    </div>
                    {m.stopped && (
                      <div className="text-[12px] text-muted dark:text-dark-muted mt-2">
                        已停止生成
                      </div>
                    )}
                    {m.sources && m.sources.length > 0 && <SourceCards sources={m.sources} />}

                    {/* 回答操作栏 */}
                    {!m.streaming && m.content && (
                      <div className="flex items-center gap-1 mt-2.5 opacity-60 hover:opacity-100 transition-opacity">
                        <button title="复制" onClick={() => copyAnswer(m)} className="msg-action">
                          {copiedId === m.id ? <Check size={14} /> : <Copy size={14} />}
                        </button>
                        {i === messages.length - 1 && (
                          <button title="重新生成" onClick={() => regenerate(m.id)} className="msg-action">
                            <RotateCcw size={14} />
                          </button>
                        )}
                        <button
                          title="有帮助"
                          onClick={() => patchMessage(m.id, { feedback: m.feedback === "up" ? null : "up" })}
                          className={`msg-action ${m.feedback === "up" ? "text-accent" : ""}`}
                        >
                          <ThumbsUp size={14} />
                        </button>
                        <button
                          title="没帮助"
                          onClick={() => patchMessage(m.id, { feedback: m.feedback === "down" ? null : "down" })}
                          className={`msg-action ${m.feedback === "down" ? "text-red-500" : ""}`}
                        >
                          <ThumbsDown size={14} />
                        </button>
                      </div>
                    )}
                  </div>
                </div>
              )}
            </motion.div>
          ))}

          <AnimatePresence>
            {error && (
              <motion.div
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="flex items-center gap-2 text-sm text-red-500 bg-red-500/10 rounded-xl px-4 py-3"
              >
                <CircleAlert size={16} className="flex-shrink-0" /> {error}
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>

      {/* 回到底部 */}
      <AnimatePresence>
        {showJump && (
          <motion.button
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 8 }}
            onClick={jumpToBottom}
            className="absolute bottom-40 left-1/2 -translate-x-1/2 z-10 w-9 h-9 rounded-full bg-card dark:bg-dark-card border border-border dark:border-white/10 shadow-lift flex items-center justify-center text-muted dark:text-dark-muted hover:text-foreground transition"
          >
            <ArrowDown size={16} />
          </motion.button>
        )}
      </AnimatePresence>

      {/* 输入区 */}
      <div className="flex-shrink-0 px-6">
        <div className="max-w-3xl mx-auto">
          <ChatInput onSend={send} onStop={stop} busy={busy} uploading={uploading} />
        </div>
      </div>
    </div>
  );
}
