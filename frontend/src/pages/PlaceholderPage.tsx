import { Card, Empty, Typography } from 'antd'
import { useLocation } from 'react-router-dom'

const { Title, Text } = Typography

const pageInfo: Record<string, { title: string; description: string }> = {
  '/tickets': {
    title: '工单管理',
    description: '下一阶段接入工单列表、创建、详情、评论和状态管理 API。',
  },
  '/assistant': {
    title: 'AI 智能助手',
    description: '下一阶段接入 Agent 对话、历史会话和消息持久化 API。',
  },
  '/knowledge': {
    title: '知识库管理',
    description: '下一阶段接入知识文档创建、索引、发布和检索 API。',
  },
  '/logs': {
    title: '工具调用日志',
    description: '下一阶段接入管理员工具调用日志 API。',
  },
  '/users': {
    title: '用户管理',
    description: '用户管理界面将在后续业务阶段实现。',
  },
}

export default function PlaceholderPage() {
  const location = useLocation()
  const info = pageInfo[location.pathname] || {
    title: '功能页面',
    description: '页面正在建设中。',
  }

  return (
    <div className="dashboard-page">
      <div className="page-heading">
        <Text type="secondary">工作空间 / {info.title}</Text>
        <Title level={2}>{info.title}</Title>
      </div>
      <Card bordered={false} className="placeholder-card">
        <Empty
          image={Empty.PRESENTED_IMAGE_SIMPLE}
          description={
            <div>
              <Title level={5}>{info.title}</Title>
              <Text type="secondary">{info.description}</Text>
            </div>
          }
        />
      </Card>
    </div>
  )
}
