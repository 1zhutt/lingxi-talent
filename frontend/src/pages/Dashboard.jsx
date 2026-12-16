/**
 * 数据大屏 Dashboard — 企业级招聘概览首页。
 */

import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Card, Col, Progress, Row, Tag } from 'antd'
import {
  ArrowUpOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  FileTextOutlined,
  RadarChartOutlined,
  ThunderboltOutlined,
  UserOutlined,
} from '@ant-design/icons'
import echarts from '../utils/echarts'

// ======================== 自定义 EChart Hook ========================
function Chart({ option, height = 300, style }) {
  const ref = useRef(null)
  useEffect(() => {
    if (!ref.current) return
    const chart = echarts.init(ref.current)
    chart.setOption(option, true)
    const onResize = () => chart.resize()
    window.addEventListener('resize', onResize)
    return () => {
      window.removeEventListener('resize', onResize)
      chart.dispose()
    }
  }, [option])
  return <div ref={ref} style={{ height, width: '100%', ...style }} />
}

// ======================== 数据 ========================
const KPI = [
  { key: 'resumes', label: '累计简历', value: 1284, delta: '+12%', up: true, icon: <FileTextOutlined />, color: '#103f97' },
  { key: 'profiles', label: '人才画像', value: 986, delta: '+8%', up: true, icon: <RadarChartOutlined />, color: '#1677ff' },
  { key: 'jobs', label: '在招岗位', value: 18, delta: '+3', up: true, icon: <ThunderboltOutlined />, color: '#52c41a' },
  { key: 'passed', label: '匹配通过', value: 276, delta: '+24%', up: true, icon: <CheckCircleOutlined />, color: '#fa8c16' },
  { key: 'interviewing', label: '面试中', value: 42, delta: '-5%', up: false, icon: <ClockCircleOutlined />, color: '#eb2f96' },
  { key: 'hires', label: '本月入职', value: 23, delta: '+15%', up: true, icon: <UserOutlined />, color: '#13c2c2' },
]

const FUNNEL = [
  { name: '简历收到', value: 1284, color: '#103f97' },
  { name: '解析成功', value: 1152, color: '#0d4caa' },
  { name: '生成画像', value: 986, color: '#1056ba' },
  { name: '岗位匹配', value: 528, color: '#145ecc' },
  { name: '匹配通过', value: 276, color: '#086acb' },
  { name: '面试邀约', value: 189, color: '#0271c2' },
  { name: '面试完成', value: 124, color: '#0676b7' },
  { name: '录用', value: 47, color: '#007caa' },
]

const JOBS = [
  { name: 'AI 算法工程师', resumes: 284, passed: 78, interviewing: 12, hires: 4, rate: 62, status: 'hiring' },
  { name: '后端工程师 (Go)', resumes: 196, passed: 52, interviewing: 8, hires: 6, rate: 71, status: 'hiring' },
  { name: '前端工程师', resumes: 245, passed: 68, interviewing: 10, hires: 5, rate: 68, status: 'hiring' },
  { name: '产品经理', resumes: 178, passed: 34, interviewing: 6, hires: 3, rate: 52, status: 'hiring' },
  { name: '测试工程师', resumes: 142, passed: 42, interviewing: 4, hires: 2, rate: 65, status: 'slow' },
  { name: 'DevOps 工程师', resumes: 98, passed: 28, interviewing: 0, hires: 0, rate: 38, status: 'slow' },
  { name: 'UI 设计师', resumes: 141, passed: 36, interviewing: 5, hires: 3, rate: 60, status: 'hiring' },
  { name: '技术负责人', resumes: 30, passed: 6, interviewing: 1, hires: 0, rate: 20, status: 'urgent' },
]

const TREND = Array.from({ length: 14 }, (_, i) => ({
  day: `${i + 1}`,
  resumes: Math.round(60 + Math.sin(i / 2) * 25 + Math.random() * 15),
  profiles: Math.round(50 + Math.sin(i / 2) * 20 + Math.random() * 12),
  passed: Math.round(15 + Math.cos(i / 2) * 8 + Math.random() * 5),
}))

