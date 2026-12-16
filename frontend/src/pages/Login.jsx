import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { App, Button, Form, Input } from 'antd'
import { ArrowRightOutlined, LockOutlined, UserOutlined } from '@ant-design/icons'
import { login } from '../api'
import { setSession } from '../api/client'

export default function Login() {
  const navigate = useNavigate()
  const { message } = App.useApp()
  const [form] = Form.useForm()
  const [loading, setLoading] = useState(false)

  const submit = async (values) => {
    setLoading(true)
    try {
      const data = await login(values.username.trim(), values.password)
      setSession(data.token, data.user)
      message.success('登录成功，欢迎回来')
      navigate('/resumes')
    } catch (e) {
      message.error(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="login-page">
      <section className="login-hero">
        <div className="login-brand">
          <img className="brand-mark" src="/mark.svg" alt="" />
          <strong>灵犀人才</strong>
        </div>

        <div className="login-copy">
          <div className="login-kicker">AI TALENT INTELLIGENCE</div>
          <h1 className="login-title">
            让每一次招聘
            <br />
            <em>都有据可依</em>
          </h1>
          <p className="login-desc">
            从简历解析、人才画像到岗位匹配，全流程由本地大模型驱动。
            每位候选人都有可解释的分数与理由，数据不出内网。
          </p>
          <div className="login-steps">
            {['简历解析', '人才画像', '岗位配置', '可解释匹配'].map((step, i) => (
              <span className="login-step" key={step}>
                <b>0{i + 1}</b>
                {step}
              </span>
            ))}
          </div>
        </div>

        <div className="login-foot">
          <span>TALENT SUITE · 2026</span>
          <span>LOCAL FIRST · PRIVATE BY DEFAULT</span>
        </div>
      </section>

      <section className="login-panel">
        <div className="login-card">
          <h2>登录工作台</h2>
          <p className="sub">使用 HR 账号进入人才招聘工作台，所有操作均基于真实数据。</p>

          <Form form={form} layout="vertical" onFinish={submit} size="large" requiredMark={false}>
            <Form.Item
              name="username"
              label="账号"
              rules={[{ required: true, message: '请输入账号' }]}
            >
              <Input prefix={<UserOutlined style={{ color: '#9ca3af' }} />} placeholder="请输入账号" />
            </Form.Item>
            <Form.Item
              name="password"
              label="密码"
              rules={[{ required: true, message: '请输入密码' }]}
            >
              <Input.Password
                prefix={<LockOutlined style={{ color: '#9ca3af' }} />}
                placeholder="请输入密码"
              />
            </Form.Item>
            <Button
              type="primary"
              htmlType="submit"
              block
              loading={loading}
              icon={<ArrowRightOutlined />}
              iconPosition="end"
              style={{ marginTop: 6 }}
            >
              进入工作台
            </Button>
          </Form>

          <div className="login-tip">
            <span>
              演示账号 <b>hr</b> / <b>hr123456</b>
            </span>
            <button
              type="button"
              onClick={() => form.setFieldsValue({ username: 'hr', password: 'hr123456' })}
            >
              一键填入
            </button>
          </div>

          <div className="login-meta">
            <span>FastAPI + LangChain</span>
            <span>本地部署 · 数据不出内网</span>
          </div>
        </div>
      </section>
    </div>
  )
}
