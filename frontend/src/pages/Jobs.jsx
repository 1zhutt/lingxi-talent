import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  App,
  Button,
  Drawer,
  Empty,
  Form,
  Input,
  InputNumber,
  Popconfirm,
  Select,
  Slider,
  Switch,
} from 'antd'
import {
  DeleteOutlined,
  EditOutlined,
  FileTextOutlined,
  PlusOutlined,
  ReloadOutlined,
  RobotOutlined,
  ThunderboltOutlined,
} from '@ant-design/icons'
import PageHeader from '../components/PageHeader'
import StatusPill from '../components/StatusPill'
import {
  createJob,
  deleteJob,
  fetchJobs,
  generateJobDesc,
  setJobStatus,
  updateJob,
} from '../api'
import { JOB_STATUS } from '../utils/format'

const EDU = ['大专', '本科', '硕士', '博士']
const DIMS = ['技能匹配', '经验深度', '学历背景', '项目质量', '文化匹配', '学习潜力']

const TEMPLATE = {
  hard_conditions: { min_education: '本科', min_years: 5, required_skills: ['Python'] },
  score_rules: [
    { dim: '技能匹配', weight: 40, desc: '必选技能命中占比，加分技能每个 +5' },
    { dim: '经验深度', weight: 30, desc: '年限分档：5-8 年满分，3-5 年 70%' },
    { dim: '学历背景', weight: 15, desc: '博士 100 / 硕士 90 / 本科 80 / 大专 60' },
    { dim: '项目质量', weight: 15, desc: '由 AI 结合岗位补充要求评估' },
  ],
  passing_threshold: 70,
}

const EMPTY_FORM = {
  name: '',
  hard_conditions: { min_education: '本科', min_years: 3, required_skills: [] },
  score_rules: [
    { dim: '技能匹配', weight: 40, desc: '必选技能命中占比' },
    { dim: '经验深度', weight: 30, desc: '按年限分档给分' },
    { dim: '学历背景', weight: 15, desc: '按学历档位给分' },
    { dim: '项目质量', weight: 15, desc: '由 AI 结合补充要求评估' },
  ],
  passing_threshold: 70,
  extra_prompt: '',
}

