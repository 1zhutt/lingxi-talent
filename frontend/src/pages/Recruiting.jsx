/**
 * 招聘工作台 Recruiting — 招聘项目 + JD 看板 + 漏斗。
 */

import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Badge, Button, Card, Empty, Tag } from 'antd'
import { PlusOutlined, ThunderboltOutlined, FileTextOutlined, RobotOutlined } from '@ant-design/icons'

const PROJECTS = [
  { id: 1, name: '2026 Q4 AI 研发扩招', owner: '陈 HR', jobs: 8, active: 6, total_resumes: 1242, start: '2026-10-01', end: '2026-12-31', color: 'linear-gradient(135deg,#0958d9,#2373da)' },
  { id: 2, name: '移动端业务团队', owner: '陈 HR', jobs: 4, active: 3, total_resumes: 486, start: '2026-10-15', end: '2026-11-30', color: 'linear-gradient(135deg,#1677ff,#4096ff)' },
  { id: 3, name: 'AI 平台核心团队', owner: '王 主管', jobs: 3, active: 3, total_resumes: 628, start: '2026-09-01', end: '2027-03-31', color: 'linear-gradient(135deg,#13c2c2,#36cfc9)' },
  { id: 4, name: '市场与销售', owner: '李 HR', jobs: 5, active: 0, total_resumes: 124, start: '2026-08-01', end: '2026-09-30', color: 'linear-gradient(135deg,#8c8c8c,#bfbfbf)' },
]

const JOB_CARDS = [
  { project: 1, name: 'AI 算法工程师 (大模型方向)', level: 'P6-P7', resumes: 284, passed: 78, interviewing: 12, pipeline: 'screening', urgent: true },
  { project: 1, name: 'AI 平台后端工程师', level: 'P5-P6', resumes: 156, passed: 48, interviewing: 6, pipeline: 'scheduled' },
  { project: 3, name: 'AI Agent 研发工程师', level: 'P6', resumes: 196, passed: 62, interviewing: 10, pipeline: 'interviewing', urgent: true },
  { project: 3, name: 'RAG 系统工程师', level: 'P5-P6', resumes: 142, passed: 42, interviewing: 4, pipeline: 'passed' },
  { project: 2, name: 'iOS 高级工程师', level: 'P6', resumes: 178, passed: 34, interviewing: 6, pipeline: 'screening' },
]

const PIPELINE_LABEL = { screening: '待筛', scheduled: '已约面', interviewing: '面试中', passed: '通过', rejected: '淘汰' }

export default function Recruiting() {
  const navigate = useNavigate()
  const [activeProj, setActiveProj] = useState(1)
  const proj = PROJECTS.find((p) => p.id === activeProj)
  const jobs = JOB_CARDS.filter((j) => j.project === activeProj)

  return (
    <div className="recruiting-page">
      <div className="page-head">
        <div>
          <h1 className="page-title">招聘工作台</h1>
          <p className="page-sub">招聘项目 · JD 看板 · 漏斗推进</p>
        </div>
        <div className="page-head-right">
          <Button icon={<PlusOutlined />}>新建招聘项目</Button>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => navigate('/jobs')}>新建岗位</Button>
        </div>
      </div>

      {/* 项目列表 */}
      <div className="proj-row">
        {PROJECTS.map((p) => (
          <div
            key={p.id}
            className={`proj-card ${activeProj === p.id ? 'is-active' : ''} ${p.active === 0 ? 'is-done' : ''}`}
            onClick={() => setActiveProj(p.id)}
          >
            <div className="proj-bg" style={{ background: p.color }} />
            <div className="proj-inner">
              <div className="proj-top">
                <span className="proj-dot" />
                <span className="proj-owner">{p.owner}</span>
                {p.active > 0 && <Tag color="green">{p.active} 岗在招</Tag>}
                {p.active === 0 && <Tag>已结束</Tag>}
              </div>
              <div className="proj-name">{p.name}</div>
              <div className="proj-meta">
                <span>{p.jobs} 个岗位</span>
                <span>·</span>
                <span>{p.total_resumes.toLocaleString()} 份简历</span>
              </div>
              <div className="proj-date">{p.start} → {p.end}</div>
            </div>
          </div>
        ))}
      </div>

      {/* 项目详情 */}
      {proj && (
        <div className="recruiting-body">
          <div className="rb-head">
            <div className="rb-title-row">
              <h2>{proj.name}</h2>
              <Button icon={<ThunderboltOutlined />} onClick={() => navigate('/matching')}>进入匹配中心</Button>
              <Button icon={<RobotOutlined />}>AI 生成 JD</Button>
              <Button onClick={() => navigate('/pipeline')}>面试流程看板</Button>
            </div>
            <div className="rb-kpi">
              <div className="rb-kpi-item"><b>{proj.total_resumes.toLocaleString()}</b><span>简历</span></div>
              <div className="rb-kpi-item"><b>{proj.active}</b><span>在招</span></div>
              <div className="rb-kpi-item"><b>42</b><span>面试中</span></div>
              <div className="rb-kpi-item"><b>18</b><span>本月入职</span></div>
              <div className="rb-kpi-item"><b>4.2d</b><span>平均周期</span></div>
            </div>
          </div>

          {/* JD 卡片看板 */}
          <Card title="JD 看板" bordered={false} className="jd-board">
            {jobs.length === 0 ? (
              <Empty description="该项目暂无岗位" />
            ) : (
              <div className="jd-board-grid">
                {jobs.map((j, i) => (
                  <div key={i} className="jd-tile">
                    <div className="jd-tile-head">
                      {j.urgent && <Badge dot color="#f5222d" offset={[0, 0]}>
                        <span className="jd-tile-name">{j.name}</span>
                      </Badge>}
                      {!j.urgent && <span className="jd-tile-name">{j.name}</span>}
                      <Tag>{j.level}</Tag>
                    </div>
                    <div className="jd-tile-stats">
                      <div className="jts-item"><b>{j.resumes}</b><span>简历</span></div>
                      <div className="jts-arrow">→</div>
                      <div className="jts-item"><b className="blue">{j.passed}</b><span>通过</span></div>
                      <div className="jts-arrow">→</div>
                      <div className="jts-item"><b className="green">{j.interviewing}</b><span>面试</span></div>
                    </div>
                    <div className="jd-tile-foot">
                      <Tag color={j.pipeline === 'screening' ? 'blue' : j.pipeline === 'interviewing' ? 'orange' : 'green'}>
                        {PIPELINE_LABEL[j.pipeline]}
                      </Tag>
                      <button className="link-btn" onClick={() => navigate(`/matching`)}>
                        <FileTextOutlined /> 查看候选人
                      </button>
                    </div>
                  </div>
                ))}
                <div className="jd-tile jd-tile-add">
                  <PlusOutlined style={{ fontSize: 28, color: '#bbb' }} />
                  <span>新增岗位</span>
                </div>
              </div>
            )}
          </Card>
        </div>
      )}
    </div>
  )
}
