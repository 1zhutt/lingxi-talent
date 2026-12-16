import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import {
  App,
  Button,
  Drawer,
  Empty,
  Input,
  Progress,
  Segmented,
  Select,
  Table,
  Tooltip,
} from 'antd'
import {
  AimOutlined,
  CheckCircleFilled,
  CheckOutlined,
  CloseOutlined,
  DownloadOutlined,
  DeploymentUnitOutlined,
  DiffOutlined,
  ReloadOutlined,
  RiseOutlined,
  TeamOutlined,
  ThunderboltOutlined,
  TrophyOutlined,
  WarningOutlined,
} from '@ant-design/icons'
import PageHeader from '../components/PageHeader'
import StatCard from '../components/StatCard'
import DistributionChart from '../components/DistributionChart'
import RadarChart from '../components/RadarChart'
import InterpretPanel from '../components/InterpretPanel'
import {
  downloadMatchExport,
  fetchJobs,
  fetchMatchDetail,
  fetchMatchResults,
  fetchMatchStatus,
  fetchMatchSummary,
  generateInvite,
  interpretProfiles,
  triggerMatch,
} from '../api'
import { initial, avatarGradient } from '../utils/format'

const TYPE_LABEL = { hard: '硬性', rule: '规则', agent: 'AI 评估', assess: '智能评测' }
const PIPELINE_LABEL = { screening: '待筛', scheduled: '已约面', interviewing: '面试中', passed: '通过', rejected: '淘汰' }
const COMPARE_DIMS = ['技术深度', '工程实践', '沟通协作', '学习潜力', '业务理解', '领导力']

