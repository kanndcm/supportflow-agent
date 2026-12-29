import { useCallback, useEffect, useState } from 'react'
import {
  Button,
  Card,
  Descriptions,
  Drawer,
  Input,
  Select,
  Space,
  Table,
  Tag,
  Typography,
  message,
} from 'antd'
import type { ColumnsType } from 'antd/es/table'
import {
  ReloadOutlined,
  SearchOutlined,
} from '@ant-design/icons'
import {
  getAgentToolLogs,
  type AgentToolLog,
} from '../api/logs'

const { Text, Title } = Typography

function LogsPage() {
  const [logs, setLogs] = useState<AgentToolLog[]>([])
  const [loading, setLoading] = useState(false)
  const [toolName, setToolName] = useState('')
  const [success, setSuccess] = useState<string | undefined>()
  const [selected, setSelected] = useState<AgentToolLog | null>(null)

  const loadLogs = useCallback(async () => {
    setLoading(true)
    try {
      const params: {
        tool_name?: string
        success?: boolean
        limit: number
      } = { limit: 200 }

      if (toolName.trim()) params.tool_name = toolName.trim()
      if (success !== undefined) params.success = success === 'true'

      const data = await getAgentToolLogs(params)
      setLogs(data)
    } catch {
      message.error('加载工具调用日志失败')
    } finally {
      setLoading(false)
    }
  }, [toolName, success])

  useEffect(() => {
    void loadLogs()
  }, [loadLogs])

  const columns: ColumnsType<AgentToolLog> = [
    {
      title: '日志 ID',
      dataIndex: 'id',
      key: 'id',
      width: 90,
    },
    {
      title: '工具名称',
      dataIndex: 'tool_name',
      key: 'tool_name',
      render: (value: string) => <Tag color="blue">{value}</Tag>,
    },
    {
      title: '用户 ID',
      dataIndex: 'user_id',
      key: 'user_id',
      width: 100,
      render: (value: number | null) => value ?? '已删除用户',
    },
    {
      title: '执行结果',
      dataIndex: 'success',
      key: 'success',
      width: 110,
      render: (value: boolean) => (
        <Tag color={value ? 'success' : 'error'}>
          {value ? '成功' : '失败'}
        </Tag>
      ),
    },
    {
      title: '耗时',
      dataIndex: 'duration_ms',
      key: 'duration_ms',
      width: 100,
      render: (value: number) => `${value} ms`,
    },
    {
      title: '调用时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 190,
      render: (value: string) => new Date(value).toLocaleString('zh-CN'),
    },
    {
      title: '操作',
      key: 'action',
      width: 100,
      render: (_: unknown, record: AgentToolLog) => (
        <Button type="link" onClick={() => setSelected(record)}>
          查看详情
        </Button>
      ),
    },
  ]

  return (
    <div className="dashboard-page">
      <div className="page-heading">
        <Text type="secondary">工作空间 / 工具调用日志</Text>
        <Title level={2}>工具调用日志</Title>
        <Text type="secondary">
          查看 Agent 工具执行记录、调用参数、执行结果和错误信息。
        </Text>
      </div>

      <Card bordered={false}>
        <Space wrap style={{ marginBottom: 16 }}>
          <Input
            value={toolName}
            onChange={(event) => setToolName(event.target.value)}
            onPressEnter={() => void loadLogs()}
            placeholder="工具名称，例如 get_ticket"
            prefix={<SearchOutlined />}
            allowClear
            style={{ width: 240 }}
          />

          <Select
            value={success}
            onChange={setSuccess}
            allowClear
            placeholder="全部执行结果"
            style={{ width: 150 }}
            options={[
              { label: '执行成功', value: 'true' },
              { label: '执行失败', value: 'false' },
            ]}
          />

          <Button
            type="primary"
            icon={<SearchOutlined />}
            onClick={() => void loadLogs()}
          >
            查询
          </Button>

          <Button
            icon={<ReloadOutlined />}
            onClick={() => {
              setToolName('')
              setSuccess(undefined)
            }}
          >
            重置筛选
          </Button>
        </Space>

        <Table
          rowKey="id"
          columns={columns}
          dataSource={logs}
          loading={loading}
          scroll={{ x: 950 }}
          pagination={{
            pageSize: 10,
            showSizeChanger: true,
            showTotal: (total) => `共 ${total} 条记录`,
          }}
          locale={{ emptyText: '暂无工具调用记录' }}
        />
      </Card>

      <Drawer
        title={`工具调用详情 #${selected?.id ?? ''}`}
        open={selected !== null}
        onClose={() => setSelected(null)}
        width={560}
      >
        {selected && (
          <Space direction="vertical" size="large" style={{ width: '100%' }}>
            <Descriptions bordered column={1} size="small">
              <Descriptions.Item label="工具名称">
                <Tag color="blue">{selected.tool_name}</Tag>
              </Descriptions.Item>
              <Descriptions.Item label="调用用户">
                {selected.user_id ?? '已删除用户'}
              </Descriptions.Item>
              <Descriptions.Item label="执行状态">
                <Tag color={selected.success ? 'success' : 'error'}>
                  {selected.success ? '成功' : '失败'}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="执行耗时">
                {selected.duration_ms} ms
              </Descriptions.Item>
              <Descriptions.Item label="调用时间">
                {new Date(selected.created_at).toLocaleString('zh-CN')}
              </Descriptions.Item>
            </Descriptions>

            <div>
              <Title level={5}>调用参数</Title>
              <pre
                style={{
                  padding: 12,
                  background: '#f5f5f5',
                  borderRadius: 8,
                  whiteSpace: 'pre-wrap',
                  overflowWrap: 'anywhere',
                }}
              >
                {JSON.stringify(selected.arguments, null, 2)}
              </pre>
            </div>

            <div>
              <Title level={5}>执行结果</Title>
              <pre
                style={{
                  padding: 12,
                  background: '#f5f5f5',
                  borderRadius: 8,
                  whiteSpace: 'pre-wrap',
                  overflowWrap: 'anywhere',
                }}
              >
                {selected.result
                  ? JSON.stringify(selected.result, null, 2)
                  : '无结果'}
              </pre>
            </div>

            {selected.error_message && (
              <div>
                <Title level={5}>错误信息</Title>
                <pre
                  style={{
                    padding: 12,
                    background: '#fff2f0',
                    borderRadius: 8,
                    whiteSpace: 'pre-wrap',
                    overflowWrap: 'anywhere',
                  }}
                >
                  {selected.error_message}
                </pre>
              </div>
            )}
          </Space>
        )}
      </Drawer>
    </div>
  )
}

export default LogsPage
