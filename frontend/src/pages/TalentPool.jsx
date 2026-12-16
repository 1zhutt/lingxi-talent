/**
 * 人才库 TalentPool — 搜索 · 分组 · 挖潜 · 批量操作。
 */

import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Card, Input, Select, Tag, Checkbox, Badge } from 'antd'
import { TeamOutlined, SearchOutlined, FilterOutlined, DownloadOutlined } from '@ant-design/icons'

const TAGS = ['Python', 'Java', 'Go', 'React', '大模型', 'LangChain', 'RAG', '资深', '高潜', '缺管理经验']
const GROUPS = [
  { key: 'all', label: '全部人才', count: 986 },
  { key: 'active', label: '活跃在看机会', count: 312 },
  { key: 'wait', label: '待观察', count: 248 },
  { key: 'deep', label: '深挖中', count: 86 },
  { key: 'warm', label: '暖存人才', count: 340 },
]
const SOURCES = ['拉勾', 'BOSS 直聘', '猎聘', '脉脉', '内推', '官网']

const PEOPLE = [
  { id: 1, name: '陈宇', group: 'deep', tags: ['Python', '大模型', 'LangChain'], score: 87, stage: '深挖', source: '猎聘', years: 6, note: '前百度大模型团队，主动寻找 AI 平台机会' },
  { id: 2, name: '张悦', group: 'active', tags: ['Java', 'RAG', '资深'], score: 82, stage: '匹配通过', source: '拉勾', years: 8, note: '滴滴高并发经验，沟通能力突出' },
  { id: 3, name: '李明', group: 'wait', tags: ['Go', '资深'], score: 76, stage: '匹配未过', source: 'BOSS 直聘', years: 5, note: '技术扎实但缺业务经验，建议半年后再触达' },
  { id: 4, name: '王芳', group: 'warm', tags: ['React', '高潜'], score: 72, stage: '简历入库', source: '脉脉', years: 3, note: '前端基础好，关注 AI 产品' },
  { id: 5, name: '刘志强', group: 'deep', tags: ['大模型', 'RAG', '资深'], score: 91, stage: '匹配通过', source: '内推', years: 9, note: '前阿里 P8，内推重点跟进' },
  { id: 6, name: '赵佳', group: 'active', tags: ['Python', 'LangChain', '高潜'], score: 84, stage: '待邀约', source: '官网', years: 4, note: '创业背景，独立负责过大模型项目' },
  { id: 7, name: '孙凯', group: 'warm', tags: ['Java', '缺管理经验'], score: 68, stage: '简历入库', source: '猎聘', years: 2, note: '应届硕士，潜力大' },
  { id: 8, name: '周婷', group: 'wait', tags: ['React', '资深'], score: 78, stage: '面试未过', source: '拉勾', years: 7, note: 'UI 方向偏好与团队不完全匹配' },
]

export default function TalentPool() {
  const navigate = useNavigate()
  const [activeGroup, setActiveGroup] = useState('all')
  const [selected, setSelected] = useState([])
  const [keyword, setKeyword] = useState('')

  const filtered = useMemo(() => {
    return PEOPLE.filter((p) => {
      if (activeGroup !== 'all' && p.group !== activeGroup) return false
      if (keyword && !p.name.includes(keyword) && !p.tags.some((t) => t.includes(keyword))) return false
      return true
    })
  }, [activeGroup, keyword])

  return (
    <div className="talentpool-page">
      <div className="page-head">
        <div>
          <h1 className="page-title"><TeamOutlined /> 人才库</h1>
          <p className="page-sub">{GROUPS.find((g) => g.key === activeGroup)?.label} · {filtered.length} 人</p>
        </div>
        <div className="page-head-right">
          <Input prefix={<SearchOutlined />} placeholder="搜候选人 / 标签" allowClear style={{ width: 240 }}
            value={keyword} onChange={(e) => setKeyword(e.target.value)} />
          <Select mode="multiple" placeholder="筛选标签" options={TAGS.map((t) => ({ label: t, value: t }))}
            style={{ minWidth: 180 }} suffixIcon={<FilterOutlined />} />
          <Select placeholder="来源" options={SOURCES.map((s) => ({ label: s, value: s }))} style={{ width: 120 }} />
        </div>
      </div>

      <div className="tp-body">
        {/* 左：分组 */}
        <div className="tp-groups">
          <div className="tp-groups-title">人才分组</div>
          {GROUPS.map((g) => (
            <div
              key={g.key}
              className={`tp-group ${activeGroup === g.key ? 'is-active' : ''}`}
              onClick={() => setActiveGroup(g.key)}
            >
              <span>{g.label}</span>
              <span className="tp-group-count">{g.count}</span>
            </div>
          ))}
          <div className="tp-groups-foot">
            <button className="link-btn">+ 新建分组</button>
          </div>
        </div>

        {/* 中：卡片 */}
        <div className="tp-cards">
          {selected.length > 0 && (
            <div className="tp-batch-bar">
              <span>已选 <b>{selected.length}</b> 人</span>
              <button className="link-btn">批量打标签</button>
              <button className="link-btn">批量分组</button>
              <button className="link-btn">
                <DownloadOutlined /> 导出
              </button>
            </div>
          )}
          <div className="tp-cards-grid">
            {filtered.map((p) => (
              <div key={p.id} className="tp-card">
                <div className="tp-card-head">
                  <Checkbox
                    checked={selected.includes(p.id)}
                    onChange={(e) => {
                      setSelected((s) => e.target.checked ? [...s, p.id] : s.filter((x) => x !== p.id))
                    }}
                    onClick={(e) => e.stopPropagation()}
                  />
                  <div className="tp-card-avatar" style={{ background: '#0958d9' }}>{p.name.slice(0, 1)}</div>
                  <div className="tp-card-name-row">
                    <Badge dot color={p.score >= 85 ? '#52c41a' : p.score >= 70 ? '#fa8c16' : '#f5222d'}>
                      <span className="tp-card-name">{p.name}</span>
                    </Badge>
                    <Tag color="blue">{p.score}</Tag>
                  </div>
                </div>
                <div className="tp-card-tags">
                  {p.tags.slice(0, 4).map((t) => <Tag key={t}>{t}</Tag>)}
                  {p.tags.length > 4 && <Tag>+{p.tags.length - 4}</Tag>}
                </div>
                <div className="tp-card-meta">
                  <span>{p.years} 年经验</span>
                  <span>·</span>
                  <span>{p.source}</span>
                </div>
                <div className="tp-card-stage">
                  <Tag color={p.stage === '匹配通过' ? 'green' : p.stage === '匹配未过' ? 'red' : 'default'}>{p.stage}</Tag>
                </div>
                <div className="tp-card-note">{p.note}</div>
                <div className="tp-card-foot">
                  <button className="link-btn" onClick={() => navigate(`/archive/${p.id}`)}>
                    360° 档案 →
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
