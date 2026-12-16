import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { getToken } from './api/client'
import AppShell from './components/AppShell'
import Login from './pages/Login'
import Resumes from './pages/Resumes'
import Profiles from './pages/Profiles'
import Jobs from './pages/Jobs'
import Matching from './pages/Matching'
import Pipeline from './pages/Pipeline'
import Assessment from './pages/Assessment'
import Monitor from './pages/Monitor'
import ProfileArchive from './pages/ProfileArchive'
import Dashboard from './pages/Dashboard'
import Recruiting from './pages/Recruiting'
import TalentPool from './pages/TalentPool'
import Growth from './pages/Growth'
import AgentCenter from './pages/AgentCenter'

// 未登录统一回登录页
function RequireAuth({ children }) {
  if (!getToken()) return <Navigate to="/login" replace />
  return children
}

export default function App() {
  const location = useLocation()
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        element={
          <RequireAuth>
            <AppShell />
          </RequireAuth>
        }
      >
        <Route index element={<Navigate to="/dashboard" replace />} />
        {/* 工作台 */}
        <Route path="/dashboard" element={<Dashboard />} />
        {/* 招聘主链路 */}
        <Route path="/recruiting" element={<Recruiting />} />
        <Route path="/resumes" element={<Resumes />} />
        <Route path="/profiles" element={<Profiles />} />
        <Route path="/archive/:profileId" element={<ProfileArchive />} />
        <Route path="/jobs" element={<Jobs />} />
        <Route path="/matching" element={<Matching />} />
        <Route path="/pipeline" element={<Pipeline />} />
        {/* 人才资产 */}
        <Route path="/assessment" element={<Assessment />} />
        <Route path="/talent-pool" element={<TalentPool />} />
        <Route path="/growth" element={<Growth />} />
        {/* AI 能力 */}
        <Route path="/agents" element={<AgentCenter />} />
        <Route path="/monitor" element={<Monitor />} />
        <Route path="*" element={<Navigate to="/dashboard" replace state={{ from: location.pathname }} />} />
      </Route>
    </Routes>
  )
}
