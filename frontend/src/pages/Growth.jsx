/**
 * 培训成长 Growth — 能力缺口 + 课程推荐 + 成长路径。
 */

import { Card, Progress, Tag } from 'antd'
import { BookOutlined } from '@ant-design/icons'

const CANDIDATES = [
  { name: '陈宇', current: { 技术深度: 88, 工程实践: 82, 沟通协作: 72, 学习潜力: 90, 业务理解: 68, 领导力: 55 }, target: { 技术深度: 90, 工程实践: 85, 沟通协作: 80, 学习潜力: 90, 业务理解: 85, 领导力: 75 } },
  { name: '张悦', current: { 技术深度: 82, 工程实践: 78, 沟通协作: 85, 学习潜力: 80, 业务理解: 75, 领导力: 60 }, target: { 技术深度: 85, 工程实践: 85, 沟通协作: 85, 学习潜力: 85, 业务理解: 80, 领导力: 75 } },
]

const DIMS = ['技术深度', '工程实践', '沟通协作', '学习潜力', '业务理解', '领导力']

const COURSES = [
  { title: '大模型 Agent 工程化实战', provider: '极客时间', duration: '12h', score: 94, fit: 92, tags: ['Agent', 'LangChain'], gapFor: ['技术深度', '工程实践'] },
  { title: 'RAG 系统架构与优化', provider: '掘金小册', duration: '8h', score: 91, fit: 88, tags: ['RAG', '向量数据库'], gapFor: ['技术深度', '工程实践'] },
  { title: 'AI 产品经理进阶', provider: '得到', duration: '15h', score: 87, fit: 85, tags: ['业务理解', '产品'], gapFor: ['业务理解'] },
  { title: '技术团队领导力', provider: 'Coursera', duration: '20h', score: 89, fit: 80, tags: ['管理', '领导力'], gapFor: ['领导力'] },
  { title: '跨团队沟通与协作', provider: '极客时间', duration: '6h', score: 85, fit: 78, tags: ['沟通'], gapFor: ['沟通协作'] },
]

export default function Growth() {
  const person = CANDIDATES[0]
  return (
    <div className="growth-page">
      <div className="page-head">
        <div>
          <h1 className="page-title"><BookOutlined /> 培训成长</h1>
          <p className="page-sub">基于画像能力缺口 · 推荐个性化学习路径</p>
        </div>
      </div>

      <div className="growth-body">
        {/* 能力缺口 */}
        <Card title={`${person.name} · 能力缺口分析`} bordered={false} className="growth-gap-card">
          <div className="growth-gap-grid">
            {DIMS.map((d) => {
              const cur = person.current[d]
              const tgt = person.target[d]
              const gap = tgt - cur
              return (
                <div key={d} className="gg-item">
                  <div className="gg-head">
                    <span className="gg-name">{d}</span>
                    {gap > 10 && <Tag color="red">缺口大</Tag>}
                    {gap > 5 && gap <= 10 && <Tag color="orange">需提升</Tag>}
                    {gap <= 5 && <Tag color="green">达标</Tag>}
                  </div>
                  <div className="gg-bar">
                    <div className="gg-bar-track">
                      <div className="gg-bar-current" style={{ width: `${cur}%`, background: gap > 10 ? '#f5222d' : gap > 5 ? '#fa8c16' : '#52c41a' }} />
                      <div className="gg-bar-target" style={{ left: `${tgt}%` }} />
                    </div>
                    <div className="gg-bar-labels">
                      <span>当前 {cur}</span>
                      <span>目标 {tgt}</span>
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        </Card>

        {/* 推荐课程 */}
        <Card title="推荐课程" bordered={false}
          extra={<span className="muted">AI 根据能力缺口匹配</span>}
          className="growth-courses">
          <div className="courses-grid">
            {COURSES.map((c, i) => (
              <div key={i} className="course-card">
                <div className="course-head">
                  <span className="course-provider">{c.provider}</span>
                  <span className="course-duration">{c.duration}</span>
                </div>
                <div className="course-title">{c.title}</div>
                <div className="course-tags">{c.tags.map((t) => <Tag key={t}>{t}</Tag>)}</div>
                <div className="course-meta">
                  <div className="course-score">
                    <span className="cs-num">{c.score}</span>
                    <span className="cs-label">学员评分</span>
                  </div>
                  <div className="course-fit">
                    <span className="cs-num">{c.fit}%</span>
                    <span className="cs-label">匹配度</span>
                  </div>
                </div>
                <div className="course-gap">
                  补缺口：{c.gapFor.join(' / ')}
                </div>
                <Progress percent={c.fit} showInfo={false} strokeColor="#0958d9" size="small" style={{ marginTop: 8 }} />
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  )
}
