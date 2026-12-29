import axios from 'axios'
import {
  Button,
  Card,
  Descriptions,
  Divider,
  Drawer,
  Empty,
  Form,
  Input,
  InputNumber,
  List,
  Modal,
  Select,
  Space,
  Table,
  Tag,
  Typography,
  message,
} from 'antd'
import type { ColumnsType } from 'antd/es/table'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { useAuth } from '../auth/AuthContext'
import {
  assignTicket,
  createTicket,
  createTicketComment,
  getTicket,
  getTicketComments,
  getTickets,
  updateTicketStatus,
} from '../api/tickets'
import type {
  Ticket,
  TicketComment,
  TicketCreatePayload,
  TicketPriority,
  TicketStatus,
} from '../api/tickets'

const { Title, Text, Paragraph } = Typography
const { TextArea } = Input

const priorityLabels: Record<TicketPriority, string> = {
  low: '低',
  normal: '普通',
  high: '高',
}

const priorityColors: Record<TicketPriority, string> = {
  low: 'default',
  normal: 'blue',
  high: 'red',
}

const statusLabels: Record<TicketStatus, string> = {
  open: '待处理',
  in_progress: '处理中',
  resolved: '已解决',
  closed: '已关闭',
}

const statusColors: Record<TicketStatus, string> = {
  open: 'gold',
  in_progress: 'processing',
  resolved: 'success',
  closed: 'default',
}

const nextStatuses: Record<TicketStatus, TicketStatus | null> = {
  open: 'in_progress',
  in_progress: 'resolved',
  resolved: 'closed',
  closed: null,
}

function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError<{ detail?: string }>(error)) {
    return error.response?.data?.detail || error.message || '请求失败'
  }

  return error instanceof Error ? error.message : '操作失败，请稍后重试'
}

function formatDate(value: string): string {
  return new Date(value).toLocaleString('zh-CN', {
    hour12: false,
  })
}

interface CreateFormValues {
  title: string
  description: string
  priority: TicketPriority
}

interface CommentFormValues {
  content: string
}

