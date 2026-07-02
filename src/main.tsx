import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { PreferencesProvider } from "./context/PreferencesContext";
import { SyncProgressProvider } from "./context/SyncProgressContext";
import App from "./App";
import "./styles/tokens.css";
import "./lib/i18n";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5_000,
      retry: 2,
    },
  },
});

createRoot(document.getElementById("root") as HTMLElement).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <PreferencesProvider>
        <SyncProgressProvider>
          <App />
        </SyncProgressProvider>
      </PreferencesProvider>
    </QueryClientProvider>
  </StrictMode>,
);
