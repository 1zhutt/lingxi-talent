import { useEffect, useRef } from 'react'
import echarts from '../utils/echarts'

/** 分数段分布柱状图：数据来自 /api/match-results/summary 的 score_distribution */
export default function DistributionChart({ data = [], height = 168 }) {
  const ref = useRef(null)

  useEffect(() => {
    if (!ref.current) return
    const chart = echarts.init(ref.current, null, { renderer: 'canvas' })
    chart.setOption({
      animationDuration: 650,
      grid: { top: 12, right: 8, bottom: 26, left: 30 },
      xAxis: {
        type: 'category',
        data: data.map((d) => d.range),
        axisLine: { lineStyle: { color: '#e8eaf0' } },
        axisTick: { show: false },
        axisLabel: { color: '#8a8f99', fontSize: 10, fontFamily: 'Inter, sans-serif' },
      },
      yAxis: {
        type: 'value',
        minInterval: 1,
        splitLine: { lineStyle: { color: '#f2f3f7' } },
        axisLabel: { color: '#b0b4be', fontSize: 9.5 },
      },
      tooltip: {
        trigger: 'axis',
        backgroundColor: '#14161c',
        borderWidth: 0,
        padding: [6, 10],
        textStyle: { color: '#fff', fontSize: 11 },
        axisPointer: { type: 'shadow', shadowStyle: { color: 'rgba(22,119,255,0.05)' } },
        formatter: (p) => `${p[0].axisValue} 分：<b>${p[0].value}</b> 人`,
      },
      series: [
        {
          type: 'bar',
          data: data.map((d) => d.count),
          barWidth: '42%',
          itemStyle: {
            borderRadius: [5, 5, 0, 0],
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: '#4096ff' },
              { offset: 1, color: '#47c8ff' },
            ]),
          },
          emphasis: { itemStyle: { color: '#1677ff' } },
        },
      ],
    })

    const onResize = () => chart.resize()
    window.addEventListener('resize', onResize)
    return () => {
      window.removeEventListener('resize', onResize)
      chart.dispose()
    }
  }, [data])

  return <div className="dist-chart" ref={ref} style={{ height }} />
}
