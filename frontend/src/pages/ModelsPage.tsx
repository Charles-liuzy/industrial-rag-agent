import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  Plus,
  Star,
  Trash2,
  Pencil,
  Zap,
  Eye,
  EyeOff,
  XCircle,
  CheckCircle2,
  Loader2,
} from "lucide-react";
import { modelsApi } from "../services/api";
import { useAppState } from "../hooks/useAppState";
import type { LLMModel } from "../types";

const PROVIDERS = [
  { value: "openai", label: "OpenAI" },
  { value: "deepseek", label: "DeepSeek" },
  { value: "qwen", label: "通义千问" },
  { value: "zhipu", label: "智谱 AI" },
  { value: "ollama", label: "Ollama（本地）" },
  { value: "openai_compatible", label: "OpenAI 兼容" },
  { value: "custom", label: "自定义 Base URL" },
];

const emptyForm = {
  provider: "deepseek",
  name: "",
  model_name: "deepseek-chat",
  api_key: "",
  base_url: "",
  temperature: 0.3,
  max_tokens: 4096,
  timeout: 60,
};

export default function ModelsPage() {
  const { update, modelConfigId } = useAppState();
  const [models, setModels] = useState<LLMModel[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState<LLMModel | null>(null);
  const [form, setForm] = useState({ ...emptyForm });
  const [showKey, setShowKey] = useState(false);
  const [testing, setTesting] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<Record<string, { ok: boolean; message: string }>>({});
  const [error, setError] = useState("");

  const refresh = () => modelsApi.list().then(setModels).catch(() => {});
  useEffect(() => {
    refresh();
  }, []);

  const openCreate = () => {
    setEditing(null);
    setForm({ ...emptyForm });
    setShowForm(true);
  };

  const openEdit = (m: LLMModel) => {
    setEditing(m);
    setForm({
      provider: m.provider,
      name: m.name,
      model_name: m.model_name,
      api_key: "",
      base_url: m.base_url,
      temperature: m.temperature,
      max_tokens: m.max_tokens,
      timeout: m.timeout,
    });
    setShowForm(true);
  };

  const save = async () => {
    setError("");
    try {
      if (editing) {
        const payload: Record<string, unknown> = {
          provider: form.provider,
          name: form.name,
          model_name: form.model_name,
          base_url: form.base_url,
          temperature: form.temperature,
          max_tokens: form.max_tokens,
          timeout: form.timeout,
        };
        if (form.api_key) payload.api_key = form.api_key;
        const updated = await modelsApi.update(editing.id, payload);
        if (modelConfigId === updated.id)
          update({ modelName: updated.name });
      } else {
        await modelsApi.create({ ...form });
      }
      setShowForm(false);
      refresh();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const test = async (id: string) => {
    setTesting(id);
    setTestResult((r) => ({ ...r, [id]: { ok: true, message: "测试中…" } }));
    try {
      const res = await modelsApi.test(id);
      setTestResult((r) => ({ ...r, [id]: res }));
    } catch (e: any) {
      setTestResult((r) => ({ ...r, [id]: { ok: false, message: e.message } }));
    } finally {
      setTesting(null);
    }
  };

  const setDefault = async (m: LLMModel) => {
    await modelsApi.update(m.id, { is_default: true }).catch((e) => setError(e.message));
    refresh();
  };

  const selectForChat = (m: LLMModel) => {
    update({ modelConfigId: m.id, modelName: m.name });
  };

  const remove = async (m: LLMModel) => {
    if (!confirm(`删除模型「${m.name}」？`)) return;
    await modelsApi.remove(m.id).catch((e) => setError(e.message));
    if (modelConfigId === m.id) update({ modelConfigId: null, modelName: "" });
    refresh();
  };

  const inputCls =
    "w-full px-4 py-2.5 rounded-xl border border-border dark:border-white/10 bg-transparent outline-none focus:ring-2 focus:ring-accent/40 text-sm";

  return (
    <div className="h-full overflow-y-auto p-8">
      <div className="max-w-5xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-semibold">模型管理</h1>
            <p className="text-sm text-muted dark:text-dark-muted mt-1">
              配置大语言模型 API，API Key 本地加密存储，不会明文返回
            </p>
          </div>
          <button
            onClick={openCreate}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-accent text-white text-sm font-medium hover:opacity-90 transition shadow-lift"
          >
            <Plus size={16} /> 添加模型
          </button>
        </div>

        {error && (
          <div className="mb-4 text-sm text-red-500 bg-red-500/10 rounded-xl px-4 py-3">{error}</div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {models.map((m) => {
            const tr = testResult[m.id];
            const selected = modelConfigId === m.id;
            return (
              <motion.div key={m.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
                <div
                  className={`card-apple p-5 cursor-pointer transition ${
                    selected ? "ring-2 ring-accent/50" : "hover:shadow-lift"
                  }`}
                  onClick={() => selectForChat(m)}
                >
                  <div className="flex items-start justify-between mb-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-semibold">{m.name}</span>
                        {m.is_default && (
                          <span className="text-[11px] px-2 py-0.5 rounded-full bg-accent/10 text-accent">
                            默认模型
                          </span>
                        )}
                        {selected && (
                          <span className="text-[11px] px-2 py-0.5 rounded-full bg-green-500/10 text-green-600">
                            当前对话
                          </span>
                        )}
                      </div>
                      <div className="text-xs text-muted dark:text-dark-muted mt-1">
                        {PROVIDERS.find((p) => p.value === m.provider)?.label || m.provider} · {m.model_name}
                      </div>
                    </div>
                    <div className="flex gap-1" onClick={(e) => e.stopPropagation()}>
                      <button
                        title="设为默认"
                        onClick={() => setDefault(m)}
                        className="p-1.5 rounded-lg hover:bg-black/5 dark:hover:bg-white/10 text-muted dark:text-dark-muted transition"
                      >
                        <Star size={15} className={m.is_default ? "fill-accent text-accent" : ""} />
                      </button>
                      <button
                        title="编辑"
                        onClick={() => openEdit(m)}
                        className="p-1.5 rounded-lg hover:bg-black/5 dark:hover:bg-white/10 text-muted dark:text-dark-muted transition"
                      >
                        <Pencil size={15} />
                      </button>
                      <button
                        title="删除"
                        onClick={() => remove(m)}
                        className="p-1.5 rounded-lg hover:bg-red-500/10 text-red-500 transition"
                      >
                        <Trash2 size={15} />
                      </button>
                    </div>
                  </div>

                  <div className="text-xs text-muted dark:text-dark-muted space-y-1 mb-3">
                    <div className="truncate">Base URL: {m.base_url || "（提供商默认）"}</div>
                    <div>
                      API Key: {m.api_key_masked || "（未设置）"} · temperature {m.temperature} · max_tokens{" "}
                      {m.max_tokens}
                    </div>
                  </div>

                  <div className="flex items-center gap-2" onClick={(e) => e.stopPropagation()}>
                    <button
                      onClick={() => test(m.id)}
                      disabled={testing === m.id}
                      className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-accent/10 text-accent text-xs font-medium hover:bg-accent/20 transition disabled:opacity-50"
                    >
                      {testing === m.id ? <Loader2 size={13} className="animate-spin" /> : <Zap size={13} />}
                      测试连接
                    </button>
                    {tr && (
                      <span
                        className={`flex items-center gap-1 text-xs ${
                          tr.message === "测试中…"
                            ? "text-muted dark:text-dark-muted"
                            : tr.ok
                              ? "text-green-600"
                              : "text-red-500"
                        }`}
                      >
                        {tr.message !== "测试中…" &&
                          (tr.ok ? <CheckCircle2 size={13} /> : <XCircle size={13} />)}
                        <span className="max-w-[280px] truncate" title={tr.message}>
                          {tr.message}
                        </span>
                      </span>
                    )}
                  </div>
                </div>
              </motion.div>
            );
          })}
        </div>

        {models.length === 0 && (
          <div className="text-center py-16 text-sm text-muted dark:text-dark-muted">
            尚未配置任何模型。点击「添加模型」，填入你的 API Key 后即可开始问答。
          </div>
        )}
      </div>

      {/* 添加/编辑弹窗 */}
      {showForm && (
        <div
          className="fixed inset-0 bg-black/30 backdrop-blur-sm flex items-center justify-center z-50 overflow-y-auto"
          onClick={() => setShowForm(false)}
        >
          <motion.div
            initial={{ scale: 0.95, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            onClick={(e) => e.stopPropagation()}
            className="card-apple w-[460px] p-6 my-8"
          >
            <h3 className="font-semibold mb-4">{editing ? "编辑模型" : "添加模型"}</h3>
            <div className="space-y-3">
              <div>
                <label className="text-xs text-muted dark:text-dark-muted">提供商</label>
                <select
                  value={form.provider}
                  onChange={(e) => setForm({ ...form, provider: e.target.value })}
                  className={inputCls}
                >
                  {PROVIDERS.map((p) => (
                    <option key={p.value} value={p.value}>
                      {p.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs text-muted dark:text-dark-muted">名称</label>
                  <input
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    placeholder="如：DeepSeek 主模型"
                    className={inputCls}
                  />
                </div>
                <div>
                  <label className="text-xs text-muted dark:text-dark-muted">模型名</label>
                  <input
                    value={form.model_name}
                    onChange={(e) => setForm({ ...form, model_name: e.target.value })}
                    placeholder="如：deepseek-chat"
                    className={inputCls}
                  />
                </div>
              </div>
              <div>
                <label className="text-xs text-muted dark:text-dark-muted">
                  Base URL（留空使用提供商默认）
                </label>
                <input
                  value={form.base_url}
                  onChange={(e) => setForm({ ...form, base_url: e.target.value })}
                  placeholder={
                    form.provider === "ollama" ? "http://localhost:11434/v1" : "https://..."
                  }
                  className={inputCls}
                />
              </div>
              <div>
                <label className="text-xs text-muted dark:text-dark-muted">
                  API Key{editing && "（留空则不修改）"}
                </label>
                <div className="relative">
                  <input
                    type={showKey ? "text" : "password"}
                    value={form.api_key}
                    onChange={(e) => setForm({ ...form, api_key: e.target.value })}
                    placeholder="sk-..."
                    className={`${inputCls} pr-10`}
                  />
                  <button
                    onClick={() => setShowKey(!showKey)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-muted dark:text-dark-muted"
                  >
                    {showKey ? <EyeOff size={15} /> : <Eye size={15} />}
                  </button>
                </div>
              </div>
              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="text-xs text-muted dark:text-dark-muted">Temperature</label>
                  <input
                    type="number"
                    step="0.1"
                    value={form.temperature}
                    onChange={(e) => setForm({ ...form, temperature: parseFloat(e.target.value) || 0 })}
                    className={inputCls}
                  />
                </div>
                <div>
                  <label className="text-xs text-muted dark:text-dark-muted">Max Tokens</label>
                  <input
                    type="number"
                    value={form.max_tokens}
                    onChange={(e) => setForm({ ...form, max_tokens: parseInt(e.target.value) || 4096 })}
                    className={inputCls}
                  />
                </div>
                <div>
                  <label className="text-xs text-muted dark:text-dark-muted">超时(s)</label>
                  <input
                    type="number"
                    value={form.timeout}
                    onChange={(e) => setForm({ ...form, timeout: parseFloat(e.target.value) || 60 })}
                    className={inputCls}
                  />
                </div>
              </div>
            </div>
            <div className="flex justify-end gap-2 mt-5">
              <button
                onClick={() => setShowForm(false)}
                className="px-4 py-2 rounded-xl text-sm hover:bg-black/5 dark:hover:bg-white/10 transition"
              >
                取消
              </button>
              <button
                onClick={save}
                className="px-4 py-2 rounded-xl bg-accent text-white text-sm font-medium hover:opacity-90 transition"
              >
                保存
              </button>
            </div>
          </motion.div>
        </div>
      )}
    </div>
  );
}
