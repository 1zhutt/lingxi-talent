import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import {
  App,
  Button,
  Checkbox,
  Divider,
  Drawer,
  Empty,
  Input,
  InputNumber,
  Popconfirm,
  Progress,
  Radio,
  Segmented,
  Select,
  Spin,
  Statistic,
  Switch,
  Tag,
} from 'antd'
import {
  CheckCircleFilled,
  FileTextOutlined,
  FormOutlined,
  ReloadOutlined,
  RiseOutlined,
  SearchOutlined,
  ThunderboltOutlined,
  UserSwitchOutlined,
} from '@ant-design/icons'
import PageHeader from '../components/PageHeader'
import StatCard from '../components/StatCard'
import {
  createAssessment,
  createQuestion,
  deleteQuestion,
  fetchProfileDetail,
  fetchProfiles,
  fetchQuestions,
  submitAssessment,
  updateQuestion,
} from '../api'
import { avatarGradient, initial } from '../utils/format'

const DIMS = ['技术深度', '工程实践', '沟通协作', '学习潜力', '业务理解', '领导力']

export default function Assessment() {
  const { message } = App.useApp()
  const [searchParams] = useSearchParams()

  // ---- 候选人 ----
  const [profiles, setProfiles] = useState({ items: [], total: 0 })
  const [listLoading, setListLoading] = useState(false)
  const [keyword, setKeyword] = useState('')
  const [selected, setSelected] = useState(null)

  // ---- 答题流程 ----
  const [asm, setAsm] = useState(null)
  const [answers, setAnswers] = useState({})
  const [result, setResult] = useState(null)
  const [starting, setStarting] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [perDim, setPerDim] = useState(1)

  // ---- 题库 ----
  const [questionTotal, setQuestionTotal] = useState(0)
  const [bankOpen, setBankOpen] = useState(false)
  const [bankList, setBankList] = useState({ items: [], total: 0 })
  const [bankLoading, setBankLoading] = useState(false)
  const [bankSaving, setBankSaving] = useState(false)
  const [bankForm, setBankForm] = useState({
    id: null, dimension: DIMS[0], question_type: 'choice', content: '',
    options: [], answer: '', is_multi: false, difficulty: 3, tags: [],
  })

  const loadProfiles = useCallback(async (kw) => {
    setListLoading(true)
    try {
      const data = await fetchProfiles({ page: 1, page_size: 100, keyword: kw || undefined })
      setProfiles({ items: data.items || [], total: data.total || 0 })
    } catch (e) {
      message.error(e.message)
    } finally {
      setListLoading(false)
    }
  }, [message])

  const loadQuestionTotal = () =>
    fetchQuestions({ page: 1, page_size: 1 })
      .then((d) => setQuestionTotal(d.total || 0))
      .catch(() => {})

  useEffect(() => {
    loadProfiles('')
    loadQuestionTotal()
  }, [loadProfiles])

  const startAssessment = async (profile, count = perDim) => {
    if (!profile) return
    setStarting(true)
    try {
      const data = await createAssessment(profile.id, { perDimension: count, beta: 0.7 })
      setAsm(data)
      setAnswers({})
      setResult(null)
    } catch (e) {
      message.error(e.message)
    } finally {
      setStarting(false)
    }
  }

  const selectProfile = (p) => {
    setSelected(p)
    setAsm(null)
    setAnswers({})
    setResult(null)
  }

  // 从画像页「发起评测」跳转过来时，自动选中并组卷
  useEffect(() => {
    const pid = Number(searchParams.get('profile'))
    if (!pid) return
    fetchProfileDetail(pid)
      .then((data) => {
        setSelected(data)
        startAssessment(data)
      })
      .catch((e) => message.error(e.message))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const setAnswer = (qid, value) => {
    setAnswers((prev) => ({ ...prev, [qid]: value }))
  }

  const questions = asm?.questions || []
  const answered = questions.filter((q) => {
    const v = answers[q.id]
    return Array.isArray(v) ? v.length > 0 : v != null && v !== ''
  }).length

  const handleSubmit = async () => {
    if (!asm) return
    const unanswered = questions.filter(
      (q) => q.question_type === 'choice' && answers[q.id] == null
    )
    if (unanswered.length) {
      message.warning(`还有 ${unanswered.length} 道选择题未作答`)
      return
    }
    setSubmitting(true)
    try {
      const data = await submitAssessment(asm.id, answers)
      setResult(data)
      message.success(`测评完成，综合得分 ${data.total_score}`)
      loadProfiles(keyword)
    } catch (e) {
      message.error(e.message)
    } finally {
      setSubmitting(false)
    }
  }

  // ---- 题库管理 ----
  const loadBank = async () => {
    setBankLoading(true)
    try {
      const data = await fetchQuestions({ page: 1, page_size: 50 })
      setBankList({ items: data.items || [], total: data.total || 0 })
      setQuestionTotal(data.total || 0)
    } catch (e) {
      message.error(e.message)
    } finally {
      setBankLoading(false)
    }
  }

  const resetBankForm = () => {
    setBankForm({
      id: null, dimension: DIMS[0], question_type: 'choice', content: '',
      options: [], answer: '', is_multi: false, difficulty: 3, tags: [],
    })
  }

  const submitBankQuestion = async () => {
    const f = bankForm
    if (!f.content.trim()) {
      message.warning('请输入题干')
      return
    }
    if (f.question_type === 'choice' && (!f.options || f.options.length < 2)) {
      message.warning('选择题至少需要 2 个选项')
      return
    }
    setBankSaving(true)
    try {
      const payload = {
        dimension: f.dimension,
        question_type: f.question_type,
        content: f.content.trim(),
        options: f.question_type === 'choice' ? f.options : null,
        answer: f.answer,
        is_multi: f.question_type === 'choice' ? !!f.is_multi : false,
        difficulty: f.difficulty,
        tags: f.tags,
      }
      if (f.id) {
        await updateQuestion(f.id, payload)
        message.success('题目已更新')
      } else {
        await createQuestion(payload)
        message.success('题目已创建')
      }
      resetBankForm()
      await loadBank()
    } catch (e) {
      message.error(e.message)
    } finally {
      setBankSaving(false)
    }
  }

  const editBankQuestion = (q) => {
    setBankForm({
      id: q.id,
      dimension: q.dimension,
      question_type: q.question_type,
      content: q.content,
      options: q.options || [],
      answer: q.answer ?? '',
      is_multi: !!q.is_multi,
      difficulty: q.difficulty || 3,
      tags: q.tags || [],
    })
  }

  const deleteBankQuestion = async (q) => {
    try {
      await deleteQuestion(q.id)
      message.success('题目已停用')
      await loadBank()
    } catch (e) {
      message.error(e.message)
    }
  }

  const evaluated = profiles.items.filter((p) => p.assessment_score != null)
  const avgScore = evaluated.length
    ? Math.round(evaluated.reduce((s, p) => s + Number(p.assessment_score || 0), 0) / evaluated.length)
    : 0

  return (
    <>
      <PageHeader
        eyebrow="06 / 智能评测"
        title="候选人智能评测"
        subtitle="按六维能力自动组卷：选择题即时判分、主观题规则/AI 阅卷，测评结果按权重合成进人才画像的能力指数。"
        actions={
          <>
            <Button
              icon={<FileTextOutlined />}
              onClick={() => {
                setBankOpen(true)
                loadBank()
              }}
            >
              题库管理
            </Button>
            <Button icon={<ReloadOutlined />} loading={listLoading} onClick={() => loadProfiles(keyword)}>
              刷新
            </Button>
          </>
        }
      />

      <div className="metric-grid">
        <StatCard
          label="题库题量"
          value={questionTotal}
          suffix="题"
          foot="六维能力题库"
          icon={<FileTextOutlined />}
        />
        <StatCard
          label="已完成评测"
          value={evaluated.length}
          suffix="人"
          foot={`已加载 ${profiles.items.length} 位候选人`}
          icon={<CheckCircleFilled />}
          tone="ok"
        />
        <StatCard
          label="平均测评"
          value={avgScore}
          suffix="分"
          foot="已完成评测候选人平均分"
          icon={<RiseOutlined />}
          tone="warn"
        />
        <StatCard
          label="待评测"
          value={profiles.items.length - evaluated.length}
          suffix="人"
          foot="尚未生成测评记录"
          icon={<UserSwitchOutlined />}
        />
      </div>

      <div className="assessment-layout">
        <div className="panel assessment-candidates">
          <div className="panel-head">
            <div>
              <h3 className="panel-title">候选人</h3>
              <p className="panel-sub">选择一位候选人开始答题</p>
            </div>
            <span className="cell-muted">{profiles.total} 人</span>
          </div>
          <div className="assessment-search">
            <Input.Search
              allowClear
              size="small"
              prefix={<SearchOutlined />}
              placeholder="按姓名筛选"
              enterButton={false}
              onSearch={(v) => {
                setKeyword(v.trim())
                loadProfiles(v.trim())
              }}
            />
          </div>
          <Spin spinning={listLoading}>
            <div className="candidate-list">
              {profiles.items.length ? (
                profiles.items.map((p) => (
                  <button
                    key={p.id}
                    type="button"
                    className={`candidate-item${selected?.id === p.id ? ' is-on' : ''}`}
                    onClick={() => selectProfile(p)}
                  >
                    <div
                      className="profile-avatar"
                      style={{ background: avatarGradient(p.candidate_name), width: 32, height: 32, borderRadius: 9, fontSize: 12 }}
                    >
                      {initial(p.candidate_name)}
                    </div>
                    <div className="candidate-copy">
                      <strong>{p.candidate_name}</strong>
                      <span>{p.profile_title || '画像生成中'}</span>
                    </div>
                    <span className={`candidate-score${p.assessment_score != null ? ' done' : ''}`}>
                      {p.assessment_score != null ? `已测 ${p.assessment_score}` : '未测'}
                    </span>
                  </button>
                ))
              ) : (
                <Empty
                  image={Empty.PRESENTED_IMAGE_SIMPLE}
                  description={keyword ? '没有匹配的候选人' : '还没有人才画像'}
                />
              )}
            </div>
          </Spin>
        </div>

        <div className="panel assessment-workbench">
          {!selected ? (
            <div className="assessment-placeholder">
              <Empty
                image={Empty.PRESENTED_IMAGE_SIMPLE}
                description="从左侧选择一位候选人，开始六维能力评测"
              />
            </div>
          ) : result ? (
            <>
              <div className="asm-result-head">
                <div>
                  <div className="section-label" style={{ margin: 0 }}>测评完成</div>
                  <h3>{selected.candidate_name}</h3>
                  <p className="cell-muted" style={{ margin: 0, fontSize: 12 }}>
                    {selected.profile_title || '—'}
                  </p>
                </div>
                <Statistic
                  title="综合得分"
                  value={result.total_score}
                  suffix="/ 100"
                  valueStyle={{ color: '#1677ff', fontSize: 34, fontWeight: 700 }}
                />
              </div>
              <div className="asm-result-dims">
                {DIMS.map((d) => {
                  const val = Number(result.dimension_scores?.[d] ?? 0)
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
              <div className="extra-prompt" style={{ marginTop: 16 }}>
                测评分已按 beta = {asm?.beta ?? 0.7} 合成进能力指数，可回到人才画像查看合成后的结果。
              </div>
              <div className="asm-submitbar">
                <Button onClick={() => { setAsm(null); setResult(null) }}>返回候选人</Button>
                <Button
                  type="primary"
                  icon={<FormOutlined />}
                  loading={starting}
                  onClick={() => startAssessment(selected)}
                >
                  再测一次
                </Button>
              </div>
            </>
          ) : asm ? (
            <>
              <div className="asm-head">
                <div className="asm-head-who">
                  <div
                    className="profile-avatar"
                    style={{ background: avatarGradient(selected.candidate_name), width: 36, height: 36, borderRadius: 10, fontSize: 13 }}
                  >
                    {initial(selected.candidate_name)}
                  </div>
                  <div>
                    <strong>{selected.candidate_name}</strong>
                    <span>{selected.profile_title || '—'}</span>
                  </div>
                </div>
                <div className="asm-progress">
                  <span>
                    已答 <b>{answered}</b> / {questions.length}
                  </span>
                  <Progress
                    percent={questions.length ? Math.round((answered / questions.length) * 100) : 0}
                    showInfo={false}
                    size="small"
                  />
                </div>
              </div>

              {questions.length ? (
                <div className="asm-questions">
                  {questions.map((q, idx) => (
                    <div key={q.id} className="asm-question">
                      <div className="asm-question-head">
                        <Tag color="blue">{q.dimension}</Tag>
                        <Tag>{q.question_type === 'choice' ? (q.is_multi ? '多选' : '单选') : '主观题'}</Tag>
                        <span className="cell-muted" style={{ fontSize: 12 }}>难度 {q.difficulty || 3}</span>
                      </div>
                      <div className="asm-question-title">
                        {idx + 1}. {q.content}
                      </div>
                      {q.question_type === 'choice' ? (
                        q.is_multi ? (
                          <Checkbox.Group
                            value={answers[q.id] || []}
                            onChange={(v) => setAnswer(q.id, v)}
                            style={{ display: 'grid', gap: 8 }}
                          >
                            {(q.options || []).map((o) => (
                              <Checkbox key={o.key} value={o.key}>
                                <b>{o.key}.</b> {o.text}
                              </Checkbox>
                            ))}
                          </Checkbox.Group>
                        ) : (
                          <Radio.Group
                            value={answers[q.id]}
                            onChange={(e) => setAnswer(q.id, e.target.value)}
                            style={{ display: 'grid', gap: 8 }}
                          >
                            {(q.options || []).map((o) => (
                              <Radio key={o.key} value={o.key}>
                                <b>{o.key}.</b> {o.text}
                              </Radio>
                            ))}
                          </Radio.Group>
                        )
                      ) : (
                        <Input.TextArea
                          rows={4}
                          placeholder="请作答…"
                          value={answers[q.id] || ''}
                          onChange={(e) => setAnswer(q.id, e.target.value)}
                        />
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <div style={{ padding: '48px 0' }}>
                  <Empty
                    image={Empty.PRESENTED_IMAGE_SIMPLE}
                    description="题库暂无可用题目，请先在题库管理中添加"
                  >
                    <Button onClick={() => { setBankOpen(true); loadBank() }}>去添加题目</Button>
                  </Empty>
                </div>
              )}

              <div className="asm-submitbar">
                <Button onClick={() => setAsm(null)}>取消</Button>
                <Button
                  type="primary"
                  loading={submitting}
                  onClick={handleSubmit}
                  disabled={!questions.length}
                >
                  提交评测
                </Button>
              </div>
            </>
          ) : (
            <div className="asm-intro">
              <div className="asm-intro-head">
                <div
                  className="profile-avatar"
                  style={{ background: avatarGradient(selected.candidate_name), width: 48, height: 48, borderRadius: 13, fontSize: 17 }}
                >
                  {initial(selected.candidate_name)}
                </div>
                <div>
                  <h3>{selected.candidate_name}</h3>
                  <p>{selected.profile_title || '—'}</p>
                </div>
              </div>
              <div className="asm-facts">
                <div>
                  <label>综合能力指数</label>
                  <b>{selected.ability_index ?? '—'}</b>
                </div>
                <div>
                  <label>最近测评</label>
                  <b>{selected.assessment_score ?? '—'}</b>
                </div>
                <div>
                  <label>关联解析</label>
                  <b>#{selected.parsed_resume_id}</b>
                </div>
              </div>
              <div className="asm-config">
                <span>每个维度抽题数</span>
                <Segmented
                  value={perDim}
                  onChange={setPerDim}
                  options={[1, 2, 3].map((n) => ({ label: `${n} 题/维`, value: n }))}
                />
              </div>
              <div className="extra-prompt">
                <ThunderboltOutlined /> 共 6 个维度，按所选数量自动组卷；选择题即时判分，主观题由规则兜底或 AI 阅卷。
              </div>
              <Button
                type="primary"
                size="large"
                icon={<FormOutlined />}
                loading={starting}
                onClick={() => startAssessment(selected)}
              >
                开始答题
              </Button>
            </div>
          )}
        </div>
      </div>

      <Drawer
        open={bankOpen}
        onClose={() => setBankOpen(false)}
        width={680}
        title="题库管理"
        extra={
          <Button type="primary" size="small" loading={bankSaving} onClick={submitBankQuestion}>
            {bankForm.id ? '保存修改' : '新增题目'}
          </Button>
        }
      >
        <div className="panel" style={{ padding: '14px 16px', marginBottom: 16 }}>
          <div className="section-label" style={{ marginTop: 0 }}>
            {bankForm.id ? `编辑题目 #${bankForm.id}` : '新增题目'}
          </div>
          <div style={{ display: 'grid', gap: 10 }}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 10 }}>
              <Select
                value={bankForm.dimension}
                onChange={(v) => setBankForm({ ...bankForm, dimension: v })}
                options={DIMS.map((d) => ({ label: d, value: d }))}
              />
              <Select
                value={bankForm.question_type}
                onChange={(v) => setBankForm({ ...bankForm, question_type: v, is_multi: false, options: [], answer: '' })}
                options={[
                  { label: '选择题', value: 'choice' },
                  { label: '主观题', value: 'subjective' },
                ]}
              />
              <InputNumber
                min={1}
                max={5}
                value={bankForm.difficulty}
                onChange={(v) => setBankForm({ ...bankForm, difficulty: v || 3 })}
                addonBefore="难度"
                style={{ width: '100%' }}
              />
            </div>
            <Input.TextArea
              rows={2}
              placeholder="题干内容"
              value={bankForm.content}
              onChange={(e) => setBankForm({ ...bankForm, content: e.target.value })}
            />
            {bankForm.question_type === 'choice' ? (
              <>
                <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                  <span className="cell-muted" style={{ fontSize: 12 }}>
                    选项（每行一个：格式 <code>键.文本</code>，如 <code>A.哈希表</code>）
                  </span>
                  <Button
                    size="small"
                    type="link"
                    style={{ padding: 0, height: 'auto' }}
                    onClick={() => {
                      const opts = bankForm.options || []
                      const nextKey = String.fromCharCode(65 + opts.length)
                      setBankForm({ ...bankForm, options: [...opts, { key: nextKey, text: '' }] })
                    }}
                  >
                    + 添加选项
                  </Button>
                  <Switch
                    size="small"
                    checked={!!bankForm.is_multi}
                    onChange={(v) => setBankForm({ ...bankForm, is_multi: v, answer: v ? [] : '' })}
                    checkedChildren="多选"
                    unCheckedChildren="单选"
                  />
                </div>
                {(bankForm.options || []).map((o, i) => (
                  <div key={i} style={{ display: 'flex', gap: 8 }}>
                    <Input
                      style={{ width: 48 }}
                      value={o.key}
                      onChange={(e) => {
                        const opts = [...bankForm.options]
                        opts[i] = { ...opts[i], key: e.target.value }
                        setBankForm({ ...bankForm, options: opts })
                      }}
                    />
                    <Input
                      placeholder="选项文本"
                      value={o.text}
                      onChange={(e) => {
                        const opts = [...bankForm.options]
                        opts[i] = { ...opts[i], text: e.target.value }
                        setBankForm({ ...bankForm, options: opts })
                      }}
                    />
                    <Button
                      size="small"
                      danger
                      onClick={() => {
                        const opts = bankForm.options.filter((_, j) => j !== i)
                        setBankForm({ ...bankForm, options: opts })
                      }}
                    >
                      删
                    </Button>
                  </div>
                ))}
                <Input
                  placeholder={bankForm.is_multi ? '正确答案（多个键用逗号分隔，如 A,C）' : '正确答案键，如 B'}
                  value={Array.isArray(bankForm.answer) ? bankForm.answer.join(',') : bankForm.answer}
                  onChange={(e) => {
                    const v = e.target.value
                    setBankForm({
                      ...bankForm,
                      answer: bankForm.is_multi ? v.split(',').map((s) => s.trim()).filter(Boolean) : v,
                    })
                  }}
                />
              </>
            ) : (
              <Input.TextArea
                rows={2}
                placeholder="参考答案关键词（用逗号分隔，用于规则兜底阅卷，如：监控,日志,链路追踪）"
                value={bankForm.answer}
                onChange={(e) => setBankForm({ ...bankForm, answer: e.target.value })}
              />
            )}
            {bankForm.id && (
              <Button size="small" onClick={resetBankForm}>取消编辑</Button>
            )}
          </div>
        </div>

        <Divider style={{ margin: '8px 0 14px' }} />
        <div className="section-label">共 {bankList.total} 题</div>
        <Spin spinning={bankLoading}>
          {bankList.items.length ? (
            <div style={{ display: 'grid', gap: 10 }}>
              {bankList.items.map((q) => (
                <div
                  key={q.id}
                  style={{ padding: '10px 12px', border: '1px solid var(--line)', borderRadius: 8 }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
                    <Tag color="blue">{q.dimension}</Tag>
                    <Tag>{q.question_type === 'choice' ? (q.is_multi ? '多选' : '单选') : '主观题'}</Tag>
                    <span className="cell-muted" style={{ fontSize: 12 }}>难度 {q.difficulty}</span>
                    <span style={{ marginLeft: 'auto' }}>
                      <button className="link-btn" type="button" onClick={() => editBankQuestion(q)}>
                        编辑
                      </button>
                      <Popconfirm title="停用该题目？" onConfirm={() => deleteBankQuestion(q)} okText="停用" cancelText="取消">
                        <button className="link-btn" type="button" style={{ color: 'var(--danger, #ff4d4f)' }}>
                          停用
                        </button>
                      </Popconfirm>
                    </span>
                  </div>
                  <div style={{ fontSize: 13, lineHeight: 1.6 }}>{q.content}</div>
                </div>
              ))}
            </div>
          ) : (
            <div style={{ padding: '32px 0' }}>
              <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="题库为空" />
            </div>
          )}
        </Spin>
      </Drawer>
    </>
  )
}
