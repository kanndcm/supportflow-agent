import {
  AuditOutlined,
  BookOutlined,
  DashboardOutlined,
  LogoutOutlined,
  MessageOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  ProfileOutlined,
  UserOutlined,
} from '@ant-design/icons'
import {
  Avatar,
  Button,
  Dropdown,
  Layout,
  Menu,
  Space,
  Typography,
} from 'antd'
import { useState } from 'react'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

const { Header, Sider, Content } = Layout
const { Text } = Typography

export default function MainLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [collapsed, setCollapsed] = useState(false)

  const items = [
    {
      key: '/',
      icon: <DashboardOutlined />,
      label: '工作台',
    },
    {
      key: '/tickets',
      icon: <ProfileOutlined />,
      label: '工单管理',
    },
    {
      key: '/assistant',
      icon: <MessageOutlined />,
      label: 'AI 智能助手',
    },
    ...(user?.role === 'admin'
      ? [
          {
            key: '/knowledge',
            icon: <BookOutlined />,
            label: '知识库管理',
          },
          {
            key: '/logs',
            icon: <AuditOutlined />,
            label: '工具调用日志',
          },
          {
            key: '/users',
            icon: <UserOutlined />,
            label: '用户管理',
          },
        ]
      : []),
  ]

  const roleNames: Record<string, string> = {
    admin: '系统管理员',
    agent: '客服专员',
    customer: '客户用户',
  }

  return (
    <Layout className="app-layout">
      <Sider
        trigger={null}
        collapsible
        collapsed={collapsed}
        collapsedWidth={0}
        breakpoint="lg"
        onBreakpoint={(broken) => setCollapsed(broken)}
        onCollapse={(nextCollapsed) => setCollapsed(nextCollapsed)}
        width={232}
        className="app-sider"
      >
        <div className="sidebar-brand">
          <div className="brand-mark">S</div>
          {!collapsed && (
            <div className="sidebar-brand-text">
              <strong>SupportFlow</strong>
              <span>AI Service Platform</span>
            </div>
          )}
        </div>

        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={items}
          onClick={({ key }) => navigate(key)}
        />

        <div className="sidebar-bottom">
          {!collapsed && <span>智能客服 · 工作空间</span>}
        </div>
      </Sider>

      <Layout>
        <Header className="app-header">
          <div className="header-left">
            <Button
              type="text"
              icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
              onClick={() => setCollapsed(!collapsed)}
            />
            <Text strong>客服工作平台</Text>
          </div>

          <Dropdown
            menu={{
              items: [
                {
                  key: 'logout',
                  icon: <LogoutOutlined />,
                  label: '退出登录',
                  danger: true,
                  onClick: logout,
                },
              ],
            }}
            placement="bottomRight"
          >
            <Space className="user-menu">
              <Avatar icon={<UserOutlined />} />
              <div className="user-info">
                <Text strong>{user?.username}</Text>
                <Text type="secondary">
                  {roleNames[user?.role || ''] || user?.role}
                </Text>
              </div>
            </Space>
          </Dropdown>
        </Header>

        <Content className="app-content">
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  )
}
