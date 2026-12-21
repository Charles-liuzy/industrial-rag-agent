export interface LLMModel {
  id: string;
  provider: string;
  name: string;
  model_name: string;
  base_url: string;
  temperature: number;
  max_tokens: number;
  timeout: number;
  is_default: boolean;
  api_key_masked: string;
  created_at: string;
}

export interface KnowledgeBase {
  id: string;
  name: string;
  description: string;
  chunk_size: number;
  chunk_overlap: number;
  document_count: number;
  chunk_count: number;
  created_at: string;
}

export interface DocumentItem {
  id: string;
  knowledge_base_id: string;
  filename: string;
  file_size: number;
  page_count: number;
  chunk_count: number;
  status: string;
  error_message: string;
  created_at: string;
}

export interface SourceRef {
  source: string;
  page: number;
  chunk_id: string;
  score: number;
  content: string;
}

export interface ToolCall {
  name: string;
  input: Record<string, unknown>;
  status?: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: SourceRef[];
  tool_calls?: ToolCall[];
  thinking?: string[];
  streaming?: boolean;
}

export interface SSEEvent {
  event: string;
  data: any;
}

export interface ConversationMeta {
  id: string;
  title: string;
  knowledge_base_id: string | null;
  model_config_id: string | null;
  created_at: string;
  message_count: number;
}

export interface RagStatus {
  embedding_model: string;
  embedding_loaded: boolean;
  device: string;
  chroma_dir: string;
  chroma_size_bytes: number;
}
