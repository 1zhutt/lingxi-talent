import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import {
  App,
  Button,
  Drawer,
  Empty,
  Input,
  Popconfirm,
  Segmented,
  Select,
  Table,
  Tooltip,
  Upload,
} from 'antd'
import {
  CloudUploadOutlined,
  DeleteOutlined,
  DownloadOutlined,
  InboxOutlined,
  ReloadOutlined,
  UploadOutlined,
  CloseOutlined,
  FileTextOutlined,
} from '@ant-design/icons'
import PageHeader from '../components/PageHeader'
import StatusPill from '../components/StatusPill'
import {
  clearQueue,
  deleteQueueTask,
  deleteResume,
  downloadResume,
  fetchJobs,
  fetchQueue,
  fetchResumeDetail,
  generateProfileForResume,
  fetchResumes,
  retryQueueTask,
  setQueueConcurrency,
  uploadResumes,
} from '../api'
import {
  RESUME_STATUS,
  TASK_STATUS,
  formatBytes,
  formatDate,
} from '../utils/format'

const STATUS_OPTIONS = [
  { label: '全部', value: 'all' },
  { label: '等待解析', value: 'waiting' },
  { label: '解析中', value: 'parsing' },
  { label: '已完成', value: 'completed' },
  { label: '解析失败', value: 'failed' },
]

