import { BrowserRouter, Routes, Route } from "react-router-dom";
import Sidebar from "./components/Sidebar";
import OverviewPage from "./pages/OverviewPage";
import FlowPage from "./pages/FlowPage";
import DependenciesPage from "./pages/DependenciesPage";
import RisksPage from "./pages/RisksPage";
import ConfluencePageView from "./pages/ConfluencePage";
import SyncPage from "./pages/SyncPage";

export default function App() {
  return (
    <BrowserRouter>
      <div style={{ display: "flex", minHeight: "100vh", background: "#f1f5f9" }}>
        <Sidebar />
        <main style={{ flex: 1, padding: "24px 32px", overflow: "auto" }}>
          <Routes>
            <Route path="/" element={<OverviewPage />} />
            <Route path="/flow" element={<FlowPage />} />
            <Route path="/dependencies" element={<DependenciesPage />} />
            <Route path="/risks" element={<RisksPage />} />
            <Route path="/confluence" element={<ConfluencePageView />} />
            <Route path="/sync" element={<SyncPage />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}
