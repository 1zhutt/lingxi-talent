import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { App, Button, Drawer, Empty, Input, Pagination, Select, Spin, Switch, Tooltip } from 'antd'
import {
  ArrowRightOutlined,
  ReloadOutlined,
  SearchOutlined,
  SettingOutlined,
  ThunderboltOutlined,
} from '@ant-design/icons'
import PageHeader from '../components/PageHeader'
import RadarChart from '../components/RadarChart'
import InterpretPanel from '../components/InterpretPanel'
import {
  createTag,
  fetchProfileDetail,
  fetchProfiles,
  fetchTags,
  interpretProfiles,
  regenerateProfile,
  searchProfiles,
  setTagStatus,
  updateTag,
} from '../api'
import { avatarGradient, initial } from '../utils/format'

const DIMS = ['技术深度', '工程实践', '沟通协作', '学习潜力', '业务理解', '领导力']

const SUGGESTIONS = [
  '懂大模型微调、有金融背景的候选人',
  '5 年以上后端经验的工程师',
  '有团队管理经验的技术负责人',
  '熟悉数据治理与指标体系的人才',
]

export default function Profiles() {
  const { message } = App.useApp()
  const navigate = useNavigate()

  const [tags, setTags] = useState([])
  const [tagIds, setTagIds] = useState([])
  const [tagManageOpen, setTagManageOpen] = useState(false)
  const [tagForm, setTagForm] = useState({ id: null, name: '', category: '', description: '' })
  const [tagSaving, setTagSaving] = useState(false)
  const [keyword, setKeyword] = useState('')
  const [keywordInput, setKeywordInput] = useState('')
  const [page, setPage] = useState(1)
  const [pageSize] = useState(12)
  const [list, setList] = useState({ items: [], total: 0 })
  const [loading, setLoading] = useState(false)

  const [query, setQuery] = useState('')
  const [searching, setSearching] = useState(false)
  const [results, setResults] = useState(null)

  const [detail, setDetail] = useState(null)
  const [detailOpen, setDetailOpen] = useState(false)
  const [detailLoading, setDetailLoading] = useState(false)
  const [regenerating, setRegenerating] = useState(false)

  // ---- AI 雷达解读 ----
  const [interp, setInterp] = useState(null)
  const [interpLoading, setInterpLoading] = useState(false)

  // 请求序号：连续切换标签时可能有多个请求在途，只采纳最后一次请求的结果
  const listSeq = useRef(0)
  // 当前打开详情对应的画像 id，用于生成完成后判断用户是否已切换
  const detailIdRef = useRef(null)

  const tagMap = useMemo(() => {
    const map = {}
    tags.forEach((t) => {
      map[t.id] = t
    })
    return map
  }, [tags])

  const loadList = useCallback(async () => {
    const seq = (listSeq.current += 1)
    setLoading(true)
    try {
      const data = await fetchProfiles({
        page,
        page_size: pageSize,
        tag_ids: tagIds.length ? tagIds.join(',') : undefined,
        keyword: keyword || undefined,
      })
      // 已有更新的请求发出，丢弃这次过期结果，避免旧结果覆盖新筛选
      if (seq !== listSeq.current) return
      setList({ items: data.items || [], total: data.total || 0 })
    } catch (e) {
      if (seq === listSeq.current) message.error(e.message)
    } finally {
      if (seq === listSeq.current) setLoading(false)
    }
  }, [page, pageSize, tagIds, keyword, message])

  useEffect(() => {
    loadList()
  }, [loadList])

  // 标签库：多选筛选需要完整标签（含停用项在管理抽屉里单独展示）
  const loadTags = () =>
    fetchTags()
      .then((d) => setTags(d.items || []))
      .catch(() => {})

  useEffect(() => {
    loadTags()
  }, [])

  const openDetail = async (id) => {
    detailIdRef.current = id
    setDetailOpen(true)
    setDetail(null)
    setDetailLoading(true)
    setInterp(null)
    setInterpLoading(false)
    try {
      const data = await fetchProfileDetail(id)
      if (detailIdRef.current !== id) return
      setDetail(data)
    } catch (e) {
      if (detailIdRef.current === id) message.error(e.message)
    } finally {
      if (detailIdRef.current === id) setDetailLoading(false)
    }
  }

  const handleInterpret = async () => {
    if (!detail) return
    setInterpLoading(true)
    try {
      const data = await interpretProfiles([detail.id])
      setInterp(data)
    } catch (e) {
      message.error(e.message)
    } finally {
      setInterpLoading(false)
    }
  }

  const runSearch = async (text) => {
    const q = (text ?? query).trim()
    if (!q) {
      message.warning('请输入自然语言描述')
      return
    }
    if (text) setQuery(text)
    setSearching(true)
    try {
      const data = await searchProfiles(q, 8)
      setResults(data || [])
    } catch (e) {
      message.error(e.message)
    } finally {
      setSearching(false)
    }
  }

  const handleRegenerate = async () => {
    if (!detail) return
    const id = detail.id
    setRegenerating(true)
    try {
      await regenerateProfile(id)
      message.success('画像已重新生成')
      const fresh = await fetchProfileDetail(id)
      // 生成期间用户可能已切换到别的画像，避免把旧画像写回当前详情
      if (detailIdRef.current === id) setDetail(fresh)
      loadList()
    } catch (e) {
      message.error(e.message)
    } finally {
      setRegenerating(false)
    }
  }

  // 多选标签：命中任一标签即保留（与后端 OR 语义一致）
  const toggleTag = (id) => {
    setTagIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]))
    setPage(1)
  }

  const submitTag = async () => {
    const name = tagForm.name.trim()
    if (!name) {
      message.warning('请输入标签名')
      return
    }
    setTagSaving(true)
    try {
      const payload = {
        name,
        category: tagForm.category.trim(),
        description: tagForm.description.trim(),
      }
      if (tagForm.id) {
        await updateTag(tagForm.id, payload)
        message.success('标签已更新')
      } else {
        await createTag(payload)
        message.success('标签已创建')
      }
      setTagForm({ id: null, name: '', category: '', description: '' })
      await loadTags()
      loadList()
    } catch (e) {
      message.error(e.message)
    } finally {
      setTagSaving(false)
    }
  }

  const toggleTagStatus = async (tag, active) => {
    try {
      await setTagStatus(tag.id, active ? 'active' : 'disabled')
      if (!active && tagIds.includes(tag.id)) {
        // 停用后该标签会从筛选条消失，必须同步移出已选条件，
        // 否则会残留一个"看不见但仍在生效"的筛选
        setTagIds((prev) => prev.filter((x) => x !== tag.id))
        setPage(1)
      }
      message.success(active ? '标签已启用' : '标签已停用')
      loadTags()
    } catch (e) {
      message.error(e.message)
    }
  }

  const filtersOn = tagIds.length || keyword

  return (
    <>
      <PageHeader
        eyebrow="02 / 人才档案"
        title="人才画像档案"
        subtitle="每位候选人都有标签、六维能力雷达与优劣势评估；标签支持多选筛选，也可用自然语言检索最贴近的人才。"
        actions={
          <>
            <Button icon={<SettingOutlined />} onClick={() => setTagManageOpen(true)}>
              标签管理
            </Button>
            <Button icon={<ReloadOutlined />} onClick={() => { loadList(); setResults(null) }}>
              刷新
            </Button>
          </>
        }
      />

      <div className="search-hero">
        <div className="search-hero-head">
          <div>
            <h2>用自然语言找人才</h2>
            <p>输入岗位诉求或能力描述，系统按语义相似度检索人才库，不做硬凑匹配。</p>
          </div>
          <span className="hero-index">02</span>
        </div>
        <div className="search-row">
          <Input
            size="large"
            allowClear
            prefix={<SearchOutlined />}
            placeholder="例如：懂大模型微调、有金融项目经验，能独立推进算法落地"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onPressEnter={() => runSearch()}
          />
          <Button
            type="primary"
            size="large"
            loading={searching}
            icon={<ThunderboltOutlined />}
            onClick={() => runSearch()}
          >
            语义检索
          </Button>
        </div>
        <div className="suggest-row">
          {SUGGESTIONS.map((s) => (
            <button className="suggest-chip" key={s} onClick={() => runSearch(s)} type="button">
              {s}
            </button>
          ))}
        </div>

        {results !== null && (
          <div className="search-result-list">
            {results.length ? (
              results.map((r) => (
                <div className="search-result" key={r.profile_id} onClick={() => openDetail(r.profile_id)}>
                  <span className="sim">{r.similarity?.toFixed(2)}</span>
                  <div className="who">
                    <strong>
                      {r.candidate_name}
                      <span style={{ fontWeight: 400, color: 'rgba(255,255,255,.42)', marginLeft: 8 }}>
                        {r.profile_title}
                      </span>
                    </strong>
                    <span>{r.hit_reason || '画像摘要暂无'}</span>
                  </div>
                  <ArrowRightOutlined className="arrow" />
                </div>
              ))
            ) : (
              <div className="search-empty">
                没有找到相似度足够的人才，试试更具体的技术栈、行业或项目描述。
              </div>
            )}
          </div>
        )}
      </div>

      <div className="panel" style={{ padding: '18px 22px', marginBottom: 16 }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 16, marginBottom: 13 }}>
          <div className="section-label" style={{ margin: 0, flex: 1 }}>
            标签筛选{tagIds.length ? ` · 已选 ${tagIds.length} 个（任一命中）` : ''} · {list.total} 位人才
          </div>
          <Input.Search
            allowClear
            size="small"
            placeholder="按姓名搜索"
            style={{ width: 210 }}
            value={keywordInput}
            onChange={(e) => setKeywordInput(e.target.value)}
            onSearch={(v) => {
              setKeyword(v.trim())
              setPage(1)
            }}
          />
        </div>
        <div className="tag-filter" style={{ marginBottom: 0 }}>
          <button
            className={`tag-chip ${!tagIds.length ? 'is-on' : ''}`}
            onClick={() => { setTagIds([]); setPage(1) }}
            type="button"
          >
            全部标签
          </button>
          {tags.filter((t) => t.status === 'active').map((t) => (
            <button
              key={t.id}
              type="button"
              className={`tag-chip ${tagIds.includes(t.id) ? 'is-on' : ''}`}
              onClick={() => toggleTag(t.id)}
            >
              {t.name}
            </button>
          ))}
          {!tags.length && <span className="cell-muted">标签库为空</span>}
        </div>
      </div>

      <Spin spinning={loading}>
        {list.items.length ? (
          <div className="profile-grid">
            {list.items.map((p) => (
              <div className="profile-card" key={p.id} onClick={() => openDetail(p.id)}>
                <div className="profile-top">
                  <div
                    className="profile-avatar"
                    style={{ background: avatarGradient(p.candidate_name) }}
                  >
                    {initial(p.candidate_name)}
                  </div>
                  <div className="profile-id">
                    <strong>{p.candidate_name}</strong>
                    <span>
                      {p.profile_title || '画像生成中'}
                      {p.scored_by && (
                        <em
                          className={`score-badge ${p.scored_by}`}
                          title={
                            p.scored_by === 'ai'
                              ? 'AI 评分：按提示词中的六维锚点口径'
                              : '规则降级评分：按技能数/年限公式计算'
                          }
                        >
                          {p.scored_by === 'ai' ? 'AI 评分' : '规则评分'}
                        </em>
                      )}
                    </span>
                  </div>
                  <span
                    className={`embed-dot ${p.has_embedding ? 'on' : ''}`}
                    title={p.has_embedding ? '已写入向量，可参与语义检索' : '暂无向量，暂不参与语义检索'}
                  />
                </div>
                <div className="profile-summary">{p.summary || '暂无综合评语'}</div>
                <div className="profile-foot">
                  <div className="tags">
                    {(p.tag_ids || []).slice(0, 3).map((id) => (
                      <span className="mini-tag" key={id}>
                        {tagMap[id]?.name || `#${id}`}
                      </span>
                    ))}
                    {(p.tag_ids || []).length > 3 && (
                      <span className="mini-tag">+{p.tag_ids.length - 3}</span>
                    )}
                  </div>
                  <div className="profile-actions">
                    <button
                      className="link-btn"
                      onClick={(e) => {
                        e.stopPropagation()
                        navigate(`/archive/${p.id}`)
                      }}
                    >
                      360° 档案
                    </button>
                    <button
                      className="link-btn"
                      onClick={(e) => {
                        e.stopPropagation()
                        navigate(`/assessment?profile=${p.id}`)
                      }}
                    >
                      发起评测
                    </button>
                    <span className="open-hint">
                      查看画像 <ArrowRightOutlined />
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="panel" style={{ padding: '56px 0' }}>
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              description={
                filtersOn ? '当前筛选条件下没有画像，试试切换标签或清空关键词' : '还没有人才画像，先上传并解析简历'
              }
            />
          </div>
        )}
      </Spin>

      {list.total > pageSize && (
        <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 18 }}>
          <Pagination
            current={page}
            pageSize={pageSize}
            total={list.total}
            showSizeChanger={false}
            showTotal={(t) => `共 ${t} 位人才`}
            onChange={(p) => setPage(p)}
          />
        </div>
      )}

      <Drawer
        open={detailOpen}
        onClose={() => {
          setDetailOpen(false)
          detailIdRef.current = null
        }}
        width={760}
        title="人才画像详情"
        extra={
          <Button
            size="small"
            icon={<ReloadOutlined />}
            loading={regenerating}
            onClick={handleRegenerate}
          >
            重新生成画像
          </Button>
        }
      >
        {detailLoading ? (
          <div style={{ padding: '48px 0' }}>
            <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="正在加载画像…" />
          </div>
        ) : detail ? (
          <>
            <div className="detail-hero">
              <div style={{ display: 'flex', alignItems: 'center', gap: 13 }}>
                <div className="profile-avatar" style={{ background: avatarGradient(detail.candidate_name), width: 46, height: 46 }}>
                  {initial(detail.candidate_name)}
                </div>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <h3 style={{ fontSize: 21 }}>{detail.candidate_name}</h3>
                  <p style={{ margin: '6px 0 0' }}>{detail.profile_title || '—'}</p>
                </div>
                {/* 与卡片保持一致：没有评分来源日志时不做臆测，不显示徽标 */}
                {detail.scored_by && (
                  <span className={`score-badge ${detail.scored_by}`}>
                    {detail.scored_by === 'ai' ? 'AI 评分' : '规则评分'}
                  </span>
                )}
                <span className="tag-chip default">画像 #{detail.id}</span>
                {detail.resume_id && (
                  <Button
                    size="small"
                    type="link"
                    style={{ padding: 0, height: 'auto' }}
                    onClick={() => navigate(`/resumes?resume=${detail.resume_id}`)}
                  >
                    查看关联简历 →
                  </Button>
                )}
              </div>
              <div className="hero-tags">
                {(detail.tags || []).map((t) => (
                  <span className={`tag-chip ${t.category === '技能类' ? 'skill' : ''}`} key={t.id}>
                    {t.name}
                  </span>
                ))}
              </div>
            </div>

            <div className="detail-section" style={{ marginTop: 0 }}>
              <div className="section-label" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                能力雷达
                <Tooltip
                  title={
                    detail.scored_by === 'ai'
                      ? 'AI 评分口径：六维各 0-100，按权重 技术30% / 工程25% / 业务20% / 沟通10% / 学习10% / 领导5% 体现重要度；含 0-30 入门、40-60 熟练、70-85 资深、90-100 专家的锚点，证据不足取 50-60。'
                      : detail.scored_by === 'rule'
                        ? '规则降级口径：技术=30+技能×8+年限×3（上限100），工程=20+年限×8，业务=30+年限×5，学习=100-年限×3（下限40），沟通固定60，领导=30+年限×4。'
                        : '暂无评分来源记录，无法确认该画像由 AI 还是规则评分生成。'
                  }
                >
                  <span className="cell-muted" style={{ cursor: 'help', fontSize: 11 }}>评分口径</span>
                </Tooltip>
                <span className="cell-muted" style={{ marginLeft: 'auto', fontSize: 11 }}>
                  综合能力指数{' '}
                  <b style={{ color: 'var(--ink)', fontSize: 13 }}>
                    {detail.ability_index ?? '—'}
                  </b>
                </span>
              </div>
              <div className="radar-wrap">
                <RadarChart abilities={detail.abilities || {}} />
                <div className="ability-list">
                  {DIMS.map((d) => {
                    const val = Number(detail.abilities?.[d] ?? 0)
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
              </div>
            </div>

            <div className="detail-section">
              <InterpretPanel
                data={interp}
                loading={interpLoading}
                onGenerate={handleInterpret}
                title="AI 能力解读"
                tip="点击「生成解读」，由模型结合六维分数与背景，给出优势、短板和面试追问方向。"
              />
            </div>

            <div className="detail-section">
              <div className="section-label">综合评语</div>
              <div className="text-block" style={{ maxHeight: 150 }}>
                {detail.summary || '暂无'}
              </div>
            </div>

            {detail.assessment_score != null && (
              <div className="detail-section">
                <div className="section-label" style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  智能评测
                  <Tooltip
                    title={`能力指数已合成：最终 = ${detail.assessment_beta ?? 0.7} × 画像分 + ${(1 - (detail.assessment_beta ?? 0.7)).toFixed(2)} × 测评分`}
                  >
                    <span className="cell-muted" style={{ cursor: 'help', fontSize: 11 }}>合成口径</span>
                  </Tooltip>
                  <span className="cell-muted" style={{ marginLeft: 'auto', fontSize: 11 }}>
                    测评综合分{' '}
                    <b style={{ color: 'var(--ink)', fontSize: 13 }}>{detail.assessment_score}</b>
                    {detail.last_assessment_at && (
                      <span style={{ marginLeft: 8 }}>
                        {new Date(detail.last_assessment_at).toLocaleString('zh-CN', { hour12: false })}
                      </span>
                    )}
                  </span>
                </div>
                <div className="ability-list">
                  {DIMS.map((d) => {
                    const val = Number(detail.assessment_dimensions?.[d] ?? 0)
                    return (
                      <div className="ability-row" key={d}>
                        <span>{d}</span>
                        <span className="ability-track">
                          <i style={{ width: `${Math.min(Math.max(val, 0), 100)}%`, background: 'var(--accent-2, #52c41a)' }} />
                        </span>
                        <b>{val}</b>
                      </div>
                    )
                  })}
                </div>
              </div>
            )}

            <div className="detail-section">
              <div className="section-label">优势与待提升</div>
              <div className="insight-grid">
                <div className="insight-box plus">
                  <h4>优势</h4>
                  {detail.strengths?.length ? (
                    <ul>
                      {detail.strengths.map((s, i) => (
                        <li key={i}>{s}</li>
                      ))}
                    </ul>
                  ) : (
                    <span className="cell-muted">暂无</span>
                  )}
                </div>
                <div className="insight-box minus">
                  <h4>待提升</h4>
                  {detail.weaknesses?.length ? (
                    <ul>
                      {detail.weaknesses.map((s, i) => (
                        <li key={i}>{s}</li>
                      ))}
                    </ul>
                  ) : (
                    <span className="cell-muted">暂无</span>
                  )}
                </div>
              </div>
            </div>

            <div className="detail-section">
              <div className="section-label">使用建议</div>
              <div className="recommendation">{detail.recommendation || '暂无建议'}</div>
            </div>

            <div className="detail-section">
              <div className="section-label">数据溯源</div>
              <div className="detail-grid" style={{ gridTemplateColumns: 'repeat(3, 1fr)' }}>
                <div className="detail-cell">
                  <label>关联解析记录</label>
                  <strong>#{detail.parsed_resume_id}</strong>
                </div>
                <div className="detail-cell">
                  <label>向量状态</label>
                  <strong>{detail.has_embedding ? '已写入' : '未写入'}</strong>
                </div>
                <div className="detail-cell">
                  <label>画像状态</label>
                  <strong>{detail.status === 'active' ? '生效中' : detail.status}</strong>
                </div>
              </div>
            </div>
          </>
        ) : null}
      </Drawer>

      <Drawer
        open={tagManageOpen}
        onClose={() => setTagManageOpen(false)}
        width={520}
        title="标签库管理"
        extra={
          <Button type="primary" size="small" loading={tagSaving} onClick={submitTag}>
            {tagForm.id ? '保存修改' : '新增标签'}
          </Button>
        }
      >
        <div style={{ display: 'grid', gap: 10, marginBottom: 20 }}>
          <Input
            placeholder="标签名，如：微服务架构"
            maxLength={24}
            showCount
            value={tagForm.name}
            onChange={(e) => setTagForm({ ...tagForm, name: e.target.value })}
          />
          <Input
            placeholder="分类，如：技能类 / 素质类 / 行业类 / 经验类"
            value={tagForm.category}
            onChange={(e) => setTagForm({ ...tagForm, category: e.target.value })}
          />
          <Input
            placeholder="标签说明（可选，用于提示 AI 打标口径）"
            value={tagForm.description}
            onChange={(e) => setTagForm({ ...tagForm, description: e.target.value })}
          />
          {tagForm.id && (
            <Button
              size="small"
              onClick={() => setTagForm({ id: null, name: '', category: '', description: '' })}
            >
              取消编辑
            </Button>
          )}
        </div>

        <div className="section-label">共 {tags.length} 个标签 · 停用后不参与新画像打标</div>
        {tags.map((t) => (
          <div
            key={t.id}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 10,
              padding: '11px 0',
              borderTop: '1px solid var(--line)',
            }}
          >
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                <strong style={{ fontSize: 13 }}>{t.name}</strong>
                {t.category && (
                  <span className="mini-tag" style={{ whiteSpace: 'nowrap' }}>
                    {t.category}
                  </span>
                )}
                {t.status !== 'active' && (
                  <span className="status-pill failed" style={{ transform: 'scale(.86)' }}>
                    已停用
                  </span>
                )}
              </div>
              {t.description && (
                <div className="cell-muted" style={{ marginTop: 3 }}>
                  {t.description}
                </div>
              )}
            </div>
            <button
              className="link-btn"
              type="button"
              onClick={() =>
                setTagForm({
                  id: t.id,
                  name: t.name,
                  category: t.category || '',
                  description: t.description || '',
                })
              }
            >
              编辑
            </button>
            <Switch
              size="small"
              checked={t.status === 'active'}
              onChange={(v) => toggleTagStatus(t, v)}
            />
          </div>
        ))}
        {!tags.length && (
          <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="还没有标签，先新增第一个" />
        )}
      </Drawer>
    </>
  )
}