export default function Dashboard() {
  const navigate = useNavigate()
  const [dummy, setDummy] = useState(0)
  // 强制触发一次 re-render 让 useMemo 每次都重新算（避免 React.StrictMode 下 option 被缓存导致 chart 不更新）
  useEffect(() => { setDummy((v) => v + 1) }, [])

  const funnelOpt = useMemo(() => ({
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    series: [{
      type: 'funnel', left: '5%', right: '5%', top: 10, bottom: 10,
      width: '90%', min: 0, max: FUNNEL[0].value, sort: 'descending', gap: 3,
      label: { show: true, position: 'inside', formatter: '{b}\n{c}', color: '#fff', fontSize: 11, fontWeight: 600 },
      itemStyle: { borderColor: '#fff', borderWidth: 1 },
      data: FUNNEL.map((f) => ({ name: f.name, value: f.value, itemStyle: { color: f.color } })),
    }],
  }), [dummy])

  const trendOpt = useMemo(() => ({
    tooltip: { trigger: 'axis' },
    legend: { data: ['简历收到', '画像生成', '匹配通过'], top: 0, textStyle: { fontSize: 11 } },
    grid: { top: 30, bottom: 24, left: 36, right: 16 },
    xAxis: { type: 'category', data: TREND.map((t) => t.day), axisLabel: { fontSize: 10 } },
    yAxis: { type: 'value', axisLabel: { fontSize: 10 } },
    series: [
      { name: '简历收到', type: 'line', smooth: true, data: TREND.map((t) => t.resumes), areaStyle: { opacity: 0.12 }, itemStyle: { color: '#103f97' } },
      { name: '画像生成', type: 'line', smooth: true, data: TREND.map((t) => t.profiles), itemStyle: { color: '#1677ff' } },
      { name: '匹配通过', type: 'line', smooth: true, data: TREND.map((t) => t.passed), itemStyle: { color: '#52c41a' } },
    ],
  }), [dummy])

  const radarOpt = useMemo(() => ({
    tooltip: {},
    legend: { data: ['80 分以上', '60 分以下'], top: 0, textStyle: { fontSize: 11 } },
    radar: {
      indicator: [
        { name: '技术深度', max: 70 }, { name: '工程实践', max: 70 },
        { name: '沟通协作', max: 70 }, { name: '学习潜力', max: 70 },
        { name: '业务理解', max: 70 }, { name: '领导力', max: 70 },
      ],
      radius: '68%', center: ['50%', '56%'], axisName: { fontSize: 11, color: '#333' },
    },
    series: [{
      type: 'radar',
      data: [
        { value: [42, 38, 56, 61, 34, 22], name: '80 分以上', itemStyle: { color: '#52c41a' }, areaStyle: { opacity: 0.2 } },
        { value: [28, 22, 14, 18, 26, 32], name: '60 分以下', itemStyle: { color: '#f5222d' }, areaStyle: { opacity: 0.15 } },
      ],
    }],
  }), [dummy])

  return (
    <div className="dashboard-page">
      <div className="page-head">
        <div>
          <h1 className="page-title">数据大屏</h1>
          <p className="page-sub">全平台招聘概览 · 实时更新 · 企业级指标</p>
        </div>
        <div className="page-head-right">
          <Tag color="blue">今日</Tag>
          <Tag color="cyan">本周</Tag>
          <Tag>本月</Tag>
        </div>
      </div>

      <Row gutter={[16, 16]} className="kpi-row">
        {KPI.map((k) => (
          <Col xs={24} sm={12} md={8} lg={4} key={k.key}>
            <Card className="kpi-card" bordered={false}>
              <div className="kpi-top">
                <span className="kpi-icon" style={{ background: `${k.color}15`, color: k.color }}>{k.icon}</span>
                <span className={`kpi-delta ${k.up ? 'up' : 'down'}`}>
                  {k.up && <ArrowUpOutlined />}{k.delta}
                </span>
              </div>
              <div className="kpi-value">{k.value.toLocaleString()}</div>
              <div className="kpi-label">{k.label}</div>
            </Card>
          </Col>
        ))}
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} lg={10}>
          <Card title="招聘漏斗" bordered={false} extra={<span className="muted">全平台累计</span>}>
            <Chart option={funnelOpt} height={380} />
          </Card>
        </Col>
        <Col xs={24} lg={14}>
          <Card title="近 14 天投递趋势" bordered={false} extra={<span className="muted">日维度</span>}>
            <Chart option={trendOpt} height={380} />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} lg={16}>
          <Card title="岗位招聘矩阵" bordered={false}
            extra={<button className="link-btn" onClick={() => navigate('/recruiting')}>招聘工作台 →</button>}>
            <div className="job-matrix">
              <div className="jm-head">
                <div className="jm-cell jm-job">岗位</div>
                <div className="jm-cell">简历</div>
                <div className="jm-cell">通过</div>
                <div className="jm-cell">面试</div>
                <div className="jm-cell">录用</div>
                <div className="jm-cell jm-rate">录用率</div>
                <div className="jm-cell jm-status">状态</div>
              </div>
              {JOBS.map((j) => (
                <div key={j.name} className="jm-row">
                  <div className="jm-cell jm-job">{j.name}</div>
                  <div className="jm-cell">{j.resumes}</div>
                  <div className="jm-cell">{j.passed}</div>
                  <div className="jm-cell">{j.interviewing}</div>
                  <div className="jm-cell">{j.hires}</div>
                  <div className="jm-cell jm-rate">
                    <Progress percent={j.rate} size="small" strokeColor={j.rate >= 60 ? '#52c41a' : j.rate >= 40 ? '#fa8c16' : '#f5222d'} showInfo={false} style={{ width: 70 }} />
                    <span style={{ fontSize: 11, color: '#666' }}>{j.rate}%</span>
                  </div>
                  <div className="jm-cell jm-status">
                    {j.status === 'urgent' && <Tag color="red">紧急</Tag>}
                    {j.status === 'slow' && <Tag color="orange">滞后</Tag>}
                    {j.status === 'hiring' && <Tag color="green">正常</Tag>}
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </Col>
        <Col xs={24} lg={8}>
          <Card title="六维能力分布" bordered={false} extra={<button className="link-btn" onClick={() => navigate('/profiles')}>画像 →</button>}>
            <Chart option={radarOpt} height={380} />
          </Card>
        </Col>
      </Row>
    </div>
  )
}
