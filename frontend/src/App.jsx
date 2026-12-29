import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import AppLayout from './components/AppLayout.jsx'
import { useSystemHealth } from './hooks/useSystemHealth.js'
import BatteriesPage from './pages/BatteriesPage.jsx'
import BatteryDetailPage from './pages/BatteryDetailPage.jsx'
import DashboardPage from './pages/DashboardPage.jsx'
import IngestionsPage from './pages/IngestionsPage.jsx'
import NotFoundPage from './pages/NotFoundPage.jsx'
import RoadmapModulePage from './pages/RoadmapModulePage.jsx'

function AppShell() {
  const health = useSystemHealth()

  return (
    <AppLayout health={health}>
      <Routes>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<DashboardPage health={health} />} />
        <Route path="/batteries" element={<BatteriesPage />} />
        <Route path="/batteries/:batteryId" element={<BatteryDetailPage />} />
        <Route path="/ingestions" element={<IngestionsPage />} />
        <Route path="/roadmap/:moduleSlug" element={<RoadmapModulePage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </AppLayout>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AppShell />
    </BrowserRouter>
  )
}
