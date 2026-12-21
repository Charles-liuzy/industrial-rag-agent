import { useCallback, useEffect, useRef, useState } from "react";
import {
  Database,
  FileText,
  HardDrive,
  Cpu,
  Trash2,
  RefreshCw,
  UploadCloud,
  Plus,
  CheckCircle2,
  XCircle,
  Clock,
  ScanEye,
} from "lucide-react";
import { motion } from "framer-motion";
import { kbApi, docsApi, ragApi } from "../services/api";
import { useAppState } from "../hooks/useAppState";
import type { DocumentItem, KnowledgeBase, RagStatus } from "../types";

const fmtSize = (n: number) =>
  n > 1024 * 1024 ? `${(n / 1024 / 1024).toFixed(1)} MB` : `${(n / 1024).toFixed(1)} KB`;

const statusBadge = (s: string, err?: string) => {
  const map: Record<string, { color: string; icon: JSX.Element; text: string }> = {
    completed: { color: "text-green-600 bg-green-500/10", icon: <CheckCircle2 size={13} />, text: "已向量化" },
    pending: { color: "text-amber-600 bg-amber-500/10", icon: <Clock size={13} />, text: "排队中" },
    parsing: { color: "text-blue-600 bg-blue-500/10", icon: <Clock size={13} />, text: "解析中" },
    embedding: { color: "text-blue-600 bg-blue-500/10", icon: <Clock size={13} />, text: "向量化中" },
    needs_ocr: { color: "text-purple-600 bg-purple-500/10", icon: <ScanEye size={13} />, text: "需 OCR" },
    failed: { color: "text-red-600 bg-red-500/10", icon: <XCircle size={13} />, text: "失败" },
  };
  const b = map[s] || map.pending;
  return (
    <span className={`inline-flex items-center gap-1 text-[11px] px-2 py-1 rounded-lg ${b.color}`} title={err || ""}>
      {b.icon} {b.text}
    </span>
  );
};

