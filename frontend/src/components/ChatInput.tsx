import { useEffect, useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { ArrowUp, Paperclip, Square, X, FileText, Database, Cpu } from "lucide-react";
import { useAppState } from "../hooks/useAppState";

interface Props {
  onSend: (text: string, attachments: File[]) => void;
  onStop: () => void;
  busy: boolean;
  uploading: number | null;
}

export default function ChatInput({ onSend, onStop, busy, uploading }: Props) {
  const { knowledgeBaseName, modelName } = useAppState();
  const [text, setText] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [focused, setFocused] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  // 多行自动扩展
  useEffect(() => {
    const ta = textareaRef.current;
    if (!ta) return;
    ta.style.height = "auto";
    ta.style.height = `${Math.min(160, Math.max(24, ta.scrollHeight))}px`;
  }, [text]);

  const send = () => {
    const t = text.trim();
    if ((!t && !files.length) || busy) return;
    onSend(t, files);
    setText("");
    setFiles([]);
    if (fileRef.current) fileRef.current.value = "";
  };

  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault();
      send();
    }
  };

  const addFiles = (list: FileList | File[]) => {
    const pdfs = Array.from(list).filter((f) => f.name.toLowerCase().endsWith(".pdf"));
    setFiles((prev) => [...prev, ...pdfs].slice(0, 5));
  };

  const canSend = text.trim().length > 0 || files.length > 0;

  return (
    <div className="pb-5 pt-1">
      {/* 状态行 */}
      <div className="flex items-center justify-center gap-4 text-[11px] text-muted dark:text-dark-muted mb-2">
        <span className="flex items-center gap-1">
          <Database size={11} />
          {knowledgeBaseName || "未选择知识库"}
        </span>
        <span className="w-px h-3 bg-border dark:bg-white/10" />
        <span className="flex items-center gap-1">
          <Cpu size={11} />
          {modelName || "未配置模型"}
        </span>
      </div>

      {/* 附件预览 */}
      <AnimatePresence>
        {files.length > 0 && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: "auto" }}
            exit={{ opacity: 0, height: 0 }}
            className="overflow-hidden"
          >
            <div className="flex flex-wrap gap-2 px-2 pb-2">
              {files.map((f, i) => (
                <motion.div
                  key={`${f.name}-${i}`}
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.9 }}
                  className="flex items-center gap-1.5 pl-2.5 pr-1.5 py-1.5 rounded-xl bg-card dark:bg-dark-card border border-border dark:border-white/10 text-[12px] shadow-soft"
                >
                  <FileText size={13} className="text-accent" />
                  <span className="max-w-[180px] truncate">{f.name}</span>
                  <button
                    onClick={() => setFiles((fs) => fs.filter((_, idx) => idx !== i))}
                    className="p-0.5 rounded-md hover:bg-black/5 dark:hover:bg-white/10 transition"
                  >
                    <X size={12} className="text-muted dark:text-dark-muted" />
                  </button>
                </motion.div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* 悬浮输入框 */}
      <motion.div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          addFiles(e.dataTransfer.files);
        }}
        animate={{ scale: dragOver ? 1.01 : 1 }}
        transition={{ duration: 0.15 }}
        className={`chat-input ${focused ? "chat-input-focused" : ""} ${dragOver ? "border-accent/60" : ""}`}
      >
        <button
          title="上传 PDF 到当前知识库"
          onClick={() => fileRef.current?.click()}
          className="input-icon-btn"
        >
          <Paperclip size={17} />
        </button>
        <input
          ref={fileRef}
          type="file"
          accept=".pdf"
          multiple
          hidden
          onChange={(e) => e.target.files && addFiles(e.target.files)}
        />

        <textarea
          ref={textareaRef}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={onKeyDown}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          placeholder={
            uploading !== null
              ? `正在上传并解析 PDF… ${uploading}%`
              : "输入工业技术问题，Enter 发送，Shift+Enter 换行"
          }
          rows={1}
          className="flex-1 resize-none bg-transparent outline-none py-2 text-[15px] leading-6 placeholder:text-muted/50 dark:placeholder:text-dark-muted/50"
        />

        {busy ? (
          <motion.button
            initial={{ scale: 0.8 }}
            animate={{ scale: 1 }}
            whileHover={{ scale: 1.05 }}
            onClick={onStop}
            title="停止生成"
            className="input-send-btn bg-foreground dark:bg-dark-foreground"
          >
            <Square size={12} className="fill-background text-background dark:fill-dark-background dark:text-dark-background" />
          </motion.button>
        ) : (
          <motion.button
            whileHover={canSend ? { scale: 1.06 } : {}}
            whileTap={canSend ? { scale: 0.95 } : {}}
            onClick={send}
            disabled={!canSend}
            title="发送"
            className="input-send-btn bg-accent"
          >
            <ArrowUp size={17} className="text-white" strokeWidth={2.5} />
          </motion.button>
        )}
      </motion.div>

      <p className="text-center text-[11px] text-muted/70 dark:text-dark-muted/70 mt-2.5">
        调用外部大模型 API 时，检索到的文档片段将发送给对应模型提供商；接入本地 Ollama 可避免数据外传。
      </p>
    </div>
  );
}
