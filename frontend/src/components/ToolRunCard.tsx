import { memo, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Check,
  ChevronDown,
  CircleDashed,
  FileSearch,
  Calculator,
  BarChart3,
  FileText,
  Wrench,
  Loader2,
} from "lucide-react";

export interface ToolStep {
  id: number;
  label: string;
  tool?: string;
  input?: Record<string, unknown>;
  output?: string;
  status: "running" | "done";
}

const toolIcon = (name?: string) => {
  if (!name) return CircleDashed;
  if (name.includes("search") || name.includes("retriev")) return FileSearch;
  if (name.includes("calc")) return Calculator;
  if (name.includes("stats")) return BarChart3;
  if (name.includes("summary")) return FileText;
  return Wrench;
};

function StepRow({ step, last }: { step: ToolStep; last: boolean }) {
  const [open, setOpen] = useState(false);
  const Icon = step.status === "done" ? Check : toolIcon(step.tool);
  const expandable = !!(step.input || step.output);

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="flex gap-2.5"
    >
      <div className="flex flex-col items-center w-[18px] pt-[3px]">
        {step.status === "done" ? (
          <span className="tool-check">
            <Check size={11} strokeWidth={3} />
          </span>
        ) : step.status === "running" ? (
          <Loader2 size={13} className="text-accent animate-spin" />
        ) : (
          <Icon size={13} className="text-muted dark:text-dark-muted" />
        )}
        {!last && <div className="tool-line" />}
      </div>

      <div className="flex-1 min-w-0 pb-3">
        <button
          onClick={() => expandable && setOpen(!open)}
          className={`flex items-center gap-1.5 text-[13px] leading-5 text-left w-full ${
            expandable ? "cursor-pointer group" : "cursor-default"
          }`}
        >
          <span
            className={
              step.status === "done"
                ? "text-muted dark:text-dark-muted"
                : "text-foreground dark:text-dark-foreground font-medium"
            }
          >
            {typeof step.label === "string" ? step.label : String(step.label)}
          </span>
          {expandable && (
            <ChevronDown
              size={12}
              className={`text-muted/60 transition-transform ${open ? "rotate-180" : ""} group-hover:text-muted`}
            />
          )}
        </button>

        <AnimatePresence initial={false}>
          {open && expandable && (
            <motion.div
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.2 }}
              className="overflow-hidden"
            >
              <div className="mt-1.5 space-y-1.5">
                {step.tool && (
                  <div className="tool-detail">
                    <span className="tool-detail-key">工具</span>
                    <code>{step.tool}</code>
                  </div>
                )}
                {step.input && (
                  <div className="tool-detail">
                    <span className="tool-detail-key">输入</span>
                    <code className="whitespace-pre-wrap break-all">
                      {JSON.stringify(step.input, null, 2)}
                    </code>
                  </div>
                )}
                {step.output && (
                  <div className="tool-detail">
                    <span className="tool-detail-key">结果</span>
                    <div className="whitespace-pre-wrap break-words max-h-36 overflow-y-auto text-[12px] leading-5">
                      {typeof step.output === "string"
                        ? step.output
                        : JSON.stringify(step.output, null, 2)}
                    </div>
                  </div>
                )}
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </motion.div>
  );
}

/** Apple 风格的 Agent 任务执行卡片 */
export default function ToolRunCard({
  steps,
  active,
}: {
  steps: ToolStep[];
  active: boolean;
}) {
  const [expanded, setExpanded] = useState(true);
  if (!steps.length) return null;

  const doneCount = steps.filter((s) => s.status === "done").length;
  const current = [...steps].reverse().find((s) => s.status === "running");
  const title = active
    ? current
      ? current.label
      : "处理中…"
    : `已完成 ${doneCount} 项操作`;

  return (
    <motion.div
      initial={{ opacity: 0, y: 8, scale: 0.99 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ duration: 0.3 }}
      className="task-card"
    >
      <button onClick={() => setExpanded(!expanded)} className="task-card-header">
        {active ? (
          <span className="task-pulse" />
        ) : (
          <span className="tool-check">
            <Check size={11} strokeWidth={3} />
          </span>
        )}
        <span className={`text-[13px] font-medium ${active ? "text-accent" : "text-muted dark:text-dark-muted"}`}>
          {title}
        </span>
        <span className="text-[11px] text-muted/60 dark:text-dark-muted/60 ml-auto flex items-center gap-1">
          {doneCount}/{steps.length}
          <ChevronDown
            size={12}
            className={`transition-transform ${expanded ? "rotate-180" : ""}`}
          />
        </span>
      </button>
      <AnimatePresence initial={false}>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.25 }}
            className="overflow-hidden"
          >
            <div className="px-4 pb-3 pt-1">
              {steps.map((s, i) => (
                <StepRow key={s.id} step={s} last={i === steps.length - 1} />
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
}