export default function KnowledgeBasePage() {
  const { update, knowledgeBaseId } = useAppState();
  const [kbs, setKbs] = useState<KnowledgeBase[]>([]);
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [status, setStatus] = useState<RagStatus | null>(null);
  const [activeKb, setActiveKb] = useState<string>(knowledgeBaseId || "");
  const [showCreate, setShowCreate] = useState(false);
  const [newName, setNewName] = useState("");
  const [uploading, setUploading] = useState<number | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const [error, setError] = useState("");

  const refresh = useCallback(() => {
    kbApi.list().then((list) => {
      setKbs(list);
      if (!activeKb && list.length) setActiveKb(list[0].id);
    }).catch(() => {});
    ragApi.status().then(setStatus).catch(() => {});
  }, [activeKb]);

  useEffect(() => {
    refresh();
  }, [refresh]);

  useEffect(() => {
    if (activeKb) {
      docsApi.list(activeKb).then(setDocs).catch(() => setDocs([]));
      update({ knowledgeBaseId: activeKb, knowledgeBaseName: kbs.find((k) => k.id === activeKb)?.name || "" });
    }
  }, [activeKb, kbs]);

  const createKb = async () => {
    if (!newName.trim()) return;
    try {
      const kb = await kbApi.create({ name: newName.trim() });
      setNewName("");
      setShowCreate(false);
      setActiveKb(kb.id);
      refresh();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const uploadFiles = async (files: FileList | File[]) => {
    if (!activeKb) {
      setError("请先创建并选择知识库");
      return;
    }
    setError("");
    for (const file of Array.from(files)) {
      setUploading(0);
      try {
        await docsApi.upload(file, activeKb, setUploading);
      } catch (e: any) {
        setError(`${file.name}: ${e.message}`);
      } finally {
        setUploading(null);
      }
    }
    docsApi.list(activeKb).then(setDocs).catch(() => {});
    refresh();
  };

  const totalDocs = kbs.reduce((a, k) => a + k.document_count, 0);
  const totalChunks = kbs.reduce((a, k) => a + k.chunk_count, 0);

  return (
    <div className="h-full overflow-y-auto p-8">
      <div className="max-w-5xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-semibold">知识库管理</h1>
            <p className="text-sm text-muted dark:text-dark-muted mt-1">
              上传工业 PDF，本地 BGE-M3 向量化后存入 ChromaDB
            </p>
          </div>
          <button
            onClick={() => setShowCreate(true)}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-accent text-white text-sm font-medium hover:opacity-90 transition shadow-lift"
          >
            <Plus size={16} /> 新建知识库
          </button>
        </div>

        {/* Dashboard 卡片 */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          {[
            { label: "知识库数量", value: kbs.length, icon: Database },
            { label: "PDF 文件", value: totalDocs, icon: FileText },
            { label: "Chunk 总数", value: totalChunks, icon: HardDrive },
            {
              label: "Embedding 模型",
              value: status?.embedding_loaded ? "已加载" : "未加载",
              icon: Cpu,
              sub: status ? `${status.device} · ${status.embedding_model.split("/").pop()}` : "",
            },
          ].map(({ label, value, icon: Icon, sub }) => (
            <motion.div
              key={label}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="card-apple p-5"
            >
              <div className="flex items-center gap-2 text-muted dark:text-dark-muted text-xs mb-2">
                <Icon size={14} /> {label}
              </div>
              <div className="text-2xl font-semibold">{value}</div>
              {sub && <div className="text-[11px] text-muted dark:text-dark-muted mt-1 truncate">{sub}</div>}
            </motion.div>
          ))}
        </div>

        {/* 知识库选择 */}
        <div className="flex items-center gap-2 mb-4 flex-wrap">
          {kbs.map((kb) => (
            <button
              key={kb.id}
              onClick={() => setActiveKb(kb.id)}
              className={`px-4 py-2 rounded-xl text-sm font-medium transition ${
                activeKb === kb.id
                  ? "bg-accent text-white shadow-lift"
                  : "card-apple hover:shadow-lift"
              }`}
            >
              {kb.name}
              <span className="ml-1.5 text-xs opacity-70">{kb.document_count} 文件</span>
            </button>
          ))}
          {kbs.length === 0 && (
            <span className="text-sm text-muted dark:text-dark-muted">
              还没有知识库，点击右上角「新建知识库」开始。
            </span>
          )}
        </div>

        {error && (
          <div className="mb-4 text-sm text-red-500 bg-red-500/10 rounded-xl px-4 py-3">{error}</div>
        )}

        {/* 上传区 */}
        {activeKb && (
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragOver(true);
            }}
            onDragLeave={() => setDragOver(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragOver(false);
              uploadFiles(e.dataTransfer.files);
            }}
            onClick={() => fileRef.current?.click()}
            className={`mb-6 rounded-apple border-2 border-dashed p-10 text-center cursor-pointer transition ${
              dragOver
                ? "border-accent bg-accent/5"
                : "border-black/10 dark:border-white/10 hover:border-accent/50"
            }`}
          >
            <UploadCloud size={32} className="mx-auto text-accent mb-3" />
            <div className="font-medium">
              {uploading !== null ? `正在上传与向量化… ${uploading}%` : "拖拽 PDF 到此处，或点击选择文件"}
            </div>
            <div className="text-xs text-muted dark:text-dark-muted mt-1">
              支持多文件；仅 PDF；单文件最大 50MB
            </div>
            <input
              ref={fileRef}
              type="file"
              accept=".pdf"
              multiple
              hidden
              onChange={(e) => e.target.files && uploadFiles(e.target.files)}
            />
          </div>
        )}

        {/* 文件列表 */}
        {activeKb && (
          <div className="card-apple overflow-hidden">
            <div className="grid grid-cols-12 gap-3 px-5 py-3 text-xs text-muted dark:text-dark-muted border-b border-border dark:border-white/10 font-medium">
              <div className="col-span-5">文件名</div>
              <div className="col-span-2">大小</div>
              <div className="col-span-1">页数</div>
              <div className="col-span-1">Chunks</div>
              <div className="col-span-2">状态</div>
              <div className="col-span-1 text-right">操作</div>
            </div>
            {docs.length === 0 && (
              <div className="px-5 py-10 text-center text-sm text-muted dark:text-dark-muted">
                该知识库暂无文档
              </div>
            )}
            {docs.map((doc) => (
              <div
                key={doc.id}
                className="grid grid-cols-12 gap-3 px-5 py-3.5 items-center border-b border-border dark:border-white/5 last:border-0 hover:bg-black/[0.02] dark:hover:bg-white/[0.03] transition"
              >
                <div className="col-span-5 flex items-center gap-2 min-w-0">
                  <FileText size={15} className="text-accent flex-shrink-0" />
                  <div className="min-w-0">
                    <div className="truncate text-sm font-medium">{doc.filename}</div>
                    <div className="text-[11px] text-muted dark:text-dark-muted">
                      {new Date(doc.created_at).toLocaleString("zh-CN")}
                    </div>
                  </div>
                </div>
                <div className="col-span-2 text-sm text-muted dark:text-dark-muted">{fmtSize(doc.file_size)}</div>
                <div className="col-span-1 text-sm">{doc.page_count || "-"}</div>
                <div className="col-span-1 text-sm">{doc.chunk_count || "-"}</div>
                <div className="col-span-2">{statusBadge(doc.status, doc.error_message)}</div>
                <div className="col-span-1 flex justify-end gap-1">
                  <button
                    title="重建索引"
                    onClick={async () => {
                      await docsApi.reindex(doc.id).catch((e) => setError(e.message));
                      docsApi.list(activeKb).then(setDocs).catch(() => {});
                    }}
                    className="p-1.5 rounded-lg hover:bg-black/5 dark:hover:bg-white/10 text-muted dark:text-dark-muted transition"
                  >
                    <RefreshCw size={14} />
                  </button>
                  <button
                    title="删除"
                    onClick={async () => {
                      if (!confirm(`删除「${doc.filename}」及其向量？`)) return;
                      await docsApi.remove(doc.id).catch((e) => setError(e.message));
                      docsApi.list(activeKb).then(setDocs).catch(() => {});
                      refresh();
                    }}
                    className="p-1.5 rounded-lg hover:bg-red-500/10 text-red-500 transition"
                  >
                    <Trash2 size={14} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* 新建知识库弹窗 */}
      {showCreate && (
        <div className="fixed inset-0 bg-black/30 backdrop-blur-sm flex items-center justify-center z-50" onClick={() => setShowCreate(false)}>
          <motion.div
            initial={{ scale: 0.95, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            onClick={(e) => e.stopPropagation()}
            className="card-apple w-[400px] p-6"
          >
            <h3 className="font-semibold mb-4">新建知识库</h3>
            <input
              autoFocus
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && createKb()}
              placeholder="知识库名称，如：电机维修手册库"
              className="w-full px-4 py-2.5 rounded-xl border border-border dark:border-white/10 bg-transparent outline-none focus:ring-2 focus:ring-accent/40 text-sm mb-4"
            />
            <div className="flex justify-end gap-2">
              <button onClick={() => setShowCreate(false)} className="px-4 py-2 rounded-xl text-sm hover:bg-black/5 dark:hover:bg-white/10 transition">
                取消
              </button>
              <button onClick={createKb} className="px-4 py-2 rounded-xl bg-accent text-white text-sm font-medium hover:opacity-90 transition">
                创建
              </button>
            </div>
          </motion.div>
        </div>
      )}
    </div>
  );
}