export default function Matching() {
  const { message } = App.useApp()
  const location = useLocation()
  const navigate = useNavigate()
  const timerRef = useRef(null)

  const [jobs, setJobs] = useState([])
  const [jobId, setJobId] = useState(null)
  const [job, setJob] = useState(null)
  const [tab, setTab] = useState(true)
  const [keyword, setKeyword] = useState('')
  const [keywordInput, setKeywordInput] = useState('')
  const [page, setPage] = useState(1)
  const [pageSize] = useState(8)

  const [summary, setSummary] = useState(null)
  const [results, setResults] = useState({ items: [], total: 0 })
  const [loading, setLoading] = useState(false)
  const [task, setTask] = useState(null)
  const [matching, setMatching] = useState(false)

  const [detail, setDetail] = useState(null)
  const [detailOpen, setDetailOpen] = useState(false)
  const [detailLoading, setDetailLoading] = useState(false)

  // 候选人对比：仅支持当前页勾选 2~4 人
  const [selectedKeys, setSelectedKeys] = useState([])
  const [compareOpen, setCompareOpen] = useState(false)
  const [exporting, setExporting] = useState(false)
  const [compareInterp, setCompareInterp] = useState(null)
  const [compareInterpLoading, setCompareInterpLoading] = useState(false)
  // AI 邀约
  const [inviteOpen, setInviteOpen] = useState(false)
  const [inviteLoading, setInviteLoading] = useState(false)
  const [inviteResult, setInviteResult] = useState(null)
  const [inviteRow, setInviteRow] = useState(null)

  const stopPolling = () => {
    if (timerRef.current) {
      clearInterval(timerRef.current)
      timerRef.current = null
    }
  }

  useEffect(() => () => stopPolling(), [])

  useEffect(() => {
    fetchJobs({ page: 1, page_size: 100 })
      .then((data) => {
        const items = data.items || []
        setJobs(items)
        const fromQuery = Number(new URLSearchParams(location.search).get('job'))
        const target = items.find((j) => j.id === fromQuery) || items[0]
        if (target) {
          setJobId(target.id)
          setJob(target)
        }
      })
      .catch((e) => message.error(e.message))
  }, [location.search, message])

  const loadResults = async (id = jobId, passed = tab, p = page, kw = keyword) => {
    if (!id) return
    setLoading(true)
    try {
      const [sum, rows] = await Promise.all([
        fetchMatchSummary(id).catch(() => null),
        fetchMatchResults({
          job_profile_id: id,
          passed,
          keyword: kw || undefined,
          page: p,
          page_size: pageSize,
        }),
      ])
      setSummary(sum)
      setResults({ items: rows.items || [], total: rows.total || 0 })
    } catch (e) {
      message.error(e.message)
    } finally {
      setLoading(false)
    }
  }

  const loadStatus = async (id = jobId) => {
    if (!id) return
    try {
      const status = await fetchMatchStatus(id)
      setTask(status)
      if (status.status === 'running') {
        setMatching(true)
        startPolling(id)
      }
    } catch {
      setTask(null)
    }
  }

  useEffect(() => {
    if (!jobId) return
    setJob(jobs.find((j) => j.id === jobId) || null)
    setPage(1)
    setTask(null)
    setSelectedKeys([])
    stopPolling()
    loadStatus(jobId)
    loadResults(jobId, tab, 1, keyword)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [jobId])

  const startPolling = (id) => {
    stopPolling()
    const tick = async () => {
      try {
        const status = await fetchMatchStatus(id)
        setTask(status)
        if (status.status !== 'running') {
          stopPolling()
          setMatching(false)
          if (status.status === 'completed') {
            message.success(`匹配完成，共处理 ${status.done} 位候选人`)
          } else {
            message.warning(`匹配任务结束，${status.failed} 位候选人处理失败`)
          }
          loadResults(id, tab, 1, keyword)
        }
      } catch {
        stopPolling()
        setMatching(false)
      }
    }
    timerRef.current = setInterval(tick, 1800)
  }

  const runMatch = async () => {
    if (!jobId) return
    setMatching(true)
    try {
      await triggerMatch(jobId)
      message.success('已触发批量匹配，正在后台执行')
      setPage(1)
      startPolling(jobId)
    } catch (e) {
      setMatching(false)
      message.error(e.message)
    }
  }

  const openDetail = async (row) => {
    setDetailOpen(true)
    setDetail(null)
    setDetailLoading(true)
    try {
      const data = await fetchMatchDetail(row.id)
      setDetail(data)
    } catch (e) {
      message.error(e.message)
    } finally {
      setDetailLoading(false)
    }
  }

  const switchTab = (passed) => {
    setTab(passed)
    setPage(1)
    setSelectedKeys([])
    loadResults(jobId, passed, 1, keyword)
  }

  const handleExport = async () => {
    if (!jobId) return
    setExporting(true)
    try {
      await downloadMatchExport(jobId, tab)
      message.success('名单已导出，可用 Excel 直接打开')
    } catch (e) {
      message.error(e.message)
    } finally {
      setExporting(false)
    }
  }

  const compareRows = results.items.filter((r) => selectedKeys.includes(r.id))

  const handleCompareInterpret = async () => {
    const ids = compareRows.map((r) => r.profile_id).filter(Boolean)
    if (ids.length < 2) {
      message.warning('选中候选人需先有人才画像才能解读')
      return
    }
    setCompareInterpLoading(true)
    try {
      const data = await interpretProfiles(ids)
      setCompareInterp(data)
    } catch (e) {
      message.error(e.message)
    } finally {
      setCompareInterpLoading(false)
    }
  }

  const columns = [
    {
      title: '#',
      width: 52,
      render: (_, __, index) => {
        const rank = (page - 1) * pageSize + index + 1
        return (
          <span className={`rank-badge ${rank <= 3 ? `top${rank}` : ''}`}>{rank}</span>
        )
      },
    },
    {
      title: '候选人',
      dataIndex: 'candidate_name',
      width: 170,
      render: (name) => (
        <div style={{ display: 'flex', alignItems: 'center', gap: 9 }}>
          <div
            className="profile-avatar"
            style={{ background: avatarGradient(name), width: 30, height: 30, borderRadius: 9, fontSize: 12 }}
          >
            {initial(name)}
          </div>
          <span className="cell-name">{name}</span>
        </div>
      ),
    },
    {
      title: '学历 / 年限',
      width: 115,
      render: (_, row) => (
        <span className="cell-muted">
          {row.education || '-'} · {row.years_experience ?? 0} 年
        </span>
      ),
    },
    {
      title: '技能',
      dataIndex: 'skills',
      width: 200,
      render: (skills) => {
        const list = skills || []
        return (
          <div className="chip-row skill-cell">
            {list.slice(0, 2).map((s) => (
              <span className="tag-chip skill" key={s}>
                {s}
              </span>
            ))}
            {list.length > 2 && (
              <Tooltip title={list.slice(2).join('、')}>
                <span className="tag-chip default skill-more">+{list.length - 2}</span>
              </Tooltip>
            )}
            {!list.length && <span className="cell-muted">—</span>}
          </div>
        )
      },
    },
    {
      title: '匹配原因',
      dataIndex: 'reason',
      width: 220,
      render: (reason) => (
        <Tooltip title={reason || '暂无说明'} placement="topLeft">
          <span className="cell-muted reason-cell">{reason || '—'}</span>
        </Tooltip>
      ),
    },
    {
      title: '总分',
      dataIndex: 'total_score',
      width: 126,
      sorter: false,
      render: (score, row) => (
        <div className="score-cell">
          <span className={`score-num ${row.passed ? 'pass' : 'fail'}`}>{score}</span>
          <span className="score-track">
            <i className={row.passed ? 'pass' : 'fail'} style={{ width: `${Math.min(score, 100)}%` }} />
          </span>
        </div>
      ),
    },
    {
      title: '结论',
      dataIndex: 'passed',
      width: 88,
      render: (passed) =>
        passed ? (
          <span className="status-pill completed">通过</span>
        ) : (
          <span className="status-pill failed">未通过</span>
        ),
    },
    {
      title: '流程',
      dataIndex: 'pipeline_status',
      width: 86,
      render: (s) => (
        <span className={`pipeline-pill ${s || 'screening'}`}>
          {PIPELINE_LABEL[s] || '待筛'}
        </span>
      ),
    },
    {
      title: '',
      width: 160,
      align: 'right',
      render: (_, row) => (
        <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
          {row.passed && (
            <button
              className="link-btn"
              onClick={async () => {
                setInviteLoading(true)
                setInviteRow(row)
                setInviteOpen(true)
                try {
                  const data = await generateInvite(row.id)
                  setInviteResult(data)
                } catch (e) {
                  message.error(e.message)
                } finally {
                  setInviteLoading(false)
                }
              }}
            >
              AI 邀约
            </button>
          )}
          <button className="link-btn" onClick={() => openDetail(row)}>
            查看归因
          </button>
        </div>
      ),
    },
  ]

  const total = summary?.total || 0
  const passRate = total ? Math.round((summary.passed_count / total) * 100) : 0
  const topScore = results.items[0]?.total_score

  return (
    <>
      <PageHeader
        eyebrow="04 / 匹配中心"
        title="岗位 · 人才匹配"
        subtitle="硬性过滤 → 规则打分 → AI 软性评分 → 评测加权 → 合成总分，每一步都留痕。已完成智能评测的候选人在评分中额外计入 10% 测评权重。点击任意结果可查看逐条得分归因。"
        actions={
          <>
            <Button
              icon={<DeploymentUnitOutlined />}
              disabled={!jobId}
              onClick={() => navigate(`/pipeline?job=${jobId}`)}
            >
              面试看板
            </Button>
            <Button icon={<DownloadOutlined />} loading={exporting} onClick={handleExport} disabled={!total}>
              导出名单
            </Button>
            <Button icon={<ReloadOutlined />} onClick={() => { loadResults(); loadStatus() }} loading={loading}>
              刷新
            </Button>
          </>
        }
      />

      <div className="match-hero">
        <div className="match-hero-left">
          <div style={{ minWidth: 220 }}>
            <span className="label">当前岗位</span>
            <Select
              value={jobId}
              onChange={(id) => setJobId(id)}
              placeholder="选择岗位"
              style={{ width: 280, marginTop: 2 }}
              options={jobs.map((j) => ({ value: j.id, label: j.name }))}
              notFoundContent={<Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="暂无岗位" />}
            />
            <p>
              {job
                ? `合格线 ${job.passing_threshold} 分 · ${
                    (job.hard_conditions?.required_skills || []).length
                      ? `必选 ${job.hard_conditions.required_skills.join(' / ')}`
                      : '无必选技能'
                  }`
                : '请先在岗位配置中创建岗位'}
            </p>
          </div>
        </div>
        <div className="match-hero-right">
          <Button
            type="primary"
            size="large"
            icon={<ThunderboltOutlined />}
            loading={matching}
            disabled={!jobId}
            onClick={runMatch}
          >
            {total ? '重新匹配全量人才' : '一键匹配全量人才'}
          </Button>
        </div>
      </div>

      {(matching || (task && task.status === 'running')) && task && (
        <div className="match-progress">
          <span style={{ fontSize: 12, fontWeight: 650, color: '#0958d9' }}>
            匹配中
          </span>
          <div className="bar">
            <Progress
              percent={task.total ? Math.round(((task.done + task.failed) / task.total) * 100) : 0}
              strokeColor={{ from: '#1677ff', to: '#47c8ff' }}
              showInfo={false}
              size="small"
            />
          </div>
          <span className="stat">
            已处理 <b>{task.done}</b> / {task.total}
            {task.failed ? ` · 失败 ${task.failed}` : ''}
          </span>
        </div>
      )}

      <div className="match-overview">
        <div className="metric-grid overview-metrics">
        <StatCard
          label="候选人数"
          value={summary?.total ?? 0}
          suffix="人"
          foot="参与本轮匹配的有效画像"
          icon={<TeamOutlined />}
        />
        <StatCard
          label="满足条件"
          value={summary?.passed_count ?? 0}
          suffix="人"
          foot={`通过率 ${passRate}%`}
          icon={<CheckCircleFilled />}
          tone="ok"
        />
        <StatCard
          label="未满足"
          value={summary?.failed_count ?? 0}
          suffix="人"
          foot="含硬性条件未达与总分不足"
          icon={<WarningOutlined />}
          tone="bad"
        />
        <StatCard
          label="平均分"
          value={summary?.avg_score ?? 0}
          suffix="分"
          foot={`合格线 ${job?.passing_threshold ?? '-'} 分`}
          icon={<RiseOutlined />}
          tone="warn"
        />
        </div>

        <div className="panel overview-dist">
          <div className="panel-head">
            <div>
              <h3 className="panel-title">分数分布</h3>
              <p className="panel-sub">按 10 分档统计 · 覆盖全量结果</p>
            </div>
            <TrophyOutlined style={{ color: '#c7a53a', fontSize: 16 }} />
          </div>
          <div className="panel-body tight">
            <DistributionChart data={summary?.score_distribution || []} height={150} />
            <div className="dist-foot">
              <span>
                最高分 <b>{topScore ?? '—'}</b>
              </span>
              <span>
                平均分 <b>{summary?.avg_score ?? 0}</b>
              </span>
              <span>
                通过率 <b style={{ color: '#0b7a5c' }}>{passRate}%</b>
              </span>
            </div>
            <div className="extra-prompt" style={{ marginTop: 10, borderLeftColor: '#9dccff' }}>
              <AimOutlined /> 硬性条件未命中会直接判为不通过，但仍保留规则得分，便于复盘岗位条件是否过严。
            </div>
          </div>
        </div>
      </div>

      <div className="panel" style={{ marginTop: 16 }}>
        <div className="filter-bar" style={{ paddingTop: 14, paddingBottom: 14 }}>
            <Segmented
              value={tab}
              onChange={(v) => switchTab(v)}
              options={[
                { value: true, label: `满足 ${summary?.passed_count ?? 0}` },
                { value: false, label: `未满足 ${summary?.failed_count ?? 0}` },
              ]}
            />
            <Input.Search
              allowClear
              size="small"
              placeholder="按候选人姓名筛选"
              style={{ width: 200 }}
              value={keywordInput}
              onChange={(e) => setKeywordInput(e.target.value)}
              onSearch={(v) => {
                setKeyword(v.trim())
                setPage(1)
                setSelectedKeys([])
                loadResults(jobId, tab, 1, v.trim())
              }}
            />
            <Button
              icon={<DiffOutlined />}
              size="small"
              disabled={selectedKeys.length < 2}
              onClick={() => setCompareOpen(true)}
            >
              对比选中{selectedKeys.length ? `（${selectedKeys.length}）` : ''}
            </Button>
          </div>
          <Table
            className="result-table"
            rowKey="id"
            loading={loading}
            tableLayout="fixed"
            scroll={{ x: 1140 }}
            columns={columns}
            dataSource={results.items}
            rowSelection={{
              selectedRowKeys: selectedKeys,
              onChange: (keys) => {
                if (keys.length > 4) {
                  message.warning('最多同时对比 4 位候选人')
                  return
                }
                setSelectedKeys(keys)
                // 选中变化后旧解读不再对应，清空避免误导
                setCompareInterp(null)
              },
              preserveSelectedRowKeys: false,
            }}
            locale={{
              emptyText: (
                <Empty
                  image={Empty.PRESENTED_IMAGE_SIMPLE}
                  description={total ? '当前筛选下没有候选人' : '尚未执行匹配，点击右上角「一键匹配」'}
                />
              ),
            }}
            pagination={{
              current: page,
              pageSize,
              total: results.total,
              showSizeChanger: false,
              showTotal: (t) => `共 ${t} 人`,
              onChange: (p) => {
                setPage(p)
                setSelectedKeys([])
                loadResults(jobId, tab, p, keyword)
              },
            }}
          />
      </div>

      <Drawer
        open={detailOpen}
        onClose={() => setDetailOpen(false)}
        width={700}
        title="匹配结果归因"
      >
        {detailLoading ? (
          <div style={{ padding: '48px 0' }}>
            <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="正在加载归因明细…" />
          </div>
        ) : detail ? (
          <>
            <div className="detail-hero">
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12 }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                  <div
                    className="profile-avatar"
                    style={{
                      background: avatarGradient(detail.resume_snapshot?.name),
                      width: 42,
                      height: 42,
                      borderRadius: 12,
                    }}
                  >
                    {initial(detail.resume_snapshot?.name)}
                  </div>
                  <div>
                    <h3 style={{ fontSize: 20 }}>{detail.resume_snapshot?.name}</h3>
                    <p style={{ margin: '5px 0 0' }}>
                      {detail.resume_snapshot?.education || '-'} · {detail.resume_snapshot?.years ?? 0} 年经验
                    </p>
                  </div>
                </div>
                <div style={{ textAlign: 'right' }}>
                  <div className={`score-num ${detail.passed ? 'pass' : 'fail'}`} style={{ fontSize: 30 }}>
                    {detail.total_score}
                  </div>
                  <span className="cell-muted" style={{ fontSize: 10 }}>
                    总分 / 100
                  </span>
                </div>
              </div>
              <div className="hero-tags">
                {(detail.resume_snapshot?.skills || []).slice(0, 8).map((s) => (
                  <span className="tag-chip skill" key={s}>
                    {s}
                  </span>
                ))}
              </div>
            </div>

            <div className={`verdict ${detail.passed ? '' : 'fail'}`}>
              <span className="icon">
                {detail.passed ? <CheckOutlined /> : <CloseOutlined />}
              </span>
              <span>
                <b>{detail.passed ? '判定通过' : '判定未通过'}</b>
                <br />
                {detail.reason}
              </span>
            </div>

            <div className="detail-section" style={{ marginTop: 0 }}>
              <div className="section-label">得分构成</div>
              <div className="score-summary">
                <div className="cell">
                  <label>规则得分</label>
                  <b>{detail.rule_score ?? 0}</b>
                </div>
                <div className="cell">
                  <label>AI 软性评分</label>
                  <b className="warn">{detail.llm_score ?? '—'}</b>
                </div>
                {detail.resume_snapshot?.assessment_score != null && (
                  <div className="cell">
                    <label>智能评测</label>
                    <b style={{ color: '#1677ff' }}>{detail.resume_snapshot.assessment_score}</b>
                  </div>
                )}
                <div className="cell">
                  <label>总分</label>
                  <b className={detail.passed ? 'pass' : 'fail'}>{detail.total_score}</b>
                </div>
              </div>
              {detail.resume_snapshot?.assessment_score != null && (
                <div className="extra-prompt" style={{ marginTop: 10 }}>
                  总分已按加权合成：90% 规则/AI 得分 + 10% 智能评测分（{detail.resume_snapshot.assessment_score} 分）。
                </div>
              )}
            </div>

            {detail.hard_failed_items?.length > 0 && (
              <div className="detail-section" style={{ marginTop: 12 }}>
                <div className="section-label">硬性未通过项</div>
                <div className="chip-row">
                  {detail.hard_failed_items.map((item) => (
                    <span className="tag-chip default" key={item} style={{ color: '#b42318', background: '#fef1f1', borderColor: '#fadddd' }}>
                      {item}
                    </span>
                  ))}
                </div>
              </div>
            )}

            <div className="detail-section">
              <div className="section-label">逐条得分明细</div>
              <div className="condition-list">
                {(detail.condition_detail || []).map((item, i) => {
                  const hit = item.type === 'hard' ? item.hit : (item.score ?? 0) > 0
                  return (
                    <div className={`condition-item ${hit ? 'hit' : 'miss'}`} key={i}>
                      <span className="mark">{hit ? <CheckOutlined /> : <CloseOutlined />}</span>
                      <div className="body">
                        <div className="title-row">
                          <strong>{item.item}</strong>
                          <span className={`type-badge ${item.type}`}>{TYPE_LABEL[item.type] || item.type}</span>
                        </div>
                        {item.type === 'hard' ? (
                          <div className="nums">
                            期望 {item.expect} · 实际 {item.actual}
                          </div>
                        ) : (
                          <>
                            <div className="why">{item.why}</div>
                            <div className="nums">
                              得分 {item.score} / {item.max}
                            </div>
                          </>
                        )}
                      </div>
                      {item.type !== 'hard' && (
                        <span className="pts">
                          {item.score}
                          <span style={{ color: '#b0b4be', fontWeight: 400 }}> / {item.max}</span>
                        </span>
                      )}
                    </div>
                  )
                })}
              </div>
            </div>

            <div className="detail-section">
              <div className="section-label">匹配快照</div>
              <div className="snapshot-grid">
                <div className="snapshot-box">
                  <h5>岗位条件</h5>
                  <p>
                    名称：<b>{detail.job_snapshot?.name || '-'}</b>
                  </p>
                  <p>
                    最低学历：<b>{detail.job_snapshot?.hard?.min_education || '不限'}</b>
                  </p>
                  <p>
                    最低年限：<b>{detail.job_snapshot?.hard?.min_years ?? 0} 年</b>
                  </p>
                  <p>
                    合格线：<b>{detail.job_snapshot?.threshold ?? '-'} 分</b>
                  </p>
                  {detail.job_snapshot?.extra && (
                    <p style={{ marginTop: 6, color: '#8a8f99' }}>补充：{detail.job_snapshot.extra}</p>
                  )}
                </div>
                <div className="snapshot-box">
                  <h5>候选人快照</h5>
                  <p>
                    姓名：<b>{detail.resume_snapshot?.name || '-'}</b>
                  </p>
                  <p>
                    学历：<b>{detail.resume_snapshot?.education || '-'}</b>
                  </p>
                  <p>
                    年限：<b>{detail.resume_snapshot?.years ?? 0} 年</b>
                  </p>
                  <p>
                    技能：<b>{(detail.resume_snapshot?.skills || []).join('、') || '-'}</b>
                  </p>
                  {detail.resume_snapshot?.assessment_score != null && (
                    <p>
                      智能评测：<b>{detail.resume_snapshot.assessment_score} 分</b>
                    </p>
                  )}
                </div>
              </div>
            </div>

            <div style={{ marginTop: 18, fontSize: 10.5, color: '#b0b4be', textAlign: 'right' }}>
              结果 ID #{detail.id} · 冻结于匹配执行时，不受后续条件修改影响
            </div>
          </>
        ) : null}
      </Drawer>

      <Drawer
        open={compareOpen}
        onClose={() => setCompareOpen(false)}
        width={920}
        title={`候选人对比（${compareRows.length}）`}
      >
        {compareRows.length < 2 ? (
          <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="请至少勾选 2 位候选人" />
        ) : (
          <>
            <div className="detail-section" style={{ marginTop: 0 }}>
              <div className="section-label">六维能力雷达</div>
              <div className="compare-radar">
                <RadarChart
                  height={340}
                  series={compareRows.map((r) => ({ name: r.candidate_name, abilities: r.abilities || {} }))}
                />
              </div>
            </div>

            <div className="detail-section">
              <InterpretPanel
                data={compareInterp}
                loading={compareInterpLoading}
                onGenerate={handleCompareInterpret}
                title="AI 对比解读"
                tip="点击「生成解读」，模型会对比所选候选人的六维差异，并给出选择建议与面试追问方向。"
              />
            </div>

            <div className="detail-section">
              <div className="section-label">关键指标</div>
              <div
                className="compare-grid"
                style={{ gridTemplateColumns: `repeat(${compareRows.length}, minmax(0, 1fr))` }}
              >
                {compareRows.map((r) => (
                  <div className="compare-col" key={r.id}>
                    <div className="compare-head">
                      <div
                        className="profile-avatar"
                        style={{
                          background: avatarGradient(r.candidate_name),
                          width: 34,
                          height: 34,
                          borderRadius: 10,
                          fontSize: 13,
                        }}
                      >
                        {initial(r.candidate_name)}
                      </div>
                      <div>
                        <strong>{r.candidate_name}</strong>
                        <span>
                          {r.education || '-'} · {r.years_experience ?? 0} 年
                        </span>
                      </div>
                    </div>
                    <div className="compare-score">
                      <span className={`score-num ${r.passed ? 'pass' : 'fail'}`}>{r.total_score}</span>
                      <em>总分</em>
                    </div>
                    <div className="compare-rows">
                      <div>
                        <label>智能评测</label>
                        <b>{r.assessment_score ?? '—'}</b>
                      </div>
                      <div>
                        <label>匹配结论</label>
                        <b>{r.passed ? '通过' : '未通过'}</b>
                      </div>
                      <div>
                        <label>流程状态</label>
                        <b>{PIPELINE_LABEL[r.pipeline_status] || '待筛'}</b>
                      </div>
                    </div>
                    <div className="compare-abilities">
                      {COMPARE_DIMS.map((d) => {
                        const val = Number(r.abilities?.[d] ?? 0)
                        return (
                          <div className="ability-row" key={d}>
                            <span>{d}</span>
                            <span className="ability-track">
                              <i style={{ width: `${Math.min(Math.max(val, 0), 100)}%` }} />
                            </span>
                            <b>{val}</b>
                          </div>
                        )
                      })}
                    </div>
                    <div className="compare-skills">
                      {(r.skills || []).slice(0, 6).map((s) => (
                        <span className="tag-chip skill" key={s}>
                          {s}
                        </span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="extra-prompt" style={{ marginTop: 14 }}>
              <AimOutlined /> 对比覆盖当前页勾选的 2~4 位候选人；能力维度来自人才画像六维评分。
            </div>
          </>
        )}
      </Drawer>
      {/* AI 邀约结果 */}
      <Drawer
        open={inviteOpen}
        onClose={() => { setInviteOpen(false); setInviteResult(null) }}
        width={520}
        title={`AI 邀约 · ${inviteRow?.candidate_name || ''}`}
      >
        {inviteLoading ? (
          <div style={{ padding: '60px 0', textAlign: 'center', color: '#888' }}>
            AI 正在生成个性化邀约…
          </div>
        ) : inviteResult ? (
          <div className="invite-letter">
            <div className="invite-subject">
              <b>主题：</b>{inviteResult.subject}
            </div>
            <p className="invite-greeting">{inviteResult.greeting}</p>
            {inviteResult.highlights?.length > 0 && (
              <div className="invite-highlights">
                {inviteResult.highlights.map((h, i) => (
                  <div key={i} className="invite-highlight">✦ {h}</div>
                ))}
              </div>
            )}
            <p className="invite-next">{inviteResult.next_steps}</p>
            <p className="invite-sign">{inviteResult.signature}</p>
          </div>
        ) : null}
      </Drawer>
    </>
  )
}
