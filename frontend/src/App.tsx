import { Routes, Route } from "react-router-dom";
import { AppShell } from "@/components/AppShell";
import { Dashboard } from "@/pages/Dashboard";
import { FeedbackList } from "@/pages/FeedbackList";
import { BriefView } from "@/pages/BriefView";
import { Settings } from "@/pages/Settings";

export default function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/feedback" element={<FeedbackList />} />
        <Route path="/brief" element={<BriefView />} />
        <Route path="/settings" element={<Settings />} />
      </Route>
    </Routes>
  );
}
