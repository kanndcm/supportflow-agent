import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  Button,
  Card,
  Form,
  Input,
  Modal,
  Select,
  Space,
  Table,
  Tag,
  Typography,
  message,
} from 'antd'
import type { ColumnsType } from 'antd/es/table'
import {
  PlusOutlined,
  ReloadOutlined,
  SearchOutlined,
  UserOutlined,
} from '@ant-design/icons'
import {
  createUser,
  getUsers,
  updateUserRole,
  type CreateUserPayload,
  type ManagedUser,
} from '../api/users'
import { useAuth } from '../auth/AuthContext'

const { Title, Text } = Typography

type CreateUserFormValues = CreateUserPayload & {
  role: ManagedUser['role']
}

const roleLabels: Record<ManagedUser['role'], string> = {
  admin: '管理员',
  agent: '客服专员',
  customer: '客户',
}

function UsersPage() {
  const { user: currentUser } = useAuth()
  const [users, setUsers] = useState<ManagedUser[]>([])
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [keyword, setKeyword] = useState('')
  const [roleFilter, setRoleFilter] = useState<ManagedUser['role'] | undefined>()
  const [createOpen, setCreateOpen] = useState(false)
  const [form] = Form.useForm<CreateUserFormValues>()

  const loadUsers = useCallback(async () => {
    setLoading(true)
    try {
      const data = await getUsers({ skip: 0, limit: 200 })
      setUsers(data)
    } catch {
      message.error('加载用户列表失败')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadUsers()
  }, [loadUsers])

  const filteredUsers = useMemo(() => {
    return users.filter((item) => {
      const matchesRole = !roleFilter || item.role === roleFilter
      const value = keyword.trim().toLowerCase()
      const matchesKeyword =
        !value ||
        item.username.toLowerCase().includes(value) ||
        item.email.toLowerCase().includes(value) ||
        String(item.id).includes(value)

      return matchesRole && matchesKeyword
    })
  }, [users, keyword, roleFilter])

  const handleCreate = async () => {
    try {
      const values = await form.validateFields()
      setSaving(true)

      const payload: CreateUserPayload = {
        username: values.username.trim(),
        email: values.email.trim(),
        password: values.password,
        phone: values.phone?.trim() || null,
      }

      const created = await createUser(payload)
      message.success('用户创建成功')

      setCreateOpen(false)
      form.resetFields()

      if (values.role !== 'customer') {
        try {
          await updateUserRole(created.id, values.role)
          message.success(`用户角色已设置为${roleLabels[values.role]}`)
        } catch {
          message.warning('用户已创建，但角色修改失败，当前角色为客户')
        }
      }

      await loadUsers()
    } catch (error) {
      if (error && typeof error === 'object' && 'errorFields' in error) {
        return
      }

      const detail = (
        error as { response?: { data?: { detail?: string } } }
      ).response?.data?.detail

      message.error(detail || '创建用户失败，请检查用户名和邮箱是否重复')
    } finally {
      setSaving(false)
    }
  }

  const handleRoleChange = async (
    record: ManagedUser,
    role: ManagedUser['role'],
  ) => {
    if (record.id === currentUser?.id && role !== 'admin') {
      message.warning('不能降低当前登录管理员自己的角色')
      return
    }

    try {
      await updateUserRole(record.id, role)
      message.success('用户角色更新成功')
      await loadUsers()
    } catch (error) {
      const detail = (
        error as { response?: { data?: { detail?: string } } }
      ).response?.data?.detail

      message.error(detail || '修改用户角色失败')
    }
  }

  const columns: ColumnsType<ManagedUser> = [
    {
      title: '用户 ID',
      dataIndex: 'id',
      key: 'id',
      width: 90,
    },
    {
      title: '用户名',
      dataIndex: 'username',
      key: 'username',
      render: (value: string) => (
        <Space>
          <UserOutlined />
          <Text strong>{value}</Text>
          {value === currentUser?.username && (
            <Tag color="green">当前用户</Tag>
          )}
        </Space>
      ),
    },
    {
      title: '邮箱',
      dataIndex: 'email',
      key: 'email',
      ellipsis: true,
    },
    {
      title: '手机号',
      dataIndex: 'phone',
      key: 'phone',
      render: (value: string | null) => value || '未填写',
    },
    {
      title: '角色',
      dataIndex: 'role',
      key: 'role',
      width: 140,
      render: (value: ManagedUser['role'], record: ManagedUser) => (
        <Select<ManagedUser['role']>
          value={value}
          size="small"
          style={{ width: 120 }}
          options={[
            { label: '管理员', value: 'admin' },
            { label: '客服专员', value: 'agent' },
            { label: '客户', value: 'customer' },
          ]}
          onChange={(nextRole) => {
            void handleRoleChange(record, nextRole)
          }}
          disabled={record.id === currentUser?.id}
        />
      ),
    },
  ]

  return (
    <div className="dashboard-page">
      <div className="page-heading">
        <Text type="secondary">工作空间 / 用户管理</Text>
        <Title level={2}>用户管理</Title>
        <Text type="secondary">
          管理平台用户、创建账号和分配系统角色。
        </Text>
      </div>

      <Card bordered={false}>
        <Space
          wrap
          style={{
            width: '100%',
            justifyContent: 'space-between',
            marginBottom: 16,
          }}
        >
          <Space wrap>
            <Input
              placeholder="搜索用户名、邮箱或用户 ID"
              prefix={<SearchOutlined />}
              value={keyword}
              onChange={(event) => setKeyword(event.target.value)}
              allowClear
              style={{ width: 260 }}
            />

            <Select<ManagedUser['role']>
              placeholder="全部角色"
              allowClear
              value={roleFilter}
              onChange={setRoleFilter}
              style={{ width: 140 }}
              options={[
                { label: '管理员', value: 'admin' },
                { label: '客服专员', value: 'agent' },
                { label: '客户', value: 'customer' },
              ]}
            />

            <Button
              icon={<ReloadOutlined />}
              onClick={() => void loadUsers()}
            >
              刷新
            </Button>
          </Space>

          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => {
              form.resetFields()
              form.setFieldsValue({
                role: 'customer',
                phone: null,
              })
              setCreateOpen(true)
            }}
          >
            创建用户
          </Button>
        </Space>

        <Table
          rowKey="id"
          columns={columns}
          dataSource={filteredUsers}
          loading={loading}
          scroll={{ x: 850 }}
          pagination={{
            pageSize: 10,
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 位用户`,
          }}
          locale={{ emptyText: '暂无用户' }}
        />
      </Card>

      <Modal
        title="创建用户"
        open={createOpen}
        onCancel={() => setCreateOpen(false)}
        onOk={() => void handleCreate()}
        confirmLoading={saving}
        okText="创建"
        cancelText="取消"
        destroyOnHidden
      >
        <Form
          form={form}
          layout="vertical"
          initialValues={{ role: 'customer' }}
        >
          <Form.Item
            name="username"
            label="用户名"
            rules={[
              {
                required: true,
                min: 3,
                max: 50,
                message: '用户名长度为 3–50 个字符',
              },
            ]}
          >
            <Input maxLength={50} placeholder="请输入用户名" />
          </Form.Item>

          <Form.Item
            name="email"
            label="邮箱"
            rules={[
              { required: true, type: 'email', message: '请输入有效邮箱' },
              { max: 100, message: '邮箱最多 100 个字符' },
            ]}
          >
            <Input maxLength={100} placeholder="请输入邮箱" />
          </Form.Item>

          <Form.Item
            name="password"
            label="初始密码"
            rules={[
              {
                required: true,
                min: 8,
                max: 128,
                message: '密码长度为 8–128 个字符',
              },
            ]}
          >
            <Input.Password placeholder="请输入初始密码" />
          </Form.Item>

          <Form.Item
            name="phone"
            label="手机号"
            rules={[
              { max: 20, message: '手机号最多 20 个字符' },
            ]}
          >
            <Input maxLength={20} placeholder="选填" />
          </Form.Item>

          <Form.Item
            name="role"
            label="初始角色"
            rules={[{ required: true, message: '请选择角色' }]}
          >
            <Select<ManagedUser['role']>
              options={[
                { label: '客户', value: 'customer' },
                { label: '客服专员', value: 'agent' },
                { label: '管理员', value: 'admin' },
              ]}
            />
          </Form.Item>

          <Text type="secondary">
            创建后由管理员接口设置所选角色。
          </Text>
        </Form>
      </Modal>
    </div>
  )
}

export default UsersPage
