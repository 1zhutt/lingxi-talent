import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { App, Button, Empty, Input, Select, Spin, Tooltip } from 'antd'
import {
  AimOutlined,
  ArrowRightOutlined,
  CloseOutlined,
  DeploymentUnitOutlined,
  ReloadOutlined,
  SearchOutlined,
  UndoOutlined,
} from '@ant-design/icons'
import PageHeader from '../components/PageHeader'
import { fetchJobs, fetchPipelineBoard, updatePipelineStatus } from '../api'
import { avatarGradient, initial } from '../utils/format'

const LABEL = {
  screening: '待筛',
  scheduled: '已约面',
  interviewing: '面试中',
  passed: '通过',
  rejected: '淘汰',
}
// 状态机：通过后不再自动向后推进，由 HR 决定淘汰或保持
const NEXT = { screening: 'scheduled', scheduled: 'interviewing', interviewing: 'passed' }
const EMPTY_HINT = {
  screening: '匹配通过者会先进入待筛',
  scheduled: '约面后卡片移动到这里',
  interviewing: '面试进行中的候选人',
  passed: '面试通过后归档到此列',
  rejected: '淘汰的候选人可随时恢复',
}

export default function Pipeline() {
  const { message } = App.useApp()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const [jobs, setJobs] = useState([])
  const [jobId, setJobId] = useState(null)
  const [board, setBoard] = useState(null)
  const [loading, setLoading] = useState(false)
  const [moving, setMoving] = useState(null)
  const [keyword, setKeyword] = useState('')

  useEffect(() => {
    fetchJobs({ page: 1, page_size: 100 })
      .then((data) => {
        const items = data.items || []
        setJobs(items)
        const fromQuery = Number(new URLSearchParams(searchParams.toString()).get('job'))
        const target = items.find((j) => j.id === fromQuery) || items[0]
        if (target) setJobId(target.id)
      })
      .catch((e) => message.error(e.message))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [message, searchParams])

  const load = async (id = jobId) => {
    if (!id) return
    setLoading(true)
    try {
      setBoard(await fetchPipelineBoard(id))
    } catch (e) {
      message.error(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (!jobId) return
    setBoard(null)
    setKeyword('')
    load(jobId)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [jobId])

  const moveTo = async (row, status) => {
    setMoving(row.id)
    try {
      await updatePipelineStatus(row.id, status)
      message.success(`${row.candidate_name} 已更新为「${LABEL[status]}」`)
      await load()
    } catch (e) {
      message.error(e.message)
    } finally {
      setMoving(null)
    }
  }

  const columns = board?.columns || []
  const kw = keyword.trim().toLowerCase()
  const filteredColumns = columns.map((col) => ({
    ...col,
    items: kw
      ? col.items.filter(
          (r) =>
            (r.candidate_name || '').toLowerCase().includes(kw) ||
            (r.skills || []).some((s) => String(s).toLowerCase().includes(kw))
        )
      : col.items,
  }))
  const countOf = (status) => columns.find((c) => c.status === status)?.items.length || 0
  const filteredTotal = filteredColumns.reduce((sum, c) => sum + c.items.length, 0)

  return (
    <>
      <PageHeader
        eyebrow="05 / 面试流程"
        title="面试流程看板"
        subtitle="匹配通过的候选人进入流程：待筛 → 已约面 → 面试中 → 通过 / 淘汰。卡片上直接推进状态，全流程留痕。"
        actions={
          <>
            <Button
              icon={<DeploymentUnitOutlined />}
              disabled={!jobId}
              onClick={() => navigate(`/matching?job=${jobId}`)}
            >
              返回匹配中心
            </Button>
            <Button icon={<ReloadOutlined />} loading={loading} onClick={() => load()}>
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
              onChange={setJobId}
              placeholder="选择岗位"
              style={{ width: 280, marginTop: 2 }}
              options={jobs.map((j) => ({ value: j.id, label: j.name }))}
              notFoundContent={<Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="暂无岗位" />}
            />
            <p>
              {board ? `已进入流程 ${board.total} 人 · 仅统计匹配通过者` : '请选择岗位查看流程'}
            </p>
          </div>
          <div className="pipeline-stats">
            <div className="pipeline-stat">
              <label>待筛</label>
              <b>{countOf('screening')}</b>
            </div>
            <div className="pipeline-stat">
              <label>已约面</label>
              <b>{countOf('scheduled')}</b>
            </div>
            <div className="pipeline-stat">
              <label>面试中</label>
              <b>{countOf('interviewing')}</b>
            </div>
            <div className="pipeline-stat pass">
              <label>已通过</label>
              <b>{countOf('passed')}</b>
            </div>
            <div className="pipeline-stat reject">
              <label>已淘汰</label>
              <b>{countOf('rejected')}</b>
            </div>
          </div>
        </div>
        <div className="match-hero-right">
          <Input
            allowClear
            prefix={<SearchOutlined />}
            placeholder="搜索候选人 / 技能"
            style={{ width: 230 }}
            value={keyword}
            onChange={(e) => setKeyword(e.target.value)}
          />
        </div>
      </div>

      <Spin spinning={loading}>
        {board && board.total === 0 ? (
          <div className="panel" style={{ padding: '56px 0' }}>
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description="该岗位暂无匹配通过的候选人，先去匹配中心执行匹配"
            >
              <Button type="primary" onClick={() => navigate(`/matching?job=${jobId}`)}>
                去匹配中心
              </Button>
            </Empty>
          </div>
        ) : kw && filteredTotal === 0 ? (
          <div className="panel" style={{ padding: '56px 0' }}>
            <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description={`没有找到与「${keyword}」匹配的候选人`} />
          </div>
        ) : (
          <div className="pipeline-board">
            {filteredColumns.map((col) => (
              <div className="pipeline-col" key={col.status}>
                <div className={`pipeline-col-head ${col.status}`}>
                  <span>{col.label}</span>
                  <em>{col.items.length}</em>
                </div>
                <div className="pipeline-col-body">
                  {col.items.length ? (
                    col.items.map((row) => (
                      <div className="pipeline-card" key={row.id}>
                        <div className="pipeline-card-top">
                          <div
                            className="profile-avatar"
                            style={{
                              background: avatarGradient(row.candidate_name),
                              width: 32,
                              height: 32,
                              borderRadius: 9,
                              fontSize: 12,
                            }}
                          >
                            {initial(row.candidate_name)}
                          </div>
                          <div className="who">
                            <strong>{row.candidate_name}</strong>
                            <span>
                              {row.education || '-'} · {row.years_experience ?? 0} 年
                            </span>
                          </div>
                          <b className={`score-num ${row.passed ? 'pass' : 'fail'}`}>
                            {row.total_score}
                          </b>
                        </div>
                        <div className="pipeline-card-skills">
                          {(row.skills || []).slice(0, 2).map((s) => (
                            <span className="tag-chip skill" key={s}>
                              {s}
                            </span>
                          ))}
                          {(row.skills || []).length > 2 && (
                            <Tooltip title={row.skills.slice(2).join('、')}>
                              <span className="tag-chip default">+{row.skills.length - 2}</span>
                            </Tooltip>
                          )}
                          {!row.skills?.length && <span className="pipeline-none">暂无技能标签</span>}
                        </div>
                        <div className="pipeline-card-meta">
                          <span>
                            智能评测 <b>{row.assessment_score ?? '—'}</b>
                          </span>
                          <span>匹配 {row.total_score} 分</span>
                        </div>
                        <div className="pipeline-card-actions">
                          {NEXT[col.status] && (
                            <Button
                              size="small"
                              type="primary"
                              ghost
                              icon={<ArrowRightOutlined />}
                              loading={moving === row.id}
                              onClick={() => moveTo(row, NEXT[col.status])}
                            >
                              {LABEL[NEXT[col.status]]}
                            </Button>
                          )}
                          {col.status !== 'rejected' && (
                            <Button
                              size="small"
                              danger
                              icon={<CloseOutlined />}
                              loading={moving === row.id}
                              onClick={() => moveTo(row, 'rejected')}
                            >
                              淘汰
                            </Button>
                          )}
                          {col.status === 'rejected' && (
                            <Button
                              size="small"
                              icon={<UndoOutlined />}
                              loading={moving === row.id}
                              onClick={() => moveTo(row, 'screening')}
                            >
                              恢复待筛
                            </Button>
                          )}
                        </div>
                      </div>
                    ))
                  ) : (
                    <div className="pipeline-empty">
                      <AimOutlined />
                      <span>{kw ? '无匹配结果' : EMPTY_HINT[col.status]}</span>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </Spin>
    </>
  )
}
