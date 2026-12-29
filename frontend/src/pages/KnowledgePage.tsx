import { useCallback, useEffect, useState } from 'react'
import {
  Alert,
  Button,
  Card,
  Form,
  Input,
  Modal,
  Popconfirm,
  Select,
  Space,
  Table,
  Tag,
  Typography,
  message,
} from 'antd'
import type { ColumnsType } from 'antd/es/table'
import {
  DeleteOutlined,
  EditOutlined,
  FileAddOutlined,
  ReloadOutlined,
  RocketOutlined,
  SearchOutlined,
} from '@ant-design/icons'
import {
  createKnowledgeDocument,
  deleteKnowledgeDocument,
  getKnowledgeDocuments,
  indexKnowledgeDocument,
  publishKnowledgeDocument,
  updateKnowledgeDocument,
  type KnowledgeDocument,
  type KnowledgePayload,
} from '../api/knowledge'

const { Text, Title } = Typography
const { TextArea } = Input

const statusLabels: Record<string, string> = {
  pending: '待处理',
  published: '已发布',
  archived: '已归档',
}

function KnowledgePage() {
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([])
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [filterStatus, setFilterStatus] = useState<string | undefined>()
  const [keyword, setKeyword] = useState('')
  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState<KnowledgeDocument | null>(null)
  const [form] = Form.useForm<KnowledgePayload>()

  const loadDocuments = useCallback(async () => {
    setLoading(true)
    try {
      const data = await getKnowledgeDocuments({
        status: filterStatus,
        include_deleted: false,
        skip: 0,
        limit: 200,
      })
      setDocuments(data)
    } catch {
      message.error('加载知识文档失败')
    } finally {
      setLoading(false)
    }
  }, [filterStatus])

  useEffect(() => {
    void loadDocuments()
  }, [loadDocuments])

  const openCreate = () => {
    setEditing(null)
    form.resetFields()
    form.setFieldsValue({ source_type: 'text' })
    setModalOpen(true)
  }

  const openEdit = (record: KnowledgeDocument) => {
    setEditing(record)
    form.setFieldsValue({
      title: record.title,
      content: record.content,
      source_name: record.source_name || '',
      source_type: record.source_type,
    })
    setModalOpen(true)
  }

  const handleSave = async () => {
    try {
      const values = await form.validateFields()
      setSaving(true)

      const payload: KnowledgePayload = {
        title: values.title.trim(),
        content: values.content.trim(),
        source_name: values.source_name?.trim() || null,
        source_type: values.source_type,
      }

      if (editing) {
        await updateKnowledgeDocument(editing.id, payload)
        message.success('文档已更新，原索引已失效，请重新建立索引')
      } else {
        await createKnowledgeDocument(payload)
        message.success('知识文档创建成功')
      }

      setModalOpen(false)
      await loadDocuments()
    } catch (error) {
      if (error && typeof error === 'object' && 'errorFields' in error) {
        return
      }
      message.error('保存知识文档失败')
    } finally {
      setSaving(false)
    }
  }

  const handleIndex = async (record: KnowledgeDocument) => {
    try {
      const result = await indexKnowledgeDocument(record.id)
      message.success(`索引建立成功，共生成 ${result.chunk_count} 个知识块`)
      await loadDocuments()
    } catch (error: unknown) {
      const detail = (
        error as { response?: { data?: { detail?: string } } }
      ).response?.data?.detail
      message.error(detail || '建立索引失败')
    }
  }

  const handlePublish = async (record: KnowledgeDocument) => {
    try {
      await publishKnowledgeDocument(record.id)
      message.success('文档发布成功')
      await loadDocuments()
    } catch (error: unknown) {
      const detail = (
        error as { response?: { data?: { detail?: string } } }
      ).response?.data?.detail
      message.error(detail || '发布失败，请确认文档已建立索引')
    }
  }

  const handleDelete = async (id: number) => {
    try {
      await deleteKnowledgeDocument(id)
      message.success('文档已软删除')
      await loadDocuments()
    } catch {
      message.error('删除文档失败')
    }
  }

  const filteredDocuments = documents.filter((item) => {
    const value = keyword.trim().toLowerCase()
    if (!value) return true
    return (
      item.title.toLowerCase().includes(value) ||
      (item.source_name || '').toLowerCase().includes(value)
    )
  })

  const columns: ColumnsType<KnowledgeDocument> = [
    {
      title: '文档标题',
      dataIndex: 'title',
      key: 'title',
      ellipsis: true,
      render: (value: string) => <Text strong>{value}</Text>,
    },
    {
      title: '来源',
      dataIndex: 'source_name',
      key: 'source_name',
      render: (value: string | null) => value || '未填写',
    },
    {
      title: '类型',
      dataIndex: 'source_type',
      key: 'source_type',
      width: 100,
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 110,
      render: (value: string) => (
        <Tag color={value === 'published' ? 'success' : value === 'archived' ? 'default' : 'processing'}>
          {statusLabels[value] || value}
        </Tag>
      ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 170,
      render: (value: string) => new Date(value).toLocaleString('zh-CN'),
    },
    {
      title: '操作',
      key: 'actions',
      width: 310,
      render: (_: unknown, record: KnowledgeDocument) => (
        <Space wrap size={4}>
          <Button
            size="small"
            icon={<EditOutlined />}
            onClick={() => openEdit(record)}
          >
            编辑
          </Button>
          <Button
            size="small"
            icon={<RocketOutlined />}
            onClick={() => void handleIndex(record)}
          >
            建索引
          </Button>
          <Popconfirm
            title="发布这份文档？"
            description="发布后，文档内容将参与知识库检索。"
            onConfirm={() => void handlePublish(record)}
            okText="发布"
            cancelText="取消"
            disabled={record.status === 'published'}
          >
            <Button
              size="small"
              type="primary"
              disabled={record.status === 'published'}
            >
              发布
            </Button>
          </Popconfirm>
          <Popconfirm
            title="确认删除文档？"
            description="这是软删除，文档将从正常列表中隐藏。"
            onConfirm={() => void handleDelete(record.id)}
            okText="删除"
            cancelText="取消"
          >
            <Button size="small" danger icon={<DeleteOutlined />}>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div className="dashboard-page">
      <div className="page-heading">
        <Text type="secondary">工作空间 / 知识库管理</Text>
        <Title level={2}>知识库管理</Title>
        <Text type="secondary">
          管理知识文档，建立向量索引并发布给 AI 助手检索。
        </Text>
      </div>

      <Alert
        type="info"
        showIcon
        message="文档发布流程"
        description="创建或编辑文档后，需要先建立 Embedding 向量索引，再发布。编辑文档会使旧索引失效，需要重新索引和发布。"
        style={{ marginBottom: 16 }}
      />

      <Card bordered={false}>
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            gap: 12,
            flexWrap: 'wrap',
            marginBottom: 16,
          }}
        >
          <Space wrap>
            <Input
              placeholder="搜索文档标题或来源"
              prefix={<SearchOutlined />}
              value={keyword}
              onChange={(event) => setKeyword(event.target.value)}
              allowClear
              style={{ width: 240 }}
            />
            <Select
              allowClear
              placeholder="全部状态"
              value={filterStatus}
              onChange={setFilterStatus}
              style={{ width: 140 }}
              options={[
                { label: '待处理', value: 'pending' },
                { label: '已发布', value: 'published' },
                { label: '已归档', value: 'archived' },
              ]}
            />
            <Button icon={<ReloadOutlined />} onClick={() => void loadDocuments()}>
              刷新
            </Button>
          </Space>

          <Button
            type="primary"
            icon={<FileAddOutlined />}
            onClick={openCreate}
          >
            新建文档
          </Button>
        </div>

        <Table
          rowKey="id"
          columns={columns}
          dataSource={filteredDocuments}
          loading={loading}
          scroll={{ x: 1050 }}
          pagination={{ pageSize: 10, showSizeChanger: true }}
          locale={{ emptyText: '暂无知识文档' }}
        />
      </Card>

      <Modal
        title={editing ? '编辑知识文档' : '新建知识文档'}
        open={modalOpen}
        onCancel={() => setModalOpen(false)}
        onOk={() => void handleSave()}
        confirmLoading={saving}
        width={760}
        okText="保存"
        cancelText="取消"
        destroyOnHidden
      >
        <Form
          form={form}
          layout="vertical"
          preserve={false}
          initialValues={{ source_type: 'text' }}
        >
          <Form.Item
            name="title"
            label="文档标题"
            rules={[
              { required: true, whitespace: true, message: '请输入文档标题' },
              { max: 200, message: '标题最多 200 个字符' },
            ]}
          >
            <Input maxLength={200} placeholder="例如：售后服务政策" />
          </Form.Item>

          <Form.Item name="source_name" label="来源名称">
            <Input maxLength={255} placeholder="例如：客服知识手册" />
          </Form.Item>

          <Form.Item
            name="source_type"
            label="来源类型"
            rules={[{ required: true, message: '请选择来源类型' }]}
          >
            <Select
              options={[
                { label: '文本', value: 'text' },
                { label: '网页', value: 'web' },
                { label: '文档', value: 'document' },
                { label: '其他', value: 'other' },
              ]}
            />
          </Form.Item>

          <Form.Item
            name="content"
            label="文档内容"
            rules={[
              { required: true, whitespace: true, message: '请输入文档内容' },
            ]}
          >
            <TextArea
              rows={12}
              placeholder="请输入需要加入知识库的完整内容..."
            />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}

export default KnowledgePage
