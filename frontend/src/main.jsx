import React from 'react'
import ReactDOM from 'react-dom/client'
import { ConfigProvider, App as AntApp } from 'antd'
import zhCN from 'antd/locale/zh_CN'
import { BrowserRouter } from 'react-router-dom'
import dayjs from 'dayjs'
import 'dayjs/locale/zh-cn'
import './styles/global.css'
import App from './App'

dayjs.locale('zh-cn')

// 全局主题：科技蓝与冰川白
const theme = {
  token: {
    colorPrimary: '#1677ff',
    colorPrimaryHover: '#0958d9',
    colorPrimaryBg: '#e6f4ff',
    colorInfo: '#1677ff',
    colorSuccess: '#0f9d76',
    colorWarning: '#d97706',
    colorError: '#e5484d',
    colorText: '#1d2939',
    colorTextSecondary: '#536983',
    colorTextTertiary: '#7287a1',
    colorBorder: '#dce6f2',
    colorBorderSecondary: '#eaf1fa',
    colorBgLayout: '#f5f9ff',
    borderRadius: 10,
    borderRadiusLG: 14,
    fontFamily:
      "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif",
    fontSize: 14,
    controlHeight: 38,
    wireframe: false,
  },
  components: {
    Button: {
      fontWeight: 600,
      primaryShadow: '0 1px 2px rgba(16,24,40,.12)',
      defaultShadow: 'none',
    },
    Table: {
      headerBg: '#f5f9ff',
      headerColor: '#536983',
      headerSplitColor: 'transparent',
      rowHoverBg: '#f5f9ff',
      borderColor: '#eaf1fa',
      cellPaddingBlock: 14,
    },
    Tabs: {
      inkBarColor: '#1677ff',
      itemSelectedColor: '#0958d9',
      itemColor: '#536983',
      horizontalItemGutter: 28,
    },
    Drawer: {
      paddingLG: 0,
    },
    Input: {
      activeShadow: '0 0 0 3px rgba(22,119,255,.10)',
    },
    Select: {
      optionSelectedBg: '#e6f4ff',
    },
    Segmented: {
      itemSelectedBg: '#1677ff',
      itemSelectedColor: '#ffffff',
      trackBg: '#eaf1fa',
      borderRadius: 10,
    },
    Progress: {
      defaultColor: '#1677ff',
    },
    Modal: {
      borderRadiusLG: 18,
    },
  },
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <ConfigProvider locale={zhCN} theme={theme}>
      <AntApp>
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </AntApp>
    </ConfigProvider>
  </React.StrictMode>
)