export default function TicketPage() {
  const { user } = useAuth()

  const [tickets, setTickets] = useState<Ticket[]>([])
  const [loading, setLoading] = useState(false)
  const [searchText, setSearchText] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('all')

  const [createOpen, setCreateOpen] = useState(false)
  const [createLoading, setCreateLoading] = useState(false)
  const [createForm] = Form.useForm<CreateFormValues>()

  const [drawerOpen, setDrawerOpen] = useState(false)
  const [detailLoading, setDetailLoading] = useState(false)
  const [selectedTicket, setSelectedTicket] = useState<Ticket | null>(null)
  const [comments, setComments] = useState<TicketComment[]>([])
  const [commentLoading, setCommentLoading] = useState(false)
  const [commentForm] = Form.useForm<CommentFormValues>()

  const [assignOpen, setAssignOpen] = useState(false)
  const [assignLoading, setAssignLoading] = useState(false)
  const [agentId, setAgentId] = useState<number | null>(null)

  const [messageApi, contextHolder] = message.useMessage()

  const loadTickets = useCallback(async () => {
    setLoading(true)

    try {
      const data = await getTickets(user?.role)
      setTickets(data)
    } catch (error) {
      messageApi.error(`加载工单失败：${getErrorMessage(error)}`)
    } finally {
      setLoading(false)
    }
  }, [user?.role, messageApi])

  useEffect(() => {
    void loadTickets()
  }, [loadTickets])

  const filteredTickets = useMemo(() => {
    return tickets.filter((ticket) => {
      const matchesSearch =
        !searchText ||
        ticket.title.toLowerCase().includes(searchText.toLowerCase()) ||
        String(ticket.id).includes(searchText)

      const matchesStatus =
        statusFilter === 'all' || ticket.status === statusFilter

      return matchesSearch && matchesStatus
    })
  }, [tickets, searchText, statusFilter])

  const openTicket = async (ticketId: number) => {
    setDrawerOpen(true)
    setDetailLoading(true)
    setComments([])
    commentForm.resetFields()

    try {
      const [ticket, ticketComments] = await Promise.all([
        getTicket(ticketId),
        getTicketComments(ticketId),
      ])

      setSelectedTicket(ticket)
      setComments(ticketComments)
    } catch (error) {
      messageApi.error(`加载工单详情失败：${getErrorMessage(error)}`)
    } finally {
      setDetailLoading(false)
    }
  }

  const handleCreate = async (values: CreateFormValues) => {
    setCreateLoading(true)

    try {
      const payload: TicketCreatePayload = {
        title: values.title.trim(),
        description: values.description.trim(),
        priority: values.priority,
      }

      const created = await createTicket(payload)

      messageApi.success('工单创建成功')
      setCreateOpen(false)
      createForm.resetFields()

      await loadTickets()
      await openTicket(created.id)
    } catch (error) {
      messageApi.error(`创建工单失败：${getErrorMessage(error)}`)
    } finally {
      setCreateLoading(false)
    }
  }

  const handleStatusUpdate = async () => {
    if (!selectedTicket) return

    const nextStatus = nextStatuses[selectedTicket.status]

    if (!nextStatus) {
      messageApi.info('该工单已经关闭，不能继续流转')
      return
    }

    try {
      const updated = await updateTicketStatus(
        selectedTicket.id,
        nextStatus,
      )

      setSelectedTicket(updated)
      setTickets((previous) =>
        previous.map((item) => item.id === updated.id ? updated : item),
      )

      messageApi.success(`工单状态已更新为：${statusLabels[nextStatus]}`)
    } catch (error) {
      messageApi.error(`状态更新失败：${getErrorMessage(error)}`)
    }
  }

  const handleAssign = async () => {
    if (!selectedTicket || !agentId || agentId <= 0) {
      messageApi.warning('请输入有效的客服用户 ID')
      return
    }

    setAssignLoading(true)

    try {
      const updated = await assignTicket(selectedTicket.id, agentId)

      setSelectedTicket(updated)
      setTickets((previous) =>
        previous.map((item) => item.id === updated.id ? updated : item),
      )

      messageApi.success('工单分配成功')
      setAssignOpen(false)
      setAgentId(null)
    } catch (error) {
      messageApi.error(`工单分配失败：${getErrorMessage(error)}`)
    } finally {
      setAssignLoading(false)
    }
  }

  const handleComment = async (values: CommentFormValues) => {
    if (!selectedTicket) return

    const content = values.content.trim()

    if (!content) {
      messageApi.warning('评论内容不能为空')
      return
    }

    setCommentLoading(true)

    try {
      const comment = await createTicketComment(
        selectedTicket.id,
        content,
      )

      setComments((previous) => [...previous, comment])
      commentForm.resetFields()
      messageApi.success('评论发表成功')
    } catch (error) {
      messageApi.error(`发表评论失败：${getErrorMessage(error)}`)
    } finally {
      setCommentLoading(false)
    }
  }

  const canManageStatus =
    user?.role === 'admin' ||
    (
      user?.role === 'agent' &&
      selectedTicket?.assigned_to_id === user.id
    )

  const columns: ColumnsType<Ticket> = [
    {
      title: '工单编号',
      dataIndex: 'id',
      width: 105,
      render: (id: number) => <Text type="secondary">#{id}</Text>,
    },
    {
      title: '工单标题',
      dataIndex: 'title',
      ellipsis: true,
      render: (title: string, record) => (
        <Button
          type="link"
          style={{ padding: 0, fontWeight: 600 }}
          onClick={() => void openTicket(record.id)}
        >
          {title}
        </Button>
      ),
    },
    {
      title: '优先级',
      dataIndex: 'priority',
      width: 100,
      render: (priority: TicketPriority) => (
        <Tag color={priorityColors[priority]}>
          {priorityLabels[priority]}
        </Tag>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      width: 110,
      render: (status: TicketStatus) => (
        <Tag color={statusColors[status]}>
          {statusLabels[status]}
        </Tag>
      ),
    },
    {
      title: '创建人 ID',
      dataIndex: 'customer_id',
      width: 105,
    },
    {
      title: '客服 ID',
      dataIndex: 'assigned_to_id',
      width: 100,
      render: (id: number | null) => id ?? '未分配',
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      width: 180,
      render: (value: string) => formatDate(value),
    },
    {
      title: '操作',
      key: 'action',
      width: 90,
      render: (_, record) => (
        <Button
          type="link"
          onClick={() => void openTicket(record.id)}
        >
          查看详情
        </Button>
      ),
    },
  ]

  const roleNames: Record<string, string> = {
    admin: '全部工单',
    agent: '我的待办工单',
    customer: '我提交的工单',
  }

  return (
    <div className="dashboard-page">
      {contextHolder}

      <div className="page-heading">
        <Text type="secondary">工作空间 / 工单管理</Text>
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            flexWrap: 'wrap',
            gap: 16,
          }}
        >
          <div>
            <Title level={2}>工单管理</Title>
            <Text type="secondary">
              {roleNames[user?.role || 'customer']} · 共 {tickets.length} 条
            </Text>
          </div>

          <Space>
            <Button onClick={() => void loadTickets()}>
              刷新列表
            </Button>
            <Button
              type="primary"
              onClick={() => setCreateOpen(true)}
            >
              创建工单
            </Button>
          </Space>
        </div>
      </div>

      <Card bordered={false}>
        <Space
          wrap
          style={{ width: '100%', marginBottom: 20 }}
        >
          <Input.Search
            placeholder="搜索工单标题或编号"
            allowClear
            value={searchText}
            onChange={(event) => setSearchText(event.target.value)}
            style={{ width: 260 }}
          />

          <Select
            value={statusFilter}
            onChange={setStatusFilter}
            style={{ width: 150 }}
            options={[
              { label: '全部状态', value: 'all' },
              { label: '待处理', value: 'open' },
              { label: '处理中', value: 'in_progress' },
              { label: '已解决', value: 'resolved' },
              { label: '已关闭', value: 'closed' },
            ]}
          />
        </Space>

        <Table<Ticket>
          rowKey="id"
          columns={columns}
          dataSource={filteredTickets}
          loading={loading}
          scroll={{ x: 1050 }}
          pagination={{
            pageSize: 10,
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 条工单`,
          }}
          locale={{
            emptyText: <Empty description="暂无工单记录" />,
          }}
        />
      </Card>

      <Modal
        title="创建工单"
        open={createOpen}
        onCancel={() => setCreateOpen(false)}
        onOk={() => createForm.submit()}
        confirmLoading={createLoading}
        okText="提交工单"
        cancelText="取消"
        destroyOnHidden
      >
        <Form<CreateFormValues>
          form={createForm}
          layout="vertical"
          onFinish={(values) => void handleCreate(values)}
          initialValues={{ priority: 'normal' }}
        >
          <Form.Item
            label="工单标题"
            name="title"
            rules={[
              { required: true, message: '请输入工单标题' },
              { max: 100, message: '标题最多 100 个字符' },
            ]}
          >
            <Input placeholder="请输入工单标题" maxLength={100} />
          </Form.Item>

          <Form.Item
            label="问题描述"
            name="description"
            rules={[{ required: true, message: '请输入问题描述' }]}
          >
            <TextArea
              rows={5}
              placeholder="请详细描述遇到的问题"
              maxLength={5000}
              showCount
            />
          </Form.Item>

          <Form.Item
            label="优先级"
            name="priority"
            rules={[{ required: true, message: '请选择优先级' }]}
          >
            <Select
              options={[
                { label: '低', value: 'low' },
                { label: '普通', value: 'normal' },
                { label: '高', value: 'high' },
              ]}
            />
          </Form.Item>
        </Form>
      </Modal>

      <Drawer
        title={selectedTicket ? `工单详情 #${selectedTicket.id}` : '工单详情'}
        open={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        width={720}
        loading={detailLoading}
      >
        {selectedTicket && (
          <>
            <Title level={4}>{selectedTicket.title}</Title>

            <Space wrap style={{ marginBottom: 20 }}>
              <Tag color={priorityColors[selectedTicket.priority]}>
                优先级：{priorityLabels[selectedTicket.priority]}
              </Tag>
              <Tag color={statusColors[selectedTicket.status]}>
                {statusLabels[selectedTicket.status]}
              </Tag>
            </Space>

            <Descriptions bordered column={2} size="small">
              <Descriptions.Item label="工单编号">
                #{selectedTicket.id}
              </Descriptions.Item>
              <Descriptions.Item label="创建人 ID">
                {selectedTicket.customer_id}
              </Descriptions.Item>
              <Descriptions.Item label="客服 ID">
                {selectedTicket.assigned_to_id ?? '未分配'}
              </Descriptions.Item>
              <Descriptions.Item label="优先级">
                {priorityLabels[selectedTicket.priority]}
              </Descriptions.Item>
              <Descriptions.Item label="创建时间" span={2}>
                {formatDate(selectedTicket.created_at)}
              </Descriptions.Item>
              <Descriptions.Item label="更新时间" span={2}>
                {formatDate(selectedTicket.updated_at)}
              </Descriptions.Item>
            </Descriptions>

            <Divider>问题描述</Divider>
            <Card size="small">
              <Paragraph style={{ whiteSpace: 'pre-wrap', marginBottom: 0 }}>
                {selectedTicket.description}
              </Paragraph>
            </Card>

            {(canManageStatus || user?.role === 'admin') && (
              <>
                <Divider>工单操作</Divider>
                <Space wrap>
                  {canManageStatus &&
                    nextStatuses[selectedTicket.status] && (
                      <Button
                        type="primary"
                        onClick={() => void handleStatusUpdate()}
                      >
                        更新为：{statusLabels[nextStatuses[selectedTicket.status]!]}
                      </Button>
                    )}

                  {user?.role === 'admin' && (
                    <Button
                      onClick={() => {
                        setAgentId(selectedTicket.assigned_to_id)
                        setAssignOpen(true)
                      }}
                    >
                      分配客服
                    </Button>
                  )}
                </Space>
              </>
            )}

            <Divider>
              工单评论（{comments.length}）
            </Divider>

            {comments.length === 0 ? (
              <Empty
                image={Empty.PRESENTED_IMAGE_SIMPLE}
                description="暂无评论"
              />
            ) : (
              <List
                dataSource={comments}
                renderItem={(comment) => (
                  <List.Item key={comment.id}>
                    <div style={{ width: '100%' }}>
                      <Space style={{ marginBottom: 6 }}>
                        <Text strong>用户 #{comment.user_id}</Text>
                        <Text type="secondary">
                          {formatDate(comment.created_at)}
                        </Text>
                      </Space>
                      <Paragraph style={{ whiteSpace: 'pre-wrap', marginBottom: 0 }}>
                        {comment.content}
                      </Paragraph>
                    </div>
                  </List.Item>
                )}
              />
            )}

            <Divider />

            <Form<CommentFormValues>
              form={commentForm}
              layout="vertical"
              onFinish={(values) => void handleComment(values)}
            >
              <Form.Item
                name="content"
                label="发表新评论"
                rules={[
                  { required: true, message: '请输入评论内容' },
                  { max: 5000, message: '评论最多 5000 个字符' },
                ]}
              >
                <TextArea
                  rows={3}
                  placeholder="请输入评论内容..."
                  maxLength={5000}
                  showCount
                />
              </Form.Item>

              <Button
                type="primary"
                htmlType="submit"
                loading={commentLoading}
              >
                发表评论
              </Button>
            </Form>
          </>
        )}
      </Drawer>

      <Modal
        title="分配客服"
        open={assignOpen}
        onCancel={() => setAssignOpen(false)}
        onOk={() => void handleAssign()}
        confirmLoading={assignLoading}
        okText="确认分配"
        cancelText="取消"
        destroyOnHidden
      >
        <Text type="secondary">
          请输入已有客服账号的用户 ID。后端会校验该用户是否具有 agent 角色。
        </Text>

        <div style={{ marginTop: 16 }}>
          <InputNumber
            min={1}
            precision={0}
            value={agentId}
            onChange={(value) =>
              setAgentId(typeof value === 'number' ? value : null)
            }
            placeholder="客服用户 ID"
            style={{ width: '100%' }}
          />
        </div>
      </Modal>
    </div>
  )
}
