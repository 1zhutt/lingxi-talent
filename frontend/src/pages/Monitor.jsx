import { useCallback, useEffect, useState } from 'react'
import { App, Button, Empty, Select, Table, Tooltip } from 'antd'
import {
  ApiOutlined,
  CheckCircleFilled,
  ClockCircleOutlined,
  ReloadOutlined,
  WarningOutlined,
} from '@ant-design/icons'
import PageHeader from '../components/PageHeader'
import StatCard from '../components/StatCard'
import { fetchLlmLogs, fetchLlmLogSummary } from '../api'
import { formatDate } from '../utils/format'

const PURPOSE = {
  resume_extract: '简历抽取',
  profile_gen: '画像生成',
  soft_score: '软性评分',
  assessment_judge: '主观题阅卷',
  profile_interpret: '雷达解读',
}
const STATUS = {
  success: { label: '成功', cls: 'completed' },
  retried: { label: '重试', cls: 'waiting' },
  failed: { label: '失败', cls: 'failed' },
}
const ADAPTER = { ollama: 'Ollama', rule: '规则降级' }

export default function Monitor() {
  const { message } = App.useApp()
  const [summary, setSummary] = useState(null)
  const [rows, setRows] = useState({ items: [], total: 0 })
  const [loading, setLoading] = useState(false)
  const [page, setPage] = useState(1)
  const [pageSize] = useState(15)
  const [purpose, setPurpose] = useState()
  const [status, setStatus] = useState()

  const load = useCallback(async () => {
    setLoading(true)
    try {
      const [sum, data] = await Promise.all([
        fetchLlmLogSummary().catch(() => null),
        fetchLlmLogs({
          purpose: purpose || undefined,
          status: status || undefined,
          page,
          page_size: pageSize,
        }),
      ])
      setSummary(sum)
      setRows({ items: data.items || [], total: data.total || 0 })
    } catch (e) {
      message.error(e.message)
    } finally {
      setLoading(false)
    }
  }, [purpose, status, page, pageSize, message])

  useEffect(() => {
    load()
  }, [load])

  const total = summary?.total || 0
  const successRate = total ? Math.round((summary.success / total) * 100) : 0

  const columns = [
    {
      title: '时间',
      dataIndex: 'created_at',
      width: 150,
      render: (v) => (
        <span className="cell-muted">{formatDate(v, 'MM-DD HH:mm:ss')}</span>
      ),
    },
    {
      title: '用途',
      dataIndex: 'purpose',
      width: 110,
      render: (v) => <span className="tag-chip default">{PURPOSE[v] || v || '-'}</span>,
    },
    {
      title: '适配器',
      dataIndex: 'adapter',
      width: 100,
      render: (v) => (
        <span className={`tag-chip ${v === 'ollama' ? 'skill' : 'default'}`}>
          {ADAPTER[v] || v || '-'}
        </span>
      ),
    },
    {
      title: '模型',
      dataIndex: 'model',
      width: 150,
      render: (v) => <span className="cell-muted">{v || '—'}</span>,
    },
    {
      title: '状态',
      dataIndex: 'status',
      width: 96,
      render: (v) => {
        const s = STATUS[v] || { label: v, cls: 'waiting' }
        return (
          <span className={`status-pill ${s.cls}`}>
            <span className="dot" />
            {s.label}
          </span>
        )
      },
    },
    {
      title: '耗时',
      dataIndex: 'duration_ms',
      width: 100,
      render: (v) => (
        <span className="cell-muted">
          {v == null ? '—' : v >= 1000 ? `${(v / 1000).toFixed(1)} s` : `${v} ms`}
        </span>
      ),
    },
    {
      title: '关联对象',
      width: 120,
      render: (_, row) =>
        row.ref_id ? (
          <span className="cell-muted">
            {row.ref_type || 'ref'} #{row.ref_id}
          </span>
        ) : (
          <span className="cell-muted">—</span>
        ),
    },
    {
      title: '错误信息',
      dataIndex: 'error_message',
      ellipsis: { showTitle: false },
      render: (v) =>
        v ? (
          <Tooltip title={v} placement="topLeft">
            <span className="cell-muted" style={{ color: '#b42318' }}>
              {v}
            </span>
          </Tooltip>
        ) : (
          <span className="cell-muted">—</span>
        ),
    },
  ]

  return (
    <>
      <PageHeader
        eyebrow="系统 / AI 监控"
        title="大模型调用监控"
        subtitle="所有 LangChain Agent 调用都会留痕：用途、适配器、耗时与错误。Ollama 不可用时会自动降级为规则引擎，并在适配器列标注「规则降级」。"
        actions={
          <Button icon={<ReloadOutlined />} loading={loading} onClick={load}>
            刷新
          </Button>
        }
      />

      <div className="metric-grid">
        <StatCard
          label="调用总量"
          value={summary?.total ?? 0}
          suffix="次"
          foot="含抽取 / 画像 / 评分 / 阅卷"
          icon={<ApiOutlined />}
        />
        <StatCard
          label="成功率"
          value={successRate}
          suffix="%"
          foot={`成功 ${summary?.success ?? 0} · 失败 ${summary?.failed ?? 0}`}
          icon={<CheckCircleFilled />}
          tone="ok"
        />
        <StatCard
          label="平均耗时"
          value={
            summary?.avg_duration_ms
              ? (summary.avg_duration_ms / 1000).toFixed(2)
              : 0
          }
          suffix="秒"
          foot="按有耗时记录的调用统计"
          icon={<ClockCircleOutlined />}
          tone="warn"
        />
        <StatCard
          label="规则降级"
          value={summary?.adapters?.rule ?? 0}
          suffix="次"
          foot={`Ollama 调用 ${summary?.adapters?.ollama ?? 0} 次`}
          icon={<WarningOutlined />}
          tone="bad"
        />
      </div>

      <div className="panel">
        <div className="filter-bar" style={{ paddingTop: 14, paddingBottom: 14 }}>
          <Select
            allowClear
            size="small"
            placeholder="按用途筛选"
            style={{ width: 150 }}
            value={purpose}
            onChange={(v) => {
              setPurpose(v)
              setPage(1)
            }}
            options={Object.entries(PURPOSE).map(([value, label]) => ({ value, label }))}
          />
          <Select
            allowClear
            size="small"
            placeholder="按状态筛选"
            style={{ width: 140 }}
            value={status}
            onChange={(v) => {
              setStatus(v)
              setPage(1)
            }}
            options={Object.entries(STATUS).map(([value, s]) => ({ value, label: s.label }))}
          />
          <span className="cell-muted" style={{ marginLeft: 'auto', fontSize: 11 }}>
            共 {rows.total} 条调用记录
          </span>
        </div>
        <Table
          className="result-table"
          rowKey="id"
          loading={loading}
          columns={columns}
          dataSource={rows.items}
          locale={{
            emptyText: (
              <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="暂无 AI 调用记录" />
            ),
          }}
          pagination={{
            current: page,
            pageSize,
            total: rows.total,
            showSizeChanger: false,
            showTotal: (t) => `共 ${t} 条`,
            onChange: setPage,
          }}
        />
      </div>
    </>
  )
}
