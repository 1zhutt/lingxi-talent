/**
 * Agent 管理中心 — 注册 · 启停 · 日志 · 配置。
 */

import { Card, Tag, Switch, Space, Badge } from 'antd'
import { RobotOutlined, ThunderboltOutlined, EyeOutlined, SettingOutlined } from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'

const AGENTS = [
  { name: 'ResumeAgent', purpose: '简历解析与结构化抽取', model: 'ollama(qwen2.5:7b)', calls: 1284, success: 1240, fail: 44, avgMs: 2340, status: 'running', color: '#0958d9' },
  { name: 'ProfileAgent', purpose: '人才画像生成（六维+标签）', model: 'ollama(qwen2.5:7b)', calls: 986, success: 960, fail: 26, avgMs: 3120, status: 'running', color: '#1677ff' },
  { name: 'MatchAgent', purpose: '岗位匹配打分与归因', model: 'ollama(qwen2.5:7b)', calls: 528, success: 512, fail: 16, avgMs: 1980, status: 'running', color: '#52c41a' },
  { name: 'InterpretAgent', purpose: '雷达解读（单人/多人对比）', model: 'ollama(qwen2.5:7b)', calls: 276, success: 268, fail: 8, avgMs: 2560, status: 'running', color: '#fa8c16' },
  { name: 'JobDescAgent', purpose: 'AI 反向生成结构化 JD', model: 'ollama(qwen2.5:7b)', calls: 42, success: 40, fail: 2, avgMs: 2120, status: 'running', color: '#eb2f96' },
  { name: 'InviteAgent', purpose: '个性化邀约话术生成', model: 'ollama(qwen2.5:7b)', calls: 89, success: 85, fail: 4, avgMs: 1890, status: 'running', color: '#13c2c2' },
  { name: 'InterviewAgent', purpose: '智能面试题生成与评价', model: 'ollama(qwen2.5:7b)', calls: 0, success: 0, fail: 0, avgMs: 0, status: 'stopped', color: '#8c8c8c' },
  { name: 'RuleFallback', purpose: '规则引擎降级通道（全局）', model: 'rule-engine', calls: 342, success: 342, fail: 0, avgMs: 12, status: 'standby', color: '#722ed1' },
]

export default function AgentCenter() {
  const navigate = useNavigate()
  return (
    <div className="agent-center-page">
      <div className="page-head">
        <div>
          <h1 className="page-title"><RobotOutlined /> Agent 管理中心</h1>
          <p className="page-sub">注册 · 启停 · 日志 · 配置 — 所有 AI 能力在这里统一管理</p>
        </div>
        <div className="page-head-right">
          <button className="link-btn" onClick={() => navigate('/monitor')}>
            <EyeOutlined /> 调用日志 →
          </button>
        </div>
      </div>

      <div className="ac-stats">
        <div className="ac-stat-card"><b>8</b><span>注册 Agent</span></div>
        <div className="ac-stat-card"><b>7</b><span>运行中</span></div>
        <div className="ac-stat-card"><b>3,547</b><span>累计调用</span></div>
        <div className="ac-stat-card"><b>98.7%</b><span>成功率</span></div>
        <div className="ac-stat-card"><b>2.3s</b><span>平均耗时</span></div>
      </div>

      <Card title="Agent 注册表" bordered={false} className="ac-table">
        <div className="ac-table-head">
          <div className="ac-col ac-col-name">Agent</div>
          <div className="ac-col ac-col-purpose">用途</div>
          <div className="ac-col ac-col-model">模型</div>
          <div className="ac-col ac-col-narrow">调用</div>
          <div className="ac-col ac-col-narrow">成功率</div>
          <div className="ac-col ac-col-narrow">平均耗时</div>
          <div className="ac-col ac-col-narrow">状态</div>
          <div className="ac-col ac-col-narrow">操作</div>
        </div>
        {AGENTS.map((a) => (
          <div key={a.name} className="ac-row">
            <div className="ac-col ac-col-name">
              <span className="ac-dot" style={{ background: a.color }} />
              <span className="ac-agent-name">{a.name}</span>
            </div>
            <div className="ac-col ac-col-purpose muted">{a.purpose}</div>
            <div className="ac-col ac-col-model">
              <Tag>{a.model}</Tag>
            </div>
            <div className="ac-col ac-col-narrow">{a.calls.toLocaleString()}</div>
            <div className="ac-col ac-col-narrow">
              {a.calls > 0 ? ((a.success / a.calls) * 100).toFixed(1) + '%' : '-'}
            </div>
            <div className="ac-col ac-col-narrow">{a.avgMs > 0 ? a.avgMs + ' ms' : '-'}</div>
            <div className="ac-col ac-col-narrow">
              <Space>
                <Badge status={a.status === 'running' ? 'success' : a.status === 'standby' ? 'default' : 'error'} />
                <Tag color={a.status === 'running' ? 'green' : a.status === 'standby' ? 'blue' : 'red'}>
                  {a.status === 'running' ? '运行' : a.status === 'standby' ? '待命' : '停止'}
                </Tag>
                <Switch size="small" checked={a.status === 'running'} />
              </Space>
            </div>
            <div className="ac-col ac-col-narrow">
              <Space>
                <button className="link-btn"><SettingOutlined /></button>
                <button className="link-btn"><ThunderboltOutlined /></button>
              </Space>
            </div>
          </div>
        ))}
      </Card>
    </div>
  )
}
