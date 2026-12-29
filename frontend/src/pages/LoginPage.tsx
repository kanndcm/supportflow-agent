import { useState } from 'react'
import { Button, Card, Form, Input, message, Typography } from 'antd'
import { LockOutlined, UserOutlined } from '@ant-design/icons'
import { Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

const { Title, Text } = Typography

interface LoginForm {
  username: string
  password: string
}

export default function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const [submitting, setSubmitting] = useState(false)

  if (user) {
    return <Navigate to="/" replace />
  }

  const onFinish = async (values: LoginForm) => {
    setSubmitting(true)

    try {
      await login(values.username.trim(), values.password)
      message.success('登录成功')
      navigate('/', { replace: true })
    } catch (error: unknown) {
      const responseError = error as {
        response?: {
          data?: {
            detail?: string
          }
        }
      }

      message.error(
        responseError.response?.data?.detail || '登录失败，请检查用户名和密码',
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="login-page">
      <Card className="login-card" bordered={false}>
        <div className="login-brand">
          <div className="brand-mark">S</div>
          <div>
            <Title level={3}>SupportFlow AI</Title>
            <Text type="secondary">智能客服工单管理平台</Text>
          </div>
        </div>

        <div className="login-heading">
          <Title level={4}>欢迎回来</Title>
          <Text type="secondary">登录您的账号以继续使用系统</Text>
        </div>

        <Form<LoginForm>
          layout="vertical"
          size="large"
          onFinish={onFinish}
          requiredMark={false}
        >
          <Form.Item
            label="用户名"
            name="username"
            rules={[
              { required: true, message: '请输入用户名' },
              { min: 3, message: '用户名至少需要 3 个字符' },
            ]}
          >
            <Input
              prefix={<UserOutlined />}
              placeholder="请输入用户名"
              autoComplete="username"
            />
          </Form.Item>

          <Form.Item
            label="密码"
            name="password"
            rules={[
              { required: true, message: '请输入密码' },
              { min: 8, message: '密码至少需要 8 个字符' },
            ]}
          >
            <Input.Password
              prefix={<LockOutlined />}
              placeholder="请输入密码"
              autoComplete="current-password"
            />
          </Form.Item>

          <Form.Item>
            <Button
              type="primary"
              htmlType="submit"
              block
              loading={submitting}
            >
              登 录
            </Button>
          </Form.Item>
        </Form>

        <div className="login-footer">
          <Text type="secondary">SupportFlow AI · 智能客服工作空间</Text>
        </div>
      </Card>
    </div>
  )
}
