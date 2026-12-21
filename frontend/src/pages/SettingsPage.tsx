import { useEffect, useState } from "react";
import { request as apiRequest } from "../services/api";
import { Save } from "lucide-react";

export default function SettingsPage() {
  const [form, setForm] = useState({
    chunk_size: 800,
    chunk_overlap: 120,
    top_k: 5,
    similarity_threshold: 0.3,
    embedding_model_path: "BAAI/bge-m3",
  });
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest<Record<string, string>>("/settings").then((s) => {
      setForm((f) => ({
        ...f,
        chunk_size: parseInt(s.chunk_size || "800") || 800,
        chunk_overlap: parseInt(s.chunk_overlap || "120") || 120,
        top_k: parseInt(s.top_k || "5") || 5,
        similarity_threshold: parseFloat(s.similarity_threshold || "0.3") || 0.3,
        embedding_model_path: s.embedding_model_path || "BAAI/bge-m3",
      }));
    }).catch(() => {});
  }, []);

  const save = async () => {
    setError("");
    try {
      await apiRequest("/settings", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    } catch (e: any) {
      setError(e.message);
    }
  };

  const inputCls =
    "w-full px-4 py-2.5 rounded-xl border border-border dark:border-white/10 bg-transparent outline-none focus:ring-2 focus:ring-accent/40 text-sm";

  return (
    <div className="h-full overflow-y-auto p-8">
      <div className="max-w-2xl mx-auto">
        <h1 className="text-2xl font-semibold mb-1">系统设置</h1>
        <p className="text-sm text-muted dark:text-dark-muted mb-6">
          文本切片、检索与 Embedding 参数（对新入库文档生效）
        </p>

        {error && (
          <div className="mb-4 text-sm text-red-500 bg-red-500/10 rounded-xl px-4 py-3">{error}</div>
        )}

        <div className="card-apple p-6 space-y-5">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-xs text-muted dark:text-dark-muted">切片大小 Chunk Size</label>
              <input
                type="number"
                value={form.chunk_size}
                onChange={(e) => setForm({ ...form, chunk_size: parseInt(e.target.value) || 800 })}
                className={inputCls}
              />
            </div>
            <div>
              <label className="text-xs text-muted dark:text-dark-muted">重叠 Chunk Overlap</label>
              <input
                type="number"
                value={form.chunk_overlap}
                onChange={(e) => setForm({ ...form, chunk_overlap: parseInt(e.target.value) || 120 })}
                className={inputCls}
              />
            </div>
            <div>
              <label className="text-xs text-muted dark:text-dark-muted">默认 Top-K</label>
              <input
                type="number"
                value={form.top_k}
                onChange={(e) => setForm({ ...form, top_k: parseInt(e.target.value) || 5 })}
                className={inputCls}
              />
            </div>
            <div>
              <label className="text-xs text-muted dark:text-dark-muted">相似度阈值</label>
              <input
                type="number"
                step="0.05"
                value={form.similarity_threshold}
                onChange={(e) =>
                  setForm({ ...form, similarity_threshold: parseFloat(e.target.value) || 0 })
                }
                className={inputCls}
              />
            </div>
          </div>
          <div>
            <label className="text-xs text-muted dark:text-dark-muted">
              Embedding 模型（HF 名称或本地路径，修改后重启生效）
            </label>
            <input
              value={form.embedding_model_path}
              onChange={(e) => setForm({ ...form, embedding_model_path: e.target.value })}
              className={inputCls}
            />
          </div>
          <div className="flex items-center gap-3 pt-1">
            <button
              onClick={save}
              className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-accent text-white text-sm font-medium hover:opacity-90 transition"
            >
              <Save size={15} /> 保存设置
            </button>
            {saved && <span className="text-sm text-green-600">已保存</span>}
          </div>
        </div>

        <div className="card-apple p-6 mt-6 text-xs text-muted dark:text-dark-muted leading-6">
          <div className="font-medium text-sm text-foreground dark:text-dark-foreground mb-2">数据与隐私说明</div>
          所有 PDF 文件、向量数据与配置均保存在本地 data/ 目录。调用外部大模型 API 时，
          检索到的文档片段会作为上下文发送给对应模型提供商；如需完全本地运行，请通过 Ollama
          接入本地开源大模型（如 Qwen2.5），Embedding 始终由本地 BGE-M3 完成。
        </div>
      </div>
    </div>
  );
}
