// 按需注册 ECharts 模块，避免整包引入导致首屏体积过大
import * as echarts from 'echarts/core'
import { BarChart, LineChart, PieChart, RadarChart, FunnelChart } from 'echarts/charts'
import {
  GridComponent,
  LegendComponent,
  RadarComponent,
  TitleComponent,
  TooltipComponent,
} from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

echarts.use([
  BarChart, LineChart, PieChart, RadarChart, FunnelChart,
  GridComponent, LegendComponent, RadarComponent, TitleComponent, TooltipComponent,
  CanvasRenderer,
])

export default echarts