export default function Jobs() {
  const { message } = App.useApp()
  const navigate = useNavigate()
  const [form] = Form.useForm()

  const [jobs, setJobs] = useState([])
  const [loading, setLoading] = useState(false)
  const [drawerOpen, setDrawerOpen] = useState(false)
  const [editing, setEditing] = useState(null)
  const [saving, setSaving] = useState(false)
  const [jdOpen, setJdOpen] = useState(false)
  const [jdLoading, setJdLoading] = useState(false)
  const [jdResult, setJdResult] = useState(null)
  const [jdJob, setJdJob] = useState(null)

  const loadJobs = async () => {
    setLoading(true)
    try {
      const data = await fetchJobs({ page: 1, page_size: 100 })
      setJobs(data.items || [])
    } catch (e) {
      message.error(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadJobs()
  }, [])

  const openCreate = () => {
    setEditing(null)
    form.resetFields()
    form.setFieldsValue(JSON.parse(JSON.stringify(EMPTY_FORM)))
    setDrawerOpen(true)
  }

  const openEdit = (job) => {
    setEditing(job)
    form.resetFields()
    form.setFieldsValue({
      name: job.name,
      hard_conditions: {
        min_education: job.hard_conditions?.min_education || null,
        min_years: job.hard_conditions?.min_years ?? 0,
        required_skills: job.hard_conditions?.required_skills || [],
      },
      score_rules: job.score_rules?.length
        ? job.score_rules
        : JSON.parse(JSON.stringify(EMPTY_FORM.score_rules)),
      passing_threshold: job.passing_threshold ?? 70,
      extra_prompt: job.extra_prompt || '',
    })
    setDrawerOpen(true)
  }

  const submit = async () => {
    try {
      const values = await form.validateFields()
      const total = (values.score_rules || []).reduce(
        (sum, r) => sum + (Number(r?.weight) || 0),
        0
      )
      if (total !== 100) {
        message.error('评分规则权重合计必须为 100，当前为 ' + total)
        return
      }
      setSaving(true)
      const payload = {
        name: values.name.trim(),
        hard_conditions: {
          min_education: values.hard_conditions?.min_education || null,
          min_years: values.hard_conditions?.min_years || 0,
          required_skills: values.hard_conditions?.required_skills || [],
        },
        score_rules: (values.score_rules || []).map((r) => ({
          dim: r.dim,
          weight: Number(r.weight) || 0,
          desc: r.desc || '',
        })),
        passing_threshold: values.passing_threshold ?? 70,
        extra_prompt: values.extra_prompt || '',
      }
      if (editing) {
        await updateJob(editing.id, payload)
        message.success('岗位条件已更新')
      } else {
        await createJob(payload)
        message.success('岗位已创建')
      }
      setDrawerOpen(false)
      loadJobs()
    } catch (e) {
      if (e?.errorFields) return
      message.error(e.message)
    } finally {
      setSaving(false)
    }
  }

  const toggleStatus = async (job, active) => {
    try {
      await setJobStatus(job.id, active ? 'active' : 'disabled')
      message.success(active ? '岗位已启用' : '岗位已停用')
      loadJobs()
    } catch (e) {
      message.error(e.message)
    }
  }

  const removeJob = async (job) => {
    try {
      await deleteJob(job.id)
      message.success('岗位已删除')
      loadJobs()
    } catch (e) {
      message.error(e.message)
    }
  }

  return (
    <>
      <PageHeader
        eyebrow="03 / 岗位条件"
        title="岗位条件配置"
        subtitle="将招聘要求结构化为硬性条件、评分权重与合格线。权重合计需为 100，保证最终分数落在 0-100 且完全可解释。"
        actions={
          <>
            <Button icon={<ReloadOutlined />} onClick={loadJobs} loading={loading}>
              刷新
            </Button>
            <Button type="primary" icon={<PlusOutlined />} onClick={openCreate}>
              新建岗位
            </Button>
          </>
        }
      />

      {jobs.length ? (
        <div className="job-grid">
          {jobs.map((job) => {
            const hard = job.hard_conditions || {}
            return (
              <div className="job-card" key={job.id}>
                <div className="job-card-top">
                  <div style={{ minWidth: 0 }}>
                    <h3 className="job-name">{job.name}</h3>
                    <p className="job-sub">
                      {hard.min_education ? `${hard.min_education}及以上` : '学历不限'} ·{' '}
                      {hard.min_years ? `${hard.min_years} 年以上` : '年限不限'}
                    </p>
                  </div>
                  <div className="threshold-badge">
                    <b>{job.passing_threshold}</b>
                    <span>合格线</span>
                  </div>
                </div>

                <div className="hard-row">
                  {(hard.required_skills || []).length ? (
                    hard.required_skills.map((s) => (
                      <span className="hard-chip" key={s}>
                        必选 <b>{s}</b>
                      </span>
                    ))
                  ) : (
                    <span className="hard-chip">未设置必选技能</span>
                  )}
                </div>

                <div className="rule-mini">
                  {(job.score_rules || []).map((r) => (
                    <div className="rule-mini-row" key={r.dim}>
                      <em title={r.desc}>{r.dim}</em>
                      <span className="bar">
                        <i style={{ width: `${Math.min(r.weight || 0, 100)}%` }} />
                      </span>
                      <b>{r.weight}%</b>
                    </div>
                  ))}
                </div>

                {job.extra_prompt && (
                  <div className="extra-prompt">AI 补充语境：{job.extra_prompt}</div>
                )}

                <div className="job-foot">
                  <div className="inline-flex" style={{ gap: 10 }}>
                    <StatusPill status={job.status} mapping={JOB_STATUS} />
                    <Switch
                      size="small"
                      checked={job.status === 'active'}
                      onChange={(v) => toggleStatus(job, v)}
                    />
                  </div>
                  <div className="job-actions">
                    <button
                      className="link-btn"
                      onClick={() => navigate(`/matching?job=${job.id}`)}
                    >
                      <ThunderboltOutlined /> 匹配
                    </button>
                    <button
                      className="link-btn"
                      onClick={async () => {
                        setJdJob(job)
                        setJdOpen(true)
                        setJdLoading(true)
                        try {
                          const data = await generateJobDesc(job.id)
                          setJdResult(data)
                        } catch (e) {
                          message.error(e.message)
                        } finally {
                          setJdLoading(false)
                        }
                      }}
                    >
                      <RobotOutlined /> AI 生成 JD
                    </button>
                    <button className="link-btn" onClick={() => openEdit(job)}>
                      <EditOutlined /> 编辑
                    </button>
                    <Popconfirm
                      title="删除该岗位？"
                      description="历史匹配结果会保留"
                      okText="删除"
                      cancelText="取消"
                      onConfirm={() => removeJob(job)}
                    >
                      <button className="link-btn danger">
                        <DeleteOutlined /> 删除
                      </button>
                    </Popconfirm>
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      ) : (
        <div className="panel" style={{ padding: '64px 0' }}>
          <Empty
            image={Empty.PRESENTED_IMAGE_SIMPLE}
            description="还没有岗位条件，创建第一个岗位开始匹配"
          >
            <Button type="primary" icon={<PlusOutlined />} onClick={openCreate}>
              新建岗位
            </Button>
          </Empty>
        </div>
      )}

      <Drawer
        open={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        width={680}
        title={editing ? `编辑岗位 · ${editing.name}` : '新建岗位'}
        forceRender
        extra={
          <div style={{ display: 'flex', gap: 8 }}>
            <Button onClick={() => form.setFieldsValue(JSON.parse(JSON.stringify(TEMPLATE)))}>
              套用模板
            </Button>
            <Button type="primary" loading={saving} onClick={submit}>
              保存岗位
            </Button>
          </div>
        }
      >
        <Form form={form} layout="vertical" requiredMark={false} initialValues={EMPTY_FORM}>
          <Form.Item
            name="name"
            label="岗位名称"
            rules={[{ required: true, whitespace: true, message: '请输入岗位名称' }]}
          >
            <Input placeholder="例如：高级算法工程师" maxLength={60} showCount />
          </Form.Item>

          <div className="form-sublabel">硬性条件</div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
            <Form.Item name={['hard_conditions', 'min_education']} label="最低学历">
              <Select
                allowClear
                placeholder="不限"
                options={EDU.map((e) => ({ value: e, label: `${e}及以上` }))}
              />
            </Form.Item>
            <Form.Item name={['hard_conditions', 'min_years']} label="最低工作年限">
              <InputNumber min={0} max={40} style={{ width: '100%' }} />
            </Form.Item>
          </div>
          <Form.Item
            name={['hard_conditions', 'required_skills']}
            label="必选技能"
            extra="硬性过滤项，未命中任意一项即判为不通过"
          >
            <Select
              mode="tags"
              tokenSeparators={[',', '，']}
              placeholder="输入技能后回车，如 Python、PyTorch"
              options={[]}
            />
          </Form.Item>

          <div className="form-sublabel">评分规则</div>
          <Form.Item
            noStyle
            shouldUpdate={(prev, cur) => prev.score_rules !== cur.score_rules}
          >
            {({ getFieldValue }) => {
              const rules = getFieldValue('score_rules') || []
              const weightTotal = rules.reduce(
                (sum, r) => sum + (Number(r?.weight) || 0),
                0
              )
              return (
                <>
                  <div className={`weight-meter ${weightTotal === 100 ? '' : 'invalid'}`}>
                    <span className="total">{weightTotal}</span>
                    <p>
                      {weightTotal === 100
                        ? '权重合计 100，评分口径成立，可保存'
                        : `权重合计需为 100，当前还差 ${100 - weightTotal} 分`}
                    </p>
                    <span className="tag-chip default">/ 100</span>
                  </div>

                  {rules.map((rule, index) => (
                    <div className="rule-edit-row" key={index}>
                      <Form.Item
                        name={['score_rules', index, 'dim']}
                        rules={[{ required: true, message: '请选择维度' }]}
                        style={{ marginBottom: 0 }}
                      >
                        <Select
                          placeholder="维度"
                          options={DIMS.map((d) => ({
                            value: d,
                            label: `${d}${
                              ['技能匹配', '经验深度', '学历背景'].includes(d)
                                ? ''
                                : ' · AI 评估'
                            }`,
                          }))}
                        />
                      </Form.Item>
                      <Form.Item
                        name={['score_rules', index, 'weight']}
                        rules={[{ required: true, message: '权重' }]}
                        style={{ marginBottom: 0 }}
                      >
                        <InputNumber min={0} max={100} placeholder="权重" />
                      </Form.Item>
                      <Form.Item name={['score_rules', index, 'desc']} style={{ marginBottom: 0 }}>
                        <Input placeholder="评分说明" />
                      </Form.Item>
                      <Button
                        type="text"
                        danger
                        icon={<DeleteOutlined />}
                        onClick={() => {
                          const next = (form.getFieldValue('score_rules') || []).filter(
                            (_, i) => i !== index
                          )
                          form.setFieldValue('score_rules', next)
                        }}
                      />
                    </div>
                  ))}
                  {rules.length === 0 && (
                    <div className="rule-empty">至少保留一条评分规则，权重合计需为 100</div>
                  )}
                  <div style={{ marginBottom: 4 }}>
                    <Button
                      type="dashed"
                      icon={<PlusOutlined />}
                      onClick={() =>
                        form.setFieldValue('score_rules', [
                          ...(form.getFieldValue('score_rules') || []),
                          { dim: '项目质量', weight: 0, desc: '' },
                        ])
                      }
                    >
                      添加评分维度
                    </Button>
                  </div>
                </>
              )
            }}
          </Form.Item>

          <div className="form-sublabel">合格线与补充要求</div>
          <Form.Item
            name="passing_threshold"
            label="合格线"
            tooltip="总分 ≥ 合格线且硬性条件全部命中，才判定为通过"
          >
            <Slider
              min={0}
              max={100}
              marks={{ 60: '宽松', 70: '默认', 80: '严格' }}
              tooltip={{ formatter: (v) => `${v} 分` }}
            />
          </Form.Item>
          <Form.Item
            name="extra_prompt"
            label="补充要求（AI 语境）"
            extra="作为大模型软性评分的附加语境，不影响硬性规则"
          >
            <Input.TextArea
              rows={3}
              maxLength={300}
              showCount
              placeholder="例如：有大规模分布式训练经验者优先；需要能独立对接业务方"
            />
          </Form.Item>
        </Form>
      </Drawer>

      {/* AI JD 生成结果 */}
      <Drawer
        open={jdOpen}
        onClose={() => { setJdOpen(false); setJdResult(null) }}
        width={640}
        title={
          <span>
            <RobotOutlined style={{ marginRight: 6 }} />
            AI 生成 JD · {jdJob?.name || ''}
          </span>
        }
      >
        {jdLoading ? (
          <div style={{ padding: '60px 0', textAlign: 'center', color: '#888' }}>
            AI 正在生成结构化职位描述…
          </div>
        ) : jdResult ? (
          <div className="jd-draft">
            {jdResult.position && (
              <h2 style={{ margin: '0 0 4px', fontSize: 18 }}>{jdResult.position}</h2>
            )}
            {jdResult.department && <div className="cell-muted" style={{ marginBottom: 14 }}>{jdResult.department}</div>}
            {jdResult.overview && (
              <p style={{ marginBottom: 16, fontSize: 13, lineHeight: 1.7 }}>{jdResult.overview}</p>
            )}
            {jdResult.responsibilities?.length > 0 && (
              <div className="jd-section">
                <div className="jd-section-title">岗位职责</div>
                <ul className="jd-list">
                  {jdResult.responsibilities.map((r, i) => <li key={i}>{r}</li>)}
                </ul>
              </div>
            )}
            {jdResult.requirements?.length > 0 && (
              <div className="jd-section">
                <div className="jd-section-title">任职要求</div>
                <ul className="jd-list">
                  {jdResult.requirements.map((r, i) => <li key={i}>{r}</li>)}
                </ul>
              </div>
            )}
            {jdResult.preferred?.length > 0 && (
              <div className="jd-section">
                <div className="jd-section-title">加分项</div>
                <ul className="jd-list">
                  {jdResult.preferred.map((r, i) => <li key={i}>{r}</li>)}
                </ul>
              </div>
            )}
            {jdResult.growth && (
              <div className="jd-section">
                <div className="jd-section-title">团队与成长</div>
                <p style={{ margin: 0, fontSize: 13, lineHeight: 1.7 }}>{jdResult.growth}</p>
              </div>
            )}
          </div>
        ) : null}
      </Drawer>
    </>
  )
}
