import { useEffect, useState } from "react";
import { Route, Routes, useNavigate } from "react-router-dom";
import AppLayout from "./layouts/AppLayout";
import ErrorBoundary from "./components/ErrorBoundary";
import ChatPage from "./pages/ChatPage";
import KnowledgeBasePage from "./pages/KnowledgeBasePage";
import ModelsPage from "./pages/ModelsPage";
import SettingsPage from "./pages/SettingsPage";
import { AppContext, type AppState } from "./hooks/useAppState";

export default function App() {
  const [state, setState] = useState<AppState>({
    dark: localStorage.getItem("theme") === "dark",
    knowledgeBaseId: localStorage.getItem("kb_id") || null,
    modelConfigId: localStorage.getItem("model_id") || null,
    knowledgeBaseName: localStorage.getItem("kb_name") || "",
    modelName: localStorage.getItem("model_name") || "",
    agentStatus: "idle",
    conversationTitle: "新对话",
    connection: "checking",
  });
  const navigate = useNavigate();

  useEffect(() => {
    document.documentElement.classList.toggle("dark", state.dark);
    localStorage.setItem("theme", state.dark ? "dark" : "light");
  }, [state.dark]);

  const update = (patch: Partial<AppState>) => {
    setState((s) => {
      const next = { ...s, ...patch };
      if (patch.knowledgeBaseId !== undefined)
        patch.knowledgeBaseId
          ? (localStorage.setItem("kb_id", patch.knowledgeBaseId),
            localStorage.setItem("kb_name", patch.knowledgeBaseName ?? ""))
          : (localStorage.removeItem("kb_id"), localStorage.removeItem("kb_name"));
      if (patch.modelConfigId !== undefined)
        patch.modelConfigId
          ? (localStorage.setItem("model_id", patch.modelConfigId),
            localStorage.setItem("model_name", patch.modelName ?? ""))
          : (localStorage.removeItem("model_id"), localStorage.removeItem("model_name"));
      return next;
    });
  };

  return (
    <AppContext.Provider value={{ ...state, update }}>
      <ErrorBoundary>
        <Routes>
          <Route element={<AppLayout />}>
            <Route path="/" element={<ChatPage />} />
            <Route path="/chat" element={<ChatPage />} />
            <Route path="/knowledge" element={<KnowledgeBasePage />} />
            <Route path="/models" element={<ModelsPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="*" element={<ChatPage />} />
          </Route>
        </Routes>
      </ErrorBoundary>
    </AppContext.Provider>
  );
}
