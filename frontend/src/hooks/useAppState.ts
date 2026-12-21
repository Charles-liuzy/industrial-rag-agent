import { createContext, useContext } from "react";

export type AgentStatus = "idle" | "thinking" | "tool" | "streaming";

export interface AppState {
  dark: boolean;
  knowledgeBaseId: string | null;
  knowledgeBaseName: string;
  modelConfigId: string | null;
  modelName: string;
  agentStatus: AgentStatus;
  conversationTitle: string;
  connection: "ok" | "down" | "checking";
}

export interface AppContextType extends AppState {
  update: (patch: Partial<AppState>) => void;
}

export const AppContext = createContext<AppContextType>({
  dark: false,
  knowledgeBaseId: null,
  knowledgeBaseName: "",
  modelConfigId: null,
  modelName: "",
  agentStatus: "idle",
  conversationTitle: "新对话",
  connection: "checking",
  update: () => {},
});

export const useAppState = () => useContext(AppContext);
