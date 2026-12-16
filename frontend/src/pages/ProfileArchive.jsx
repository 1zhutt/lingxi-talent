/**
 * 候选人 360° 档案：聚合画像 + 简历 + 所有匹配 + 所有测评 + 时间线。
 * 路由：/archive/:profileId
 */

import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Breadcrumb, Card, Empty, Spin, Tag, Timeline } from 'antd'
import {
  ArrowLeftOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  CrownOutlined,
  FileTextOutlined,
  ThunderboltOutlined,
  UserOutlined,
} from '@ant-design/icons'

import { fetchProfileArchive } from '../api'
import RadarChart from '../components/RadarChart'

const DIM_LABELS = {
  tech_depth: '技术深度',
  engineering: '工程实践',
  communication: '沟通协作',
  learning: '学习潜力',
  business: '业务理解',
  leadership: '领导力',
}

const TIMELINE_ICON = {
  match: <ThunderboltOutlined />,
  assessment: <CheckCircleOutlined />,
}
const TIMELINE_COLOR = {
  match: 'blue',
  assessment: 'green',
}

export default function ProfileArchive() {
  const { profileId } = useParams()
  const navigate = useNavigate()
  const [loading, setLoading] = useState(true)
  const [data, setData] = useState(null)

  useEffect(() => {
    if (!profileId) return
    setLoading(true)
    fetchProfileArchive(profileId)
      .then((r) => setData(r))
      .catch((e) => console.error(e))
      .finally(() => setLoading(false))
  }, [profileId])

  if (loading) {
    return (
      <div className="page-wrap" style={{ textAlign: 'center', paddingTop: 80 }}>
        <Spin />
      </div>
    )
  }
  if (!data) {
    return (
      <div className="page-wrap">
        <Empty description="档案不存在" />
      </div>
    )
  }

  const { profile, resume, match_records, assessments, timeline } = data

  return (
    <div className="page-wrap">
      <div className="archive-header">
        <button className="link-btn" onClick={() => navigate('/profiles')}>
          <ArrowLeftOutlined /> 返回画像
        </button>
        <Breadcrumb items={[
          { title: <a onClick={() => navigate('/profiles')}>人才画像</a> },
          { title: `${profile.candidate_name} · 360° 档案` },
        ]} />
      </div>

      {/* 顶部基本信息 */}
      <Card className="archive-hero" bordered={false}>
        <div className="archive-hero-left">
          <div className="archive-avatar">
            <UserOutlined />
          </div>
          <div className="archive-meta">
            <div className="archive-name">
              {profile.candidate_name}
              {profile.assessment_score != null && (
                <Tag color="#1677ff" style={{ marginLeft: 10 }}>
                  综合分 {profile.assessment_score}
                </Tag>
              )}
              {profile.ability_index != null && (
                <Tag color="#52c41a">画像指数 {profile.ability_index}</Tag>
              )}
            </div>
            <div className="archive-title">{profile.profile_title}</div>
            <div className="archive-summary">{profile.summary}</div>
          </div>
        </div>
        <div className="archive-hero-right">
          <div className="archive-hero-label">六维能力</div>
          <RadarChart series={[{ name: profile.candidate_name, value: profile.abilities || {} }]} height={240} />
        </div>
      </Card>

      <div className="archive-grid">
        {/* 左栏 */}
        <div className="archive-col">
          {/* 简历快照 */}
          <Card className="archive-card" title={<span><FileTextOutlined /> 简历快照</span>} bordered={false}>
            <div className="kv-row"><span className="kv-k">学历</span><span>{resume.education || '-'}</span></div>
            <div className="kv-row"><span className="kv-k">工作年限</span><span>{resume.years_experience ? `${resume.years_experience} 年` : '-'}</span></div>
            <div className="kv-row"><span className="kv-k">技能</span>
              <span className="tag-wrap">
                {(resume.skills || []).map((s, i) => <Tag key={i}>{s}</Tag>)}
                {(!resume.skills || resume.skills.length === 0) && '-'}
              </span>
            </div>
          </Card>

          {/* 优势 / 短板 */}
          <Card className="archive-card" title={<span><CrownOutlined /> 优势 / 短板</span>} bordered={false}>
            <div className="archive-sub">
              <div className="archive-sub-title">亮点优势</div>
              <ul className="simple-list">
                {(profile.strengths || []).map((s, i) => <li key={i}>✦ {s}</li>)}
                {(!profile.strengths || profile.strengths.length === 0) && '暂无'}
              </ul>
            </div>
            <div className="archive-sub">
              <div className="archive-sub-title">待提升</div>
              <ul className="simple-list warn">
                {(profile.weaknesses || []).map((s, i) => <li key={i}>△ {s}</li>)}
                {(!profile.weaknesses || profile.weaknesses.length === 0) && '暂无'}
              </ul>
            </div>
          </Card>
        </div>

        {/* 中栏：匹配记录 + 测评记录 */}
        <div className="archive-col">
          <Card className="archive-card" title={<span><ThunderboltOutlined /> 岗位匹配记录 ({match_records.length})</span>} bordered={false}>
            {match_records.length === 0 ? (
              <div className="empty-hint">暂无匹配记录</div>
            ) : (
              <div className="match-list">
                {match_records.map((m) => (
                  <div key={m.id} className="match-item">
                    <div className="match-head">
                      <span className="match-job">{m.job_name}</span>
                      <span className={`match-score ${m.passed ? 'ok' : 'no'}`}>{m.total_score}</span>
                    </div>
                    <div className="match-foot">
                      <Tag color={m.passed ? 'green' : 'default'}>{m.passed ? '通过' : '未通过'}</Tag>
                      <span className={`pipeline-pill ${m.pipeline_status || 'screening'}`}>
                        {({ screening: '待筛', scheduled: '已约面', interviewing: '面试中', passed: '通过', rejected: '淘汰' })[m.pipeline_status] || m.pipeline_status}
                      </span>
                      <span className="cell-muted">{(m.matched_at || '').slice(0, 16).replace('T', ' ')}</span>
                    </div>
                    {m.reason && <div className="match-reason">{m.reason}</div>}
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card className="archive-card" title={<span><CheckCircleOutlined /> 智能测评记录 ({assessments.length})</span>} bordered={false}>
            {assessments.length === 0 ? (
              <div className="empty-hint">暂无测评记录</div>
            ) : (
              <div className="assess-list">
                {assessments.map((a) => (
                  <div key={a.id} className="assess-item">
                    <div className="assess-head">
                      <span className="assess-score">{a.total_score}</span>
                      <span className="cell-muted">{(a.finished_at || '').slice(0, 16).replace('T', ' ')}</span>
                    </div>
                    <div className="assess-dims">
                      {Object.entries(a.dimension_scores || {}).map(([k, v]) => (
                        <span key={k} className="dim-chip">
                          <span className="dim-name">{DIM_LABELS[k] || k}</span>
                          <span className="dim-val">{v}</span>
                        </span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>

        {/* 右栏：时间线 */}
        <div className="archive-col archive-col-timeline">
          <Card className="archive-card" title={<span><ClockCircleOutlined /> 时间线</span>} bordered={false}>
            {timeline.length === 0 ? (
              <div className="empty-hint">暂无事件</div>
            ) : (
              <Timeline
                items={timeline.map((t) => ({
                  dot: TIMELINE_ICON[t.type],
                  color: TIMELINE_COLOR[t.type],
                  children: (
                    <div>
                      <div className="tl-time">{(t.time || '').slice(0, 16).replace('T', ' ')}</div>
                      <div className="tl-label">{t.label}</div>
                      {t.detail && <div className="tl-detail">{t.detail}</div>}
                    </div>
                  ),
                }))}
              />
            )}
          </Card>
        </div>
      </div>
    </div>
  )
}
