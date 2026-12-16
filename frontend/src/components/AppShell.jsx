import { useEffect, useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { Tooltip } from 'antd'
import {
  AppstoreOutlined,
  BankOutlined,
  DashboardOutlined,
  DeploymentUnitOutlined,
  FileTextOutlined,
  FormOutlined,
  BookOutlined,
  LogoutOutlined,
  RadarChartOutlined,
  RobotOutlined,
  SolutionOutlined,
  TeamOutlined,
  ThunderboltOutlined,
  UserOutlined,
} from '@ant-design/icons'
import dayjs from 'dayjs'
import { clearSession, getUser } from '../api/client'
import { fetchHealth } from '../api'

const NAV_GROUPS = [
  {
    title: '工作台',
    items: [
      { to: '/dashboard', label: '数据大屏', icon: <DashboardOutlined />, hint: '漏斗 · 趋势 · 岗位矩阵', no: '00' },
    ],
  },
  {
    title: '招聘主链路',
    items: [
      { to: '/recruiting', label: '招聘工作台', icon: <SolutionOutlined />, hint: '项目 · JD · 漏斗', no: '01' },
      { to: '/resumes', label: '简历筛选', icon: <FileTextOutlined />, hint: '上传 · 解析 · 管理', no: '02' },
      { to: '/profiles', label: '人才画像', icon: <RadarChartOutlined />, hint: '标签 · 雷达 · 检索', no: '03' },
      { to: '/matching', label: '匹配中心', icon: <ThunderboltOutlined />, hint: '打分 · 名单 · 归因', no: '04' },
      { to: '/pipeline', label: '面试流程', icon: <DeploymentUnitOutlined />, hint: '约面 · 面试 · 推进', no: '05' },
    ],
  },
  {
    title: '人才资产',
    items: [
      { to: '/assessment', label: '智能评测', icon: <FormOutlined />, hint: '组卷 · 答题 · 评分', no: '06' },
      { to: '/talent-pool', label: '人才库', icon: <TeamOutlined />, hint: '搜索 · 分组 · 挖潜', no: '07' },
      { to: '/growth', label: '培训成长', icon: <BookOutlined />, hint: '缺口 · 课程 · 路径', no: '08' },
    ],
  },
  {
    title: 'AI 能力',
    items: [
      { to: '/agents', label: 'Agent 中心', icon: <RobotOutlined />, hint: '注册 · 启停 · 日志', no: '09' },
    ],
  },
]

export default function AppShell() {
  const navigate = useNavigate()
  const [health, setHealth] = useState(null)
  const user = getUser() || {}

  useEffect(() => {
    let alive = true
    const load = () =>
      fetchHealth()
        .then((d) => alive && setHealth(d))
        .catch(() => alive && setHealth({ status: 'down' }))
    load()
    const timer = setInterval(load, 60000)
    return () => {
      alive = false
      clearInterval(timer)
    }
  }, [])

  const aiMode = health?.ai_mode
  const modeLabel =
    health?.status === 'down'
      ? '服务离线'
      : aiMode === 'ollama'
        ? 'Ollama 在线'
        : aiMode === 'rule'
          ? '规则引擎模式'
          : '连接中'
  const modeClass =
    health?.status === 'down' ? 'is-down' : aiMode === 'ollama' ? 'is-live' : 'is-rule'

  const logout = () => {
    clearSession()
    navigate('/login')
  }

  return (
    <div className="app-root">
      <aside className="sidebar">
        <div className="brand">
          <img className="brand-mark" src="/mark.svg" alt="" />
          <div className="brand-text">
            <strong>灵犀人才</strong>
            <span>AI TALENT SUITE</span>
          </div>
        </div>

        <nav className="nav">
          {NAV_GROUPS.map((group) => (
            <div key={group.title} className="nav-group">
              <div className="nav-label">{group.title}</div>
              {group.items.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) => `nav-item${isActive ? ' is-active' : ''}`}
                >
                  <span className="nav-icon">{item.icon}</span>
                  <span className="nav-copy">
                    <strong>{item.label}</strong>
                    <small>{item.hint}</small>
                  </span>
                  <span className="nav-no">{item.no}</span>
                </NavLink>
              ))}
            </div>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className={`mode-card ${modeClass}`}>
            <div className="mode-card-top">
              <span className="mode-dot" />
              <span className="mode-name">{modeLabel}</span>
              <span className="mode-tag">AI</span>
            </div>
            <p>
              {health?.status === 'down'
                ? '后端服务未启动，请检查 8000 端口'
                : aiMode === 'ollama'
                  ? `本地大模型已接管 · ${health?.ollama_reachable ? '推理可用' : '等待连接'}`
                  : '大模型不可用时自动降级为规则引擎，结果仍可解释'}
            </p>
          </div>

          <div className="user-card">
            <div className="avatar">{user.real_name?.slice(0, 1) || 'H'}</div>
            <div className="user-meta">
              <strong>{user.real_name || 'HR 招聘官'}</strong>
              <span>{user.username || 'hr'}</span>
            </div>
            <Tooltip title="退出登录">
              <button className="icon-btn ghost" onClick={logout} aria-label="退出登录">
                <LogoutOutlined />
              </button>
            </Tooltip>
          </div>
        </div>
      </aside>

      <main className="app-main">
        <header className="topbar">
          <div className="topbar-left">
            <span className="topbar-dot" />
            <span>{dayjs().format('YYYY 年 M 月 D 日')}</span>
            <span className="topbar-sep">/</span>
            <span>灵犀人才 · 招聘平台</span>
          </div>
          <div className="topbar-right">
            <button
              className="icon-btn ghost topbar-btn"
              onClick={() => navigate('/talent-pool')}
              aria-label="人才库"
            >
              <BankOutlined />
            </button>
            <button
              className="icon-btn ghost topbar-btn"
              onClick={() => navigate('/agents')}
              aria-label="Agent"
            >
              <RobotOutlined />
            </button>
            <Tooltip title="AI 调用监控">
              <button
                className="icon-btn ghost topbar-monitor"
                onClick={() => navigate('/monitor')}
                aria-label="AI 调用监控"
              >
                <DashboardOutlined />
              </button>
            </Tooltip>
            <span className={`ai-pill ${modeClass}`}>
              <span className="ai-pill-dot" />
              {modeLabel}
            </span>
            <div className="topbar-user-card">
              <span className="topbar-avatar">{user.real_name?.slice(0, 1) || 'H'}</span>
              <span className="topbar-user">{user.real_name || 'HR'}</span>
            </div>
          </div>
        </header>

        <div className="page-scroll">
          <div className="page-container">
            <Outlet />
          </div>
          <footer className="app-footer">
            <span>
              <AppstoreOutlined /> 灵犀人才 · 企业级 AI 招聘平台
            </span>
            <span>本地部署 · 数据不出内网 · FastAPI + LangChain + Ollama</span>
          </footer>
        </div>
      </main>
    </div>
  )
}
