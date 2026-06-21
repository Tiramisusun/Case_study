import { NavLink, Route, Routes } from "react-router-dom";
import MapView from "./views/MapView";
import OnboardingWizard from "./views/OnboardingWizard";
import OpsDashboard from "./views/OpsDashboard";
import ReportsPage from "./views/ReportsPage";

export default function App() {
  return (
    <>
      <nav className="app-nav">
        <NavLink to="/onboarding" className={({ isActive }) => (isActive ? "active" : "")}>
          商户入驻
        </NavLink>
        <NavLink to="/reports" className={({ isActive }) => (isActive ? "active" : "")}>
          商户报表
        </NavLink>
        <NavLink to="/ops" className={({ isActive }) => (isActive ? "active" : "")}>
          运营后台
        </NavLink>
        <NavLink to="/ops/map" className={({ isActive }) => (isActive ? "active" : "")}>
          房源地图
        </NavLink>
      </nav>
      <Routes>
        <Route path="/" element={<OnboardingWizard />} />
        <Route path="/onboarding" element={<OnboardingWizard />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/ops" element={<OpsDashboard />} />
        <Route path="/ops/map" element={<MapView />} />
      </Routes>
    </>
  );
}