export default function Resumes() {
  const { message, modal } = App.useApp()
  const inputRef = useRef(null)
  const prevDone = useRef(-1)

  const [files, setFiles] = useState([])
  const [uploading, setUploading] = useState(false)
  const [jobId, setJobId] = useState(null)
  const [jobs, setJobs] = useState([])

  const [queue, setQueue] = useState(null)
  const [clearing, setClearing] = useState(false)

  const [list, setList] = useState({ items: [], total: 0 })
  const [loading, setLoading] = useState(false)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(10)
  const [status, setStatus] = useState('all')
  const [keyword, setKeyword] = useState('')
  const [keywordInput, setKeywordInput] = useState('')

  const [detail, setDetail] = useState(null)
  const [detailOpen, setDetailOpen] = useState(false)
  const [detailLoading, setDetailLoading] = useState(false)
  const [profileGenerating, setProfileGenerating] = useState(false)
  // 当前抽屉里打开的简历文件 id：请求回来时用它判断用户是否已切换简历
  const detailFileIdRef = useRef(null)
  // URL 上的 ?resume= 支持从画像页直接跳转到某份简历的详情
  const [searchParams, setSearchParams] = useSearchParams()

  const loadList = useCallback(async () => {
    setLoading(true)
    try {
      const data = await fetchResumes({
        page,
        page_size: pageSize,
        status: status === 'all' ? undefined : status,
        keyword: keyword || undefined,
      })
      setList({ items: data.items, total: data.total })
    } catch (e) {
      message.error(e.message)
    } finally {
      setLoading(false)
    }
  }, [page, pageSize, status, keyword, message])

  const loadQueue = useCallback(async () => {
    try {
      const data = await fetchQueue()
      setQueue(data)
      // 有新的解析完成时自动刷新列表，避免用户手动刷新
      if (prevDone.current !== -1 && data.completed !== prevDone.current) {
        loadList()
      }
      prevDone.current = data.completed
    } catch {
      /* 轮询失败静默处理，避免打断操作 */
    }
  }, [loadList])

  useEffect(() => {
    loadList()
  }, [loadList])

  useEffect(() => {
    loadQueue()
    const timer = setInterval(loadQueue, 2000)
    return () => clearInterval(timer)
  }, [loadQueue])

  useEffect(() => {
    fetchJobs({ page_size: 100, status: 'active' })
      .then((d) => setJobs(d.items || []))
      .catch(() => {})
  }, [])

  // 从画像页带 ?resume=id 跳转过来时，自动打开对应简历详情
  useEffect(() => {
    const rid = searchParams.get('resume')
    if (rid && !detailOpen) {
      openDetail({ id: Number(rid) })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const addFiles = (incoming) => {
    setFiles((prev) => {
      const seen = new Set(prev.map((f) => `${f.name}-${f.size}`))
      const next = [...prev]
      incoming.forEach((f) => {
        const key = `${f.name}-${f.size}`
        if (!seen.has(key)) {
          seen.add(key)
          next.push(f)
        }
      })
      return next
    })
  }

  const removeFile = (idx) => setFiles((prev) => prev.filter((_, i) => i !== idx))

  const doUpload = async (targetFiles, confirmDuplicate = false) => {
    if (!targetFiles.length) return
    setUploading(true)
    try {
      const res = await uploadResumes(targetFiles, {
        jobProfileId: jobId,
        confirmDuplicate,
      })
      const parts = []
      if (res.accepted) parts.push(`成功 ${res.accepted} 份`)
      if (res.rejected?.length) parts.push(`失败 ${res.rejected.length} 份`)
      if (res.duplicates?.length) parts.push(`疑似重复 ${res.duplicates.length} 份`)
      if (res.accepted) {
        message.success(`已提交解析：${parts.join('，')}`)
      } else {
        message.warning(parts.join('，') || '没有文件被接收')
      }
      res.rejected?.forEach((r) => message.error(`${r.filename}：${r.reason}`))

      if (res.duplicates?.length) {
        const dupNames = res.duplicates.map((d) => d.filename)
        const dupFiles = targetFiles.filter((f) => dupNames.includes(f.name))
        modal.confirm({
          title: '检测到同名简历',
          content: (
            <div style={{ fontSize: 12.5, lineHeight: 1.7 }}>
              以下文件已存在，是否覆盖旧文件并重新解析？
              <div className="chip-row" style={{ marginTop: 10 }}>
                {dupNames.map((n) => (
                  <span className="tag-chip default" key={n}>
                    {n}
                  </span>
                ))}
              </div>
            </div>
          ),
          okText: '覆盖并上传',
          cancelText: '跳过',
          onOk: async () => {
            await doUpload(dupFiles, true)
          },
        })
        return
      }
      setFiles([])
      setJobId(null)
      await loadQueue()
      await loadList()
    } catch (e) {
      message.error(e.message)
    } finally {
      setUploading(false)
    }
  }

  const openDetail = async (row) => {
    detailFileIdRef.current = row.id
    setDetailOpen(true)
    setDetail(null)
    setDetailLoading(true)
    setSearchParams({ resume: String(row.id) }, { replace: true })
    try {
      const data = await fetchResumeDetail(row.id)
      if (detailFileIdRef.current !== row.id) return
      setDetail(data)
    } catch (e) {
      if (detailFileIdRef.current === row.id) message.error(e.message)
    } finally {
      if (detailFileIdRef.current === row.id) setDetailLoading(false)
    }
  }

  // 解析成功但画像缺失时的补救入口（AI 超时/生成失败都能在这里一键重试）
  const generateProfile = async () => {
    if (!detail?.parsed) return
    const fileId = detail.file.id
    setProfileGenerating(true)
    try {
      await generateProfileForResume(detail.parsed.id)
      message.success('画像已生成，可到人才画像页查看')
      const fresh = await fetchResumeDetail(fileId)
      // 生成期间用户可能已关闭抽屉或切换到别的简历，避免把旧简历详情写回当前抽屉
      if (detailFileIdRef.current === fileId) setDetail(fresh)
      loadList()
    } catch (e) {
      message.error(e.message)
    } finally {
      setProfileGenerating(false)
    }
  }

  const handleDelete = async (row) => {
    try {
      await deleteResume(row.id)
      message.success('已删除该简历')
      loadList()
    } catch (e) {
      message.error(e.message)
    }
  }

  const handleRetry = async (taskId) => {
    try {
      await retryQueueTask(taskId)
      message.success('已重新排队')
      loadQueue()
    } catch (e) {
      message.error(e.message)
    }
  }

  const handleTaskDelete = async (taskId) => {
    try {
      await deleteQueueTask(taskId)
      loadQueue()
    } catch (e) {
      message.error(e.message)
    }
  }

  const handleClear = async () => {
    setClearing(true)
    try {
      const res = await clearQueue()
      message.success(`已清空 ${res.cleared} 个等待任务`)
      loadQueue()
      loadList()
    } catch (e) {
      message.error(e.message)
    } finally {
      setClearing(false)
    }
  }

  const totalQ = useMemo(() => {
    if (!queue) return 1
    return Math.max(queue.waiting + queue.running + queue.completed + queue.failed, 1)
  }, [queue])

  const columns = [
    {
      title: '文件',
      dataIndex: 'filename',
      render: (name, row) => (
        <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
          <button
            className="link-btn"
            style={{ padding: 0, color: '#171a20', fontWeight: 650 }}
            onClick={() => openDetail(row)}
          >
            {name}
          </button>
          {row.duplicate_of && (
            <Tooltip title={`与简历 #${row.duplicate_of} 联系方式相同，疑似同一人`}>
              <span className="tag-chip warn" style={{ fontSize: 10, padding: '1px 8px' }}>
                疑似重复
              </span>
            </Tooltip>
          )}
        </div>
      ),
    },
    {
      title: '大小',
      dataIndex: 'size_bytes',
      width: 92,
      render: (v) => <span className="cell-muted mono">{formatBytes(v)}</span>,
    },
    {
      title: '解析状态',
      dataIndex: 'status',
      width: 122,
      render: (s) => <StatusPill status={s} mapping={RESUME_STATUS} />,
    },
    {
      title: '尝试',
      dataIndex: 'attempts',
      width: 68,
      render: (v) => <span className="cell-muted">{v ?? 0} 次</span>,
    },
    {
      title: '最近错误',
      dataIndex: 'error_message',
      ellipsis: true,
      render: (v) =>
        v ? (
          <Tooltip title={v}>
            <span style={{ color: '#c23b3f', fontSize: 11.5 }}>{v}</span>
          </Tooltip>
        ) : (
          <span className="cell-muted">-</span>
        ),
    },
    {
      title: '上传时间',
      dataIndex: 'created_at',
      width: 130,
      render: (v) => <span className="cell-muted">{formatDate(v)}</span>,
    },
    {
      title: '',
      key: 'actions',
      width: 128,
      align: 'right',
      render: (_, row) => (
        <div className="cell-actions">
          <button className="link-btn" onClick={() => openDetail(row)}>
            详情
          </button>
          <button className="link-btn" onClick={() => downloadResume(row.id, row.filename).catch((e) => message.error(e.message))}>
            下载
          </button>
          <Popconfirm
            title="删除该简历？"
            description="软删除，解析结果不再展示"
            okText="删除"
            cancelText="取消"
            onConfirm={() => handleDelete(row)}
          >
            <button className="link-btn danger">删除</button>
          </Popconfirm>
        </div>
      ),
    },
  ]

  return (
    <>
      <PageHeader
        eyebrow="01 / 简历库"
        title="简历智能筛选"
        subtitle="批量上传 PDF、DOCX、TXT 简历，系统自动解析为结构化档案并生成人才画像。全过程在本机完成，数据不出内网。"
        actions={
          <>
            <Button icon={<ReloadOutlined />} onClick={() => { loadList(); loadQueue() }}>
              刷新
            </Button>
            <Button type="primary" icon={<UploadOutlined />} onClick={() => inputRef.current?.click()}>
              上传简历
            </Button>
            <input
              ref={inputRef}
              type="file"
              multiple
              accept=".pdf,.docx,.txt"
              style={{ display: 'none' }}
              onChange={(e) => {
                addFiles(Array.from(e.target.files || []))
                e.target.value = ''
              }}
            />
          </>
        }
      />

      <div className="split-2">
        <div className="panel upload-panel">
          <div className="panel-head">
            <div>
              <h3 className="panel-title">上传简历</h3>
              <p className="panel-sub">支持 PDF / DOCX / TXT，单文件不超过 20MB，可多选。</p>
            </div>
            <span className="tag-chip default">BATCH UPLOAD</span>
          </div>
          <div className="panel-body tight">
            <div className="upload-zone">
              <Upload.Dragger
                multiple
                accept=".pdf,.docx,.txt"
                showUploadList={false}
                disabled={uploading}
                beforeUpload={(file) => {
                  addFiles([file])
                  return false
                }}
              >
                <div className="upload-inner">
                  <div className="upload-badge">
                    <InboxOutlined />
                  </div>
                  <div className="upload-copy">
                    <strong>拖拽简历到此处，或点击选择文件</strong>
                    <p>
                      上传后自动进入解析队列，队列与进度可在右侧实时查看。
                      <br />
                      <em>同名文件会提示疑似重复，可选择覆盖。</em>
                    </p>
                  </div>
                </div>
              </Upload.Dragger>
            </div>

            {files.length > 0 && (
              <div className="file-chips">
                {files.map((f, i) => (
                  <span className="file-chip" key={`${f.name}-${i}`}>
                    <FileTextOutlined style={{ color: '#8b8f99' }} />
                    <span>{f.name}</span>
                    <em style={{ color: '#9ca3af', fontStyle: 'normal', fontSize: 10 }}>
                      {formatBytes(f.size)}
                    </em>
                    <button type="button" onClick={() => removeFile(i)} aria-label="移除">
                      <CloseOutlined />
                    </button>
                  </span>
                ))}
              </div>
            )}

            <div style={{ display: 'flex', gap: 10, marginTop: 16, alignItems: 'center' }}>
              <Select
                allowClear
                value={jobId}
                onChange={setJobId}
                placeholder="关联岗位（可选）"
                style={{ flex: 1 }}
                options={jobs.map((j) => ({ value: j.id, label: j.name }))}
              />
              <Button
                type="primary"
                icon={<CloudUploadOutlined />}
                loading={uploading}
                disabled={!files.length}
                onClick={() => doUpload(files)}
              >
                上传 {files.length ? `${files.length} 份` : ''}
              </Button>
            </div>

            <div className="flow-steps">
              <div className="flow-step">
                <span className="idx">01</span>
                <span>
                  <b>上传文件</b> · 批量选择，同名文件自动提示
                </span>
              </div>
              <div className="flow-step">
                <span className="idx">02</span>
                <span>
                  <b>解析入队</b> · 抽取姓名、学历、技能等结构化字段
                </span>
              </div>
              <div className="flow-step">
                <span className="idx">03</span>
                <span>
                  <b>生成画像</b> · 标签、六维能力与语义向量一步到位
                </span>
              </div>
            </div>
          </div>
        </div>

        <div className="panel">
          <div className="panel-head">
            <div>
              <h3 className="panel-title">解析队列</h3>
              <p className="panel-sub">每 2 秒自动刷新 · 失败任务可重试</p>
            </div>
            <Select
              size="small"
              value={queue?.settings?.concurrency ?? 1}
              style={{ width: 108 }}
              options={[1, 2, 3, 4].map((n) => ({ value: n, label: `并发 ${n}` }))}
              onChange={async (n) => {
                try {
                  await setQueueConcurrency(n)
                  message.success(`并发已调整为 ${n}`)
                  loadQueue()
                } catch (e) {
                  message.error(e.message)
                }
              }}
            />
          </div>
          <div className="panel-body tight">
            {!queue ? (
              <div style={{ padding: '28px 0' }}>
                <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="正在连接解析队列…" />
              </div>
            ) : (
              <>
                <div className="queue-track">
                  <i
                    className="seg-done"
                    style={{ width: `${(queue.completed / totalQ) * 100}%` }}
                  />
                  <i className="seg-run" style={{ width: `${(queue.running / totalQ) * 100}%` }} />
                  <i className="seg-wait" style={{ width: `${(queue.waiting / totalQ) * 100}%` }} />
                  <i className="seg-fail" style={{ width: `${(queue.failed / totalQ) * 100}%` }} />
                </div>
                <div className="queue-legend">
                  <span>
                    <b>{queue.completed}</b> 已完成
                  </span>
                  <span>
                    <b>{queue.running}</b> 解析中
                  </span>
                  <span>
                    <b>{queue.waiting}</b> 等待
                  </span>
                  <span>
                    <b>{queue.failed}</b> 失败
                  </span>
                </div>

                <div className="queue-list">
                  {queue.items?.length ? (
                    queue.items.slice(0, 30).map((item) => (
                      <div className="queue-row" key={item.task_id}>
                        <span className="name">{item.filename}</span>
                        {item.error_message && (
                          <Tooltip title={item.error_message}>
                            <span className="err">{item.error_message}</span>
                          </Tooltip>
                        )}
                        <StatusPill
                          status={item.status}
                          mapping={TASK_STATUS}
                          label={TASK_STATUS[item.status]?.label}
                        />
                        <div className="queue-actions">
                          {item.status === 'failed' && (
                            <Tooltip title="重试">
                              <button
                                className="icon-btn"
                                style={{ width: 24, height: 24, color: '#8b8f99' }}
                                onClick={() => handleRetry(item.task_id)}
                              >
                                <ReloadOutlined />
                              </button>
                            </Tooltip>
                          )}
                          {(item.status === 'waiting' || item.status === 'failed') && (
                            <Tooltip title="移除任务">
                              <button
                                className="icon-btn"
                                style={{ width: 24, height: 24, color: '#8b8f99' }}
                                onClick={() => handleTaskDelete(item.task_id)}
                              >
                                <DeleteOutlined />
                              </button>
                            </Tooltip>
                          )}
                        </div>
                      </div>
                    ))
                  ) : (
                    <div style={{ padding: '18px 0', textAlign: 'center' }}>
                      <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="队列空闲，上传简历后自动开始" />
                    </div>
                  )}
                </div>

                {queue.waiting > 0 && (
                  <div style={{ marginTop: 10, textAlign: 'right' }}>
                    <Popconfirm
                      title={`清空 ${queue.waiting} 个等待任务？`}
                      okText="清空"
                      cancelText="取消"
                      onConfirm={handleClear}
                    >
                      <Button size="small" danger loading={clearing} type="text">
                        清空等待队列
                      </Button>
                    </Popconfirm>
                  </div>
                )}
              </>
            )}
          </div>
        </div>
      </div>

      <div className="panel" style={{ marginTop: 16 }}>
        <div className="filter-bar">
          <Segmented
            options={STATUS_OPTIONS}
            value={status}
            onChange={(v) => {
              setStatus(v)
              setPage(1)
            }}
          />
          <div className="filter-right">
            <Input.Search
              allowClear
              placeholder="搜索文件名或候选人姓名"
              style={{ width: 260 }}
              value={keywordInput}
              onChange={(e) => setKeywordInput(e.target.value)}
              onSearch={(v) => {
                setKeyword(v.trim())
                setPage(1)
              }}
            />
          </div>
        </div>
        <Table
          rowKey="id"
          loading={loading}
          columns={columns}
          dataSource={list.items}
          locale={{ emptyText: <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="暂无简历，先上传几份试试" /> }}
          pagination={{
            current: page,
            pageSize,
            total: list.total,
            showSizeChanger: false,
            showTotal: (t) => `共 ${t} 份`,
            onChange: (p) => setPage(p),
            pageSizeOptions: [10],
          }}
        />
      </div>

      <Drawer
        open={detailOpen}
        onClose={() => {
          setDetailOpen(false)
          detailFileIdRef.current = null
          setSearchParams({}, { replace: true })
        }}
        width={640}
        title={detail?.file?.filename || '简历详情'}
        extra={
          detail?.file ? (
            <Button
              size="small"
              icon={<DownloadOutlined />}
              onClick={() => downloadResume(detail.file.id, detail.file.filename).catch((e) => message.error(e.message))}
            >
              下载原文件
            </Button>
          ) : null
        }
      >
        {detailLoading ? (
          <div style={{ padding: '40px 0' }}>
            <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="正在加载详情…" />
          </div>
        ) : detail ? (
          <>
            <div className="detail-hero">
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 12 }}>
                <h3>{detail.parsed?.name || '尚未解析'}</h3>
                <StatusPill status={detail.file.status} mapping={RESUME_STATUS} />
              </div>
              <p>
                {formatBytes(detail.file.size_bytes)} · 上传于 {formatDate(detail.file.created_at, 'YYYY-MM-DD HH:mm')}
                {detail.parsed ? ` · ${detail.parsed.years_experience} 年经验` : ' · 等待 AI 解析'}
              </p>
            </div>

            {detail.duplicate_of && (
              <div
                style={{
                  background: '#fff7e6',
                  border: '1px solid #ffe7ba',
                  borderRadius: 12,
                  padding: '12px 14px',
                  marginBottom: 16,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  gap: 12,
                }}
              >
                <span style={{ color: '#a16207', fontSize: 13 }}>
                  检测到与简历 #{detail.duplicate_of} 的电话/邮箱相同，疑似同一候选人。
                </span>
                <Button size="small" onClick={() => openDetail({ id: detail.duplicate_of })}>
                  查看另一份
                </Button>
              </div>
            )}

            {detail.parsed ? (
              <>
                <div className="detail-section">
                  <div className="section-label">结构化字段</div>
                  <div className="detail-grid">
                    {[
                      ['姓名', detail.parsed.name],
                      ['性别 / 年龄', `${detail.parsed.gender || '-'} / ${detail.parsed.age ?? '-'}`],
                      ['电话', detail.parsed.phone || '-'],
                      ['邮箱', detail.parsed.email || '-'],
                      ['学历', detail.parsed.education || '-'],
                      ['专业', detail.parsed.major || '-'],
                      ['工作年限', `${detail.parsed.years_experience ?? 0} 年`],
                      ['解析结果 ID', `#${detail.parsed.id}`],
                      ['文件 ID', `#${detail.file.id}`],
                    ].map(([label, value]) => (
                      <div className="detail-cell" key={label}>
                        <label>{label}</label>
                        <strong>{value}</strong>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="detail-section">
                  <div className="section-label">人才画像</div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
                    {detail.profile ? (
                      <>
                        <span className="status-pill completed">已生成</span>
                        <span className="cell-muted">
                          画像 #{detail.profile.id} · {detail.profile.candidate_name} · 可在人才画像页查看
                        </span>
                      </>
                    ) : (
                      <>
                        <span className="status-pill waiting">未生成</span>
                        <span className="cell-muted">
                          解析已完成但画像未落库（多为 AI 超时），可手动补生成
                        </span>
                        <Button size="small" loading={profileGenerating} onClick={generateProfile}>
                          生成画像
                        </Button>
                      </>
                    )}
                  </div>
                </div>

                <div className="detail-section">
                  <div className="section-label">技能</div>
                  {detail.parsed.skills?.length ? (
                    <div className="chip-row">
                      {detail.parsed.skills.map((s) => (
                        <span className="tag-chip skill" key={s}>
                          {s}
                        </span>
                      ))}
                    </div>
                  ) : (
                    <span className="cell-muted">未识别到技能</span>
                  )}
                </div>

                {detail.parsed.strengths && (
                  <div className="detail-section">
                    <div className="section-label">个人优势</div>
                    <div className="text-block" style={{ maxHeight: 120 }}>
                      {detail.parsed.strengths}
                    </div>
                  </div>
                )}

                <div className="detail-section">
                  <div className="section-label">简历原文（节选）</div>
                  <div className="text-block">{detail.parsed.resume_content || '无原文内容'}</div>
                </div>
              </>
            ) : (
              <div className="detail-section">
                <Empty
                  image={Empty.PRESENTED_IMAGE_SIMPLE}
                  description={
                    detail.file.status === 'failed'
                      ? detail.file.error_message || '解析失败，可在队列中重试'
                      : '该简历尚未解析完成，请稍后刷新'
                  }
                />
              </div>
            )}

            <div className="detail-section">
              <div className="section-label">解析日志</div>
              {detail.logs?.length ? (
                <div className="log-list">
                  {detail.logs.map((log) => (
                    <div className={`log-item ${log.status}`} key={log.id}>
                      <span className="log-dot" />
                      <span className="log-msg">{log.message || log.status}</span>
                      {log.duration_ms != null && (
                        <span className="log-time">{log.duration_ms} ms</span>
                      )}
                      <span className="log-time">{formatDate(log.created_at, 'MM-DD HH:mm:ss')}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <span className="cell-muted">暂无日志</span>
              )}
            </div>
          </>
        ) : null}
      </Drawer>
    </>
  )
}
