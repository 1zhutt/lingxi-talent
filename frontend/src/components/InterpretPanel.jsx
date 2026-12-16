import { Button } from 'antd'
import { BulbOutlined } from '@ant-design/icons'

function ListBlock({ title, items, tone }) {
  return (
    <div className={`interpret-block ${tone}`}>
      <h4>{title}</h4>
      {items?.length ? (
        <ul>
          {items.map((t, i) => (
            <li key={i}>{t}</li>
          ))}
        </ul>
      ) : (
        <span className="cell-muted">暂无</span>
      )}
    </div>
  )
}

/**
 * 雷达图 AI 解读面板：单人画像详情与多人对比共用。
 * data 为空时展示引导语和生成按钮，避免打开抽屉就自动触发慢速 LLM。
 */
export default function InterpretPanel({
  data,
  loading,
  onGenerate,
  title = 'AI 能力解读',
  tip,
}) {
  return (
    <div className="interpret-panel">
      <div className="interpret-head">
        <span className="section-label" style={{ margin: 0 }}>
          <BulbOutlined style={{ marginRight: 6, color: '#1677ff' }} />
          {title}
        </span>
        <Button size="small" icon={<BulbOutlined />} loading={loading} onClick={onGenerate}>
          {data ? '重新解读' : '生成解读'}
        </Button>
      </div>

      {data ? (
        <div className="interpret-body">
          {data.overview && <p className="interpret-overview">{data.overview}</p>}
          <div className="interpret-cols">
            <ListBlock title="优势维度" items={data.highlights} tone="plus" />
            <ListBlock title="短板与风险" items={data.gaps} tone="minus" />
            <ListBlock title="面试追问" items={data.interview_focus} tone="focus" />
          </div>
          {data.comparison && <div className="interpret-compare">{data.comparison}</div>}
        </div>
      ) : (
        <div className="interpret-empty">
          {tip || '点击「生成解读」，由模型结合六维分数给出优势、短板与面试关注点。'}
        </div>
      )}
    </div>
  )
}
