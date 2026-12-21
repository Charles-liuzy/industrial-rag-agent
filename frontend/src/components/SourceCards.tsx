import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { FileText, ChevronDown, BookOpen } from "lucide-react";
import type { SourceRef } from "../types";

function SourceCard({ src, index }: { src: SourceRef; index: number }) {
  const [open, setOpen] = useState(false);
  // 防御：字段可能被嵌套或缺失，渲染前一律转为基础类型
  const raw: any = src as any;
  const fileName =
    typeof raw.source === "string"
      ? raw.source
      : typeof raw.source?.source === "string"
        ? raw.source.source
        : "未知来源";
  const page = typeof raw.page === "number" ? raw.page : (raw.source?.page ?? "?");
  const score = typeof raw.score === "number" ? raw.score : (raw.source?.score ?? 0);
  const content =
    typeof raw.content === "string" ? raw.content : (raw.source?.content ?? "");
  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.05, duration: 0.25 }}
      className="source-card"
    >
      <button onClick={() => setOpen(!open)} className="w-full">
        <div className="flex items-center gap-2.5 px-3.5 py-2.5 text-left">
          <div className="source-icon">
            <FileText size={14} className="text-accent" />
          </div>
          <div className="flex-1 min-w-0">
            <div className="text-[13px] font-medium truncate">{fileName}</div>
            <div className="text-[11px] text-muted dark:text-dark-muted">
              第 {page} 页
              {score > 0 && (
                <span className="ml-2">相关度 {(score * 100).toFixed(0)}%</span>
              )}
            </div>
          </div>
          <ChevronDown
            size={14}
            className={`text-muted/60 flex-shrink-0 transition-transform ${open ? "rotate-180" : ""}`}
          />
        </div>
      </button>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="px-3.5 pb-3">
              <div className="rounded-lg bg-black/[0.03] dark:bg-white/5 px-3 py-2.5">
                <p className="text-[12px] leading-5 text-muted dark:text-dark-muted whitespace-pre-wrap max-h-44 overflow-y-auto">
                  {content}
                </p>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}

export default function SourceCards({ sources }: { sources: SourceRef[] }) {
  if (!sources.length) return null;
  return (
    <div className="mt-4">
      <div className="flex items-center gap-1.5 text-[12px] text-muted dark:text-dark-muted font-medium mb-2">
        <BookOpen size={13} /> 来源依据
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
        {sources.map((s, i) => (
          <SourceCard key={`${s.chunk_id}-${i}`} src={s} index={i} />
        ))}
      </div>
    </div>
  );
}
