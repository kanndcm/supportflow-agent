import {
  ArrowRightOutlined,
  AuditOutlined,
  BookOutlined,
  MessageOutlined,
  ProfileOutlined,
  UserOutlined,
} from '@ant-design/icons'
import { Card, Col, Row, Space, Typography } from 'antd'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

const { Title, Text, Paragraph } = Typography

export default function DashboardPage() {
  const { user } = useAuth()
  const navigate = useNavigate()

  const roleNames: Record<string, string> = {
    admin: '管理员',
    agent: '客服专员',
    customer: '客户',
  }

  const shortcuts = [
    {
      title: '工单管理',
      description: '查看和处理客服工单',
      icon: <ProfileOutlined />,
      path: '/tickets',
    },
    {
      title: 'AI 智能助手',
      description: '通过自然语言与智能客服交互',
      icon: <MessageOutlined />,
      path: '/assistant',
    },
    ...(user?.role === 'admin'
      ? [
          {
            title: '知识库管理',
            description: '维护知识文档、索引和发布状态',
            icon: <BookOutlined />,
            path: '/knowledge',
          },
          {
            title: '工具调用日志',
            description: '查看 AI 工具执行记录和结果',
            icon: <AuditOutlined />,
            path: '/logs',
          },
          {
            title: '用户管理',
            description: '管理用户账号和角色权限',
            icon: <UserOutlined />,
            path: '/users',
          },
        ]
      : []),
  ]

  return (
    <div className="dashboard-page">
      <div className="page-heading">
        <Text type="secondary">工作空间 / 工作台</Text>
        <Title level={2}>工作台</Title>
        <Paragraph type="secondary">
          欢迎回来，{user?.username}。您当前的身份是
          {roleNames[user?.role || ''] || user?.role}。
        </Paragraph>
      </div>

      <Card className="welcome-card" bordered={false}>
        <Title level={3}>让客户服务更简单</Title>
        <Paragraph>
          使用 SupportFlow AI 管理客服工单、查询知识库，并通过 AI 助手提高处理效率。
        </Paragraph>
        <Text type="secondary">您的工作空间已准备就绪。</Text>
      </Card>

      <div className="section-heading">
        <Title level={4}>快捷入口</Title>
        <Text type="secondary">选择一个功能开始工作</Text>
      </div>

      <Row gutter={[16, 16]}>
        {shortcuts.map((item) => (
          <Col xs={24} md={12} xl={8} key={item.path}>
            <Card
              hoverable
              className="shortcut-card"
              onClick={() => navigate(item.path)}
            >
              <Space align="start" size="middle">
                <div className="shortcut-icon">{item.icon}</div>
                <div>
                  <Title level={5}>{item.title}</Title>
                  <Text type="secondary">{item.description}</Text>
                </div>
              </Space>
              <div className="shortcut-arrow">
                进入功能 <ArrowRightOutlined />
              </div>
            </Card>
          </Col>
        ))}
      </Row>
    </div>
  )
}
