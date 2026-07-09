import { Routes, Route } from "react-router-dom";
import Layout from "./components/Layout";
import Dashboard from "./pages/Dashboard";
import Generate from "./pages/Generate";
import Drafts from "./pages/Drafts";
import DraftDetail from "./pages/DraftDetail";
import Calendar from "./pages/Calendar";
import Analytics from "./pages/Analytics";
import Profile from "./pages/Profile";
import Creatives from "./pages/Creatives";
import Intelligence from "./pages/Intelligence";
import History from "./pages/History";
import Reports from "./pages/Reports";
import Strategy from "./pages/Strategy";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="generate" element={<Generate />} />
        <Route path="drafts" element={<Drafts />} />
        <Route path="drafts/:id" element={<DraftDetail />} />
        <Route path="calendar" element={<Calendar />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="profile" element={<Profile />} />
        <Route path="posts/:postId/creatives" element={<Creatives />} />
        <Route path="intelligence" element={<Intelligence />} />
        <Route path="history" element={<History />} />
        <Route path="reports" element={<Reports />} />
        <Route path="strategy" element={<Strategy />} />
      </Route>
    </Routes>
  );
}
