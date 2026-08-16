import { Navigate, NavLink, Route, Routes, useLocation } from 'react-router-dom'

import { getToken, setToken } from './lib/api'
import { filterSearch } from './lib/filters'
import Login from './pages/Login'
import Portfolio from './pages/Portfolio'
import ProjectDetail from './pages/ProjectDetail'
import Programs from './pages/Programs'
import ProgramDetail from './pages/ProgramDetail'
import Utilization from './pages/Utilization'
import TimeEntries from './pages/TimeEntries'
import ImportPage from './pages/ImportPage'
import AdminEmployees from './pages/AdminEmployees'
import AdminBlendedRates from './pages/AdminBlendedRates'
import AdminProjects from './pages/AdminProjects'
import AdminPrograms from './pages/AdminPrograms'
import SettingsPage from './pages/SettingsPage'

function Shell({ children }: { children: React.ReactNode }) {
  const location = useLocation()
  const search = filterSearch(new URLSearchParams(location.search))
  return (
    <div className="app">
      <aside className="sidebar">
        <h1>Project Financials</h1>
        <div className="env">Local internal build</div>
        <nav>
          <div className="group">Analyze</div>
          <NavLink to={`/${search}`} end>
            Portfolio
          </NavLink>
          <NavLink to={`/programs${search}`}>Programs</NavLink>
          <NavLink to={`/utilization${search}`}>Utilization</NavLink>
          <NavLink to={`/time-entries${search}`}>Time entries</NavLink>
          <div className="group">Data</div>
          <NavLink to="/imports">Import ClickTime</NavLink>
          <div className="group">Admin</div>
          <NavLink to="/admin/projects">Projects &amp; budgets</NavLink>
          <NavLink to="/admin/programs">Programs</NavLink>
          <NavLink to="/admin/employees">Employees &amp; rates</NavLink>
          <NavLink to="/admin/blended-rates">Blended rates</NavLink>
          <NavLink to="/admin/settings">Settings</NavLink>
        </nav>
        <div className="signout">
          <button
            onClick={() => {
              setToken(null)
              window.location.assign('/login')
            }}
          >
            Sign out
          </button>
        </div>
      </aside>
      <main className="content">{children}</main>
    </div>
  )
}

function RequireAuth({ children }: { children: React.ReactNode }) {
  const location = useLocation()
  if (!getToken()) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return <Shell>{children}</Shell>
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        path="/"
        element={
          <RequireAuth>
            <Portfolio />
          </RequireAuth>
        }
      />
      <Route
        path="/projects/:projectId"
        element={
          <RequireAuth>
            <ProjectDetail />
          </RequireAuth>
        }
      />
      <Route
        path="/programs"
        element={
          <RequireAuth>
            <Programs />
          </RequireAuth>
        }
      />
      <Route
        path="/programs/:programId"
        element={
          <RequireAuth>
            <ProgramDetail />
          </RequireAuth>
        }
      />
      <Route
        path="/utilization"
        element={
          <RequireAuth>
            <Utilization />
          </RequireAuth>
        }
      />
      <Route
        path="/time-entries"
        element={
          <RequireAuth>
            <TimeEntries />
          </RequireAuth>
        }
      />
      <Route
        path="/imports"
        element={
          <RequireAuth>
            <ImportPage />
          </RequireAuth>
        }
      />
      <Route
        path="/admin/employees"
        element={
          <RequireAuth>
            <AdminEmployees />
          </RequireAuth>
        }
      />
      <Route
        path="/admin/blended-rates"
        element={
          <RequireAuth>
            <AdminBlendedRates />
          </RequireAuth>
        }
      />
      <Route
        path="/admin/projects"
        element={
          <RequireAuth>
            <AdminProjects />
          </RequireAuth>
        }
      />
      <Route
        path="/admin/programs"
        element={
          <RequireAuth>
            <AdminPrograms />
          </RequireAuth>
        }
      />
      <Route
        path="/admin/settings"
        element={
          <RequireAuth>
            <SettingsPage />
          </RequireAuth>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
