/** REST API 与 SSE 客户端封装 */
import type {
  DocumentItem,
  KnowledgeBase,
  LLMModel,
  RagStatus,
  SSEEvent,
  ConversationMeta,
} from "../types";

const BASE = "/api";

export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init);
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || JSON.stringify(body);
    } catch {
      /* ignore */
    }
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return res.json();
}

// ---------- 模型 ----------
export const modelsApi = {
  list: () => request<LLMModel[]>("/models"),
  create: (data: Partial<LLMModel> & { api_key?: string }) =>
    request<LLMModel>("/models", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    }),
  update: (id: string, data: Record<string, unknown>) =>
    request<LLMModel>(`/models/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    }),
  remove: (id: string) =>
    request<{ ok: boolean }>(`/models/${id}`, { method: "DELETE" }),
  test: (id: string) =>
    request<{ ok: boolean; latency_ms: number; message: string }>(`/models/${id}/test`, {
      method: "POST",
    }),
};

// ---------- 知识库 ----------
export const kbApi = {
  list: () => request<KnowledgeBase[]>("/knowledge-bases"),
  create: (data: { name: string; description?: string; chunk_size?: number; chunk_overlap?: number }) =>
    request<KnowledgeBase>("/knowledge-bases", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    }),
  remove: (id: string) =>
    request<{ ok: boolean }>(`/knowledge-bases/${id}`, { method: "DELETE" }),
  stats: (id: string) =>
    request<{ document_count: number; chunk_count: number; vector_count: number }>(
      `/knowledge-bases/${id}/stats`
    ),
};

// ---------- 文档 ----------
export const docsApi = {
  list: (kbId?: string) =>
    request<DocumentItem[]>(`/documents${kbId ? `?knowledge_base_id=${kbId}` : ""}`),
  upload: async (file: File, kbId: string, onProgress?: (pct: number) => void) => {
    // fetch 不支持上传进度，使用 XMLHttpRequest
    return new Promise<DocumentItem>((resolve, reject) => {
      const form = new FormData();
      form.append("file", file);
      const xhr = new XMLHttpRequest();
      xhr.open("POST", `${BASE}/documents/upload?knowledge_base_id=${kbId}`);
      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable && onProgress) onProgress(Math.round((e.loaded / e.total) * 100));
      };
      xhr.onload = () => {
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(JSON.parse(xhr.responseText));
        } else {
          let msg = xhr.statusText;
          try {
            msg = JSON.parse(xhr.responseText).detail || msg;
          } catch {
            /* ignore */
          }
          reject(new Error(msg));
        }
      };
      xhr.onerror = () => reject(new Error("网络错误"));
      xhr.send(form);
    });
  },
  remove: (id: string) => request<{ ok: boolean }>(`/documents/${id}`, { method: "DELETE" }),
  reindex: (id: string) =>
    request<DocumentItem>(`/documents/${id}/reindex`, { method: "POST" }),
};

// ---------- RAG ----------
export const ragApi = {
  search: (data: Record<string, unknown>) =>
    request<{ query: string; results: unknown[] }>("/rag/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    }),
  status: () => request<RagStatus>("/rag/status"),
};

// ---------- 对话 ----------
export const chatApi = {
  list: () => request<ConversationMeta[]>("/conversations"),
  get: (id: string) =>
    request<{ id: string; title: string; messages: any[] }>(`/conversations/${id}`),
  remove: (id: string) => request<{ ok: boolean }>(`/conversations/${id}`, { method: "DELETE" }),
};

// ---------- SSE ----------
export async function* streamChat(payload: {
  message: string;
  conversation_id?: string | null;
  model_config_id?: string | null;
  knowledge_base_id?: string | null;
}, signal?: AbortSignal): AsyncGenerator<SSEEvent> {
  const res = await fetch(`${BASE}/agent/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
  if (!res.ok || !res.body) {
    let msg = "请求失败";
    try {
      msg = (await res.json()).detail || msg;
    } catch {
      /* ignore */
    }
    throw new Error(msg);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop() ?? "";
    for (const part of parts) {
      const line = part.trim();
      if (!line.startsWith("data:")) continue;
      try {
        yield JSON.parse(line.slice(5));
      } catch {
        /* 忽略不完整块 */
      }
    }
  }
}
