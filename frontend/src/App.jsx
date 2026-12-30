import { lazy, Suspense } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router'
import AppLayout from './components/AppLayout.jsx'
import PublicLayout from './components/PublicLayout.jsx'
import { useSystemHealth } from './hooks/useSystemHealth.js'
import AuthPendingPage from './pages/AuthPendingPage.jsx'
import BatteriesPage from './pages/BatteriesPage.jsx'
import BatteryDetailPage from './pages/BatteryDetailPage.jsx'
import IngestionsPage from './pages/IngestionsPage.jsx'
import LandingPage from './pages/LandingPage.jsx'
import NotFoundPage from './pages/NotFoundPage.jsx'
import RoadmapModulePage from './pages/RoadmapModulePage.jsx'

// Lazy-load DashboardPage so Recharts is never downloaded on the public landing page (`/`).
const DashboardPage = lazy(() => import('./pages/DashboardPage.jsx'))

function DashboardFallback() {
  return (
    <div
      role="status"
      aria-live="polite"
      className="flex min-h-[24rem] items-center justify-center rounded-2xl border border-slate-800/80 bg-slate-900/50 text-sm text-slate-400"
    >
      Loading dashboard workspace…
    </div>
  )
}

function AppRoutes() {
  const health = useSystemHealth()

  return (
    <Routes>
      {/* Public B2B entry & Step 2C auth handoff routes */}
      <Route
        path="/"
        element={
          <PublicLayout>
            <LandingPage />
          </PublicLayout>
        }
      />
      <Route
        path="/login"
        element={
          <PublicLayout>
            <AuthPendingPage mode="login" health={health} />
          </PublicLayout>
        }
      />
      <Route
        path="/signup"
        element={
          <PublicLayout>
            <AuthPendingPage mode="signup" health={health} />
          </PublicLayout>
        }
      />

      {/* Interactive Demo & Preserved Workspace routes */}
      <Route
        path="/demo"
        element={
          <AppLayout health={health}>
            <Suspense fallback={<DashboardFallback />}>
              <DashboardPage health={health} demoMode />
            </Suspense>
          </AppLayout>
        }
      />
      <Route
        path="/dashboard"
        element={
          <AppLayout health={health}>
            <Suspense fallback={<DashboardFallback />}>
              <DashboardPage health={health} />
            </Suspense>
          </AppLayout>
        }
      />
      <Route
        path="/batteries"
        element={
          <AppLayout health={health}>
            <BatteriesPage />
          </AppLayout>
        }
      />
      <Route
        path="/batteries/:batteryId"
        element={
          <AppLayout health={health}>
            <BatteryDetailPage />
          </AppLayout>
        }
      />
      <Route
        path="/ingestions"
        element={
          <AppLayout health={health}>
            <IngestionsPage />
          </AppLayout>
        }
      />
      <Route
        path="/roadmap/:moduleSlug"
        element={
          <AppLayout health={health}>
            <RoadmapModulePage />
          </AppLayout>
        }
      />
      <Route
        path="*"
        element={
          <AppLayout health={health}>
            <NotFoundPage />
          </AppLayout>
        }
      />
    </Routes>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  )
}
