import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/layout/AppShell";
import { Dashboard } from "./pages/Dashboard";
import { Market } from "./pages/Market";
import { Backtest } from "./pages/Backtest";
import { Trading } from "./pages/Trading";
import { Strategies } from "./pages/Strategies";
import { Settings } from "./pages/Settings";
import { Monitoring } from "./pages/Monitoring";
import { TradeLog } from "./pages/TradeLog";
import "./App.css";

export default function App() {
  return (
    <BrowserRouter>
      <AppShell>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/market" element={<Market />} />
          <Route path="/trading" element={<Trading />} />
          <Route path="/backtest" element={<Backtest />} />
          <Route path="/strategies" element={<Strategies />} />
          <Route path="/monitoring" element={<Monitoring />} />
          <Route path="/trade-log" element={<TradeLog />} />
          <Route path="/settings" element={<Settings />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AppShell>
    </BrowserRouter>
  );
}
