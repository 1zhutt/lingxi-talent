import { useEffect, useRef } from 'react'
import echarts from '../utils/echarts'

const DIMS = ['技术深度', '工程实践', '沟通协作', '学习潜力', '业务理解', '领导力']
const PALETTE = ['#1677ff', '#0ea5e9', '#f59e0b', '#0f9d76']

/** 六维能力雷达：单画像传 abilities；多人对比传 series=[{name, abilities}] */
export default function RadarChart({ abilities = {}, height = 270, series }) {
  const ref = useRef(null)
  const seriesKey = Array.isArray(series) ? JSON.stringify(series) : ''

  useEffect(() => {
    if (!ref.current) return
    const chart = echarts.init(ref.current, null, { renderer: 'canvas' })
    const multi = Array.isArray(series) && series.length > 0
    const data = multi
      ? series.map((s, i) => {
          const color = PALETTE[i % PALETTE.length]
          return {
            value: DIMS.map((d) => Number(s.abilities?.[d] ?? 0)),
            name: s.name || `候选人 ${i + 1}`,
            itemStyle: { color, borderColor: '#fff', borderWidth: 1 },
            lineStyle: { width: 2.2, color, shadowColor: color, shadowBlur: 8 },
            areaStyle: { color, opacity: 0.08 },
            symbolSize: 4,
          }
        })
      : [
          {
            value: DIMS.map((d) => Number(abilities?.[d] ?? 0)),
            name: '能力评分',
            itemStyle: { color: '#1677ff', borderColor: '#fff', borderWidth: 1 },
            lineStyle: { width: 2.4, color: '#1677ff', shadowColor: 'rgba(22,119,255,0.5)', shadowBlur: 10 },
            areaStyle: {
              color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                { offset: 0, color: 'rgba(22,119,255,0.30)' },
                { offset: 1, color: 'rgba(71,200,255,0.06)' },
              ]),
            },
            symbolSize: 5,
          },
        ]

    chart.setOption({
      animationDuration: 800,
      animationEasing: 'cubicOut',
      tooltip: {
        trigger: 'item',
        backgroundColor: 'rgba(30,32,40,0.92)',
        borderWidth: 0,
        padding: [8, 12],
        textStyle: { color: '#fff', fontSize: 11 },
        formatter: (p) => {
          const vals = p.value || []
          const rows = DIMS.map(
            (d, i) => `${d}<span style="opacity:.55"> · </span><b>${vals[i] ?? 0}</b>`
          )
          return `<div style="font-weight:600;margin-bottom:5px">${p.name}</div>${rows.join('<br/>')}`
        },
      },
      legend: multi
        ? {
            show: true,
            bottom: 0,
            data: data.map((d) => d.name),
            itemWidth: 10,
            itemHeight: 6,
            itemGap: 14,
            textStyle: { fontSize: 11, color: '#6b7280' },
          }
        : { show: false },
      radar: {
        indicator: DIMS.map((name) => ({ name, max: 100 })),
        radius: multi ? '58%' : '66%',
        center: ['50%', multi ? '49%' : '53%'],
        splitNumber: 5,
        shape: 'polygon',
        axisName: {
          color: '#4b5059',
          fontSize: 11.5,
          fontWeight: 600,
          fontFamily: "'Inter', 'PingFang SC', sans-serif",
          padding: [2, 4],
        },
        splitLine: { lineStyle: { color: 'rgba(22,119,255,0.13)', width: 1 } },
        splitArea: {
          areaStyle: { color: ['rgba(22,119,255,0.02)', 'rgba(71,200,255,0.035)'] },
        },
        axisLine: { lineStyle: { color: 'rgba(22,119,255,0.2)' } },
      },
      series: [
        {
          type: 'radar',
          symbol: 'circle',
          emphasis: { focus: 'series', lineStyle: { width: 3 } },
          data,
        },
      ],
    })

    const onResize = () => chart.resize()
    window.addEventListener('resize', onResize)
    return () => {
      window.removeEventListener('resize', onResize)
      chart.dispose()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [abilities, seriesKey])

  return <div className="radar-canvas" ref={ref} style={{ height }} />
}
