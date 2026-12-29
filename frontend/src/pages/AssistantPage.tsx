import { useCallback, useEffect, useRef, useState } from 'react'
import {
  Alert,
  Button,
  Card,
  Empty,
  Input,
  Modal,
  Popconfirm,
  Space,
  Spin,
  Tag,
  Tooltip,
  Typography,
  message,
} from 'antd'
import {
  DeleteOutlined,
  EditOutlined,
  MessageOutlined,
  PlusOutlined,
  RobotOutlined,
  SendOutlined,
  UserOutlined,
} from '@ant-design/icons'
import {
  deleteConversation,
  getConversationMessages,
  getConversations,
  renameConversation,
  sendAgentMessage,
  type Conversation,
  type ConversationMessage,
  type KnowledgeSource,
} from '../api/assistant'

const { Text, Title, Paragraph } = Typography
const { TextArea } = Input

function formatTime(value: string) {
  return new Date(value).toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

function AssistantPage() {
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [messages, setMessages] = useState<ConversationMessage[]>([])
  const [input, setInput] = useState('')
  const [loadingList, setLoadingList] = useState(true)
  const [loadingMessages, setLoadingMessages] = useState(false)
  const [sending, setSending] = useState(false)
  const [sources, setSources] = useState<KnowledgeSource[]>([])
  const [renameOpen, setRenameOpen] = useState(false)
  const [renameValue, setRenameValue] = useState('')
  const [renamingId, setRenamingId] = useState<number | null>(null)
  const [actionLoading, setActionLoading] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)

  const refreshConversations = useCallback(async () => {
    const data = await getConversations()
    setConversations(data)
    return data
  }, [])

  const loadMessages = useCallback(async (id: number) => {
    setLoadingMessages(true)
    try {
      const data = await getConversationMessages(id)
      setMessages(data)
    } finally {
      setLoadingMessages(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    getConversations()
      .then((data) => {
        if (active) setConversations(data)
      })
      .catch(() => {
        if (active) message.error('加载历史会话失败')
      })
      .finally(() => {
        if (active) setLoadingList(false)
      })

    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, sending])

  const selectConversation = async (id: number) => {
    if (sending || loadingMessages) return
    setSelectedId(id)
    setSources([])
    try {
      await loadMessages(id)
    } catch {
      message.error('加载对话消息失败')
    }
  }

  const startNewConversation = () => {
    if (sending) return
    setSelectedId(null)
    setMessages([])
    setSources([])
    setInput('')
  }

  const handleSend = async () => {
    const content = input.trim()
    if (!content || sending) return

    if (content.length > 4000) {
      message.warning('消息不能超过 4000 个字符')
      return
    }

    setInput('')
    setSending(true)

    const previousMessages = messages
    const optimisticMessage: ConversationMessage = {
      id: -Date.now(),
      conversation_id: selectedId ?? 0,
      role: 'user',
      content,
      tool_calls: null,
      tool_call_id: null,
      name: null,
      created_at: new Date().toISOString(),
    }

    setMessages((current) => [...current, optimisticMessage])
    setSources([])

    try {
      const result = await sendAgentMessage(content, selectedId ?? undefined)
      setSelectedId(result.conversation_id)
      setSources(result.sources ?? [])

      const [history] = await Promise.all([
        getConversationMessages(result.conversation_id),
        refreshConversations(),
      ])
      setMessages(history)
    } catch (error: unknown) {
      setMessages(previousMessages)
      const detail =
        (error as { response?: { data?: { detail?: string } } })
          .response?.data?.detail
      message.error(detail || '消息发送失败，请稍后重试')
    } finally {
      setSending(false)
    }
  }

  const openRename = (conversation: Conversation) => {
    setRenamingId(conversation.id)
    setRenameValue(conversation.title)
    setRenameOpen(true)
  }

  const handleRename = async () => {
    const title = renameValue.trim()
    if (!title || title.length > 200 || renamingId === null) {
      message.warning('标题长度必须为 1 至 200 个字符')
      return
    }

    setActionLoading(true)
    try {
      await renameConversation(renamingId, title)
      await refreshConversations()
      setRenameOpen(false)
      message.success('会话标题已更新')
    } catch {
      message.error('修改会话标题失败')
    } finally {
      setActionLoading(false)
    }
  }

  const handleDelete = async (id: number) => {
    try {
      await deleteConversation(id)
      setConversations((current) => current.filter((item) => item.id !== id))

      if (selectedId === id) {
        setSelectedId(null)
        setMessages([])
        setSources([])
      }
      message.success('会话已删除')
    } catch {
      message.error('删除会话失败')
    }
  }

  const renderToolCalls = (item: ConversationMessage) => {
    if (!item.tool_calls?.length) return null

    return (
      <Card
        size="small"
        style={{ marginTop: 10, background: '#f6f8fa' }}
        title={<Text type="secondary">工具调用记录</Text>}
      >
        {item.tool_calls.map((tool, index) => (
          <div key={tool.id || index} style={{ marginBottom: 8 }}>
            <Tag color="blue">
              {tool.function?.name || '工具'}
            </Tag>
            <Paragraph
              code
              copyable
              style={{ marginBottom: 0, whiteSpace: 'pre-wrap' }}
            >
              {tool.function?.arguments || '{}'}
            </Paragraph>
          </div>
        ))}
      </Card>
    )
  }

  const renderMessage = (item: ConversationMessage) => {
    const isUser = item.role === 'user'
    const isTool = item.role === 'tool'
    const isAssistant = item.role === 'assistant'

    if (isTool) {
      return (
        <Card
          key={item.id}
          size="small"
          style={{
            maxWidth: '85%',
            margin: '8px 0 8px 42px',
            background: '#f6f8fa',
          }}
        >
          <Space>
            <Tag color="purple">工具结果</Tag>
            <Text type="secondary">{item.name || '工具执行'}</Text>
          </Space>
          <Paragraph
            style={{
              margin: '8px 0 0',
              whiteSpace: 'pre-wrap',
              overflowWrap: 'anywhere',
            }}
          >
            {item.content || '无返回内容'}
          </Paragraph>
        </Card>
      )
    }

    return (
      <div
        key={item.id}
        style={{
          display: 'flex',
          justifyContent: isUser ? 'flex-end' : 'flex-start',
          gap: 10,
          marginBottom: 20,
          alignItems: 'flex-start',
        }}
      >
        {!isUser && (
          <RobotOutlined
            style={{
              fontSize: 22,
              color: '#1677ff',
              marginTop: 8,
            }}
          />
        )}

        <div
          style={{
            maxWidth: '82%',
            minWidth: 80,
            padding: '12px 16px',
            borderRadius: 12,
            background: isUser ? '#e6f4ff' : '#f5f5f5',
            overflowWrap: 'anywhere',
          }}
        >
          <Space style={{ marginBottom: 6 }}>
            <Text strong>
              {isUser ? '我' : 'SupportFlow AI'}
            </Text>
            <Text type="secondary" style={{ fontSize: 11 }}>
              {formatTime(item.created_at)}
            </Text>
          </Space>

          <Paragraph
            style={{
              marginBottom: 0,
              whiteSpace: 'pre-wrap',
              lineHeight: 1.8,
            }}
          >
            {item.content || (isAssistant ? '（工具调用）' : '')}
          </Paragraph>

          {renderToolCalls(item)}
        </div>

        {isUser && (
          <UserOutlined
            style={{ fontSize: 22, color: '#1677ff', marginTop: 8 }}
          />
        )}
      </div>
    )
  }

  return (
    <div className="dashboard-page">
      <div className="page-heading">
        <Text type="secondary">工作空间 / AI 智能助手</Text>
        <Title level={2}>AI 智能助手</Title>
        <Text type="secondary">
          支持智能问答、工单查询、知识库检索和历史会话管理。
        </Text>
      </div>

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: '280px minmax(0, 1fr)',
          gap: 16,
          height: 'calc(100vh - 190px)',
          minHeight: 520,
        }}
      >
        <Card
          bordered={false}
          style={{ height: '100%', overflow: 'hidden' }}
          styles={{ body: { height: '100%', padding: 12 } }}
        >
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              marginBottom: 12,
            }}
          >
            <Text strong>历史会话</Text>
            <Tooltip title="新建对话">
              <Button
                type="primary"
                icon={<PlusOutlined />}
                size="small"
                onClick={startNewConversation}
                disabled={sending}
              >
                新建
              </Button>
            </Tooltip>
          </div>

          <div style={{ height: 'calc(100% - 42px)', overflowY: 'auto' }}>
            {loadingList ? (
              <div style={{ textAlign: 'center', padding: 30 }}>
                <Spin />
              </div>
            ) : conversations.length === 0 ? (
              <Empty
                image={Empty.PRESENTED_IMAGE_SIMPLE}
                description="暂无历史会话"
              />
            ) : (
              conversations.map((conversation) => (
                <div
                  key={conversation.id}
                  onClick={() => selectConversation(conversation.id)}
                  style={{
                    padding: '11px 9px',
                    marginBottom: 6,
                    borderRadius: 8,
                    cursor: sending ? 'not-allowed' : 'pointer',
                    background:
                      selectedId === conversation.id ? '#e6f4ff' : '#fff',
                    border:
                      selectedId === conversation.id
                        ? '1px solid #91caff'
                        : '1px solid #f0f0f0',
                  }}
                >
                  <div
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      gap: 4,
                    }}
                  >
                    <Text
                      ellipsis
                      strong={selectedId === conversation.id}
                      style={{ maxWidth: 175 }}
                    >
                      <MessageOutlined style={{ marginRight: 6 }} />
                      {conversation.title || '新对话'}
                    </Text>

                    <Space size={0}>
                      <Tooltip title="重命名">
                        <Button
                          type="text"
                          size="small"
                          icon={<EditOutlined />}
                          onClick={(event) => {
                            event.stopPropagation()
                            openRename(conversation)
                          }}
                        />
                      </Tooltip>
                      <Popconfirm
                        title="删除这个会话？"
                        description="删除后无法恢复，会同时删除其中的消息。"
                        onConfirm={(event) => {
                          event?.stopPropagation()
                          void handleDelete(conversation.id)
                        }}
                        onCancel={(event) => event?.stopPropagation()}
                        okText="删除"
                        cancelText="取消"
                      >
                        <Button
                          type="text"
                          danger
                          size="small"
                          icon={<DeleteOutlined />}
                          onClick={(event) => event.stopPropagation()}
                        />
                      </Popconfirm>
                    </Space>
                  </div>
                  <Text type="secondary" style={{ fontSize: 11 }}>
                    {formatTime(conversation.updated_at)}
                  </Text>
                </div>
              ))
            )}
          </div>
        </Card>

        <Card
          bordered={false}
          style={{
            height: '100%',
            display: 'flex',
            flexDirection: 'column',
            overflow: 'hidden',
          }}
          styles={{
            body: {
              height: '100%',
              display: 'flex',
              flexDirection: 'column',
              padding: 16,
              minHeight: 0,
            },
          }}
        >
          <div
            style={{
              paddingBottom: 12,
              borderBottom: '1px solid #f0f0f0',
              marginBottom: 14,
            }}
          >
            <Space>
              <RobotOutlined style={{ fontSize: 22, color: '#1677ff' }} />
              <Text strong>SupportFlow AI</Text>
              <Tag color="success">在线</Tag>
            </Space>
          </div>

          <div style={{ flex: 1, overflowY: 'auto', minHeight: 0, padding: 4 }}>
            {loadingMessages ? (
              <div style={{ textAlign: 'center', padding: 40 }}>
                <Spin tip="正在加载消息..." />
              </div>
            ) : messages.length === 0 ? (
              <Empty
                image={Empty.PRESENTED_IMAGE_SIMPLE}
                description={
                  <div>
                    <Title level={5}>你好，我是 SupportFlow AI</Title>
                    <Text type="secondary">
                      你可以询问工单进度、查询工单评论，或提出知识库相关问题。
                    </Text>
                  </div>
                }
              />
            ) : (
              messages.map(renderMessage)
            )}

            {sending && (
              <div style={{ display: 'flex', gap: 10, padding: 10 }}>
                <RobotOutlined style={{ fontSize: 22, color: '#1677ff' }} />
                <Spin size="small" />
                <Text type="secondary">AI 正在思考...</Text>
              </div>
            )}

            <div ref={bottomRef} />
          </div>

          {sources.length > 0 && (
            <Alert
              type="info"
              showIcon
              style={{ margin: '10px 0' }}
              message="本次回答参考了知识库资料"
              description={
                <Space direction="vertical" size={4}>
                  {sources.map((source) => (
                    <Text key={source.chunk_id} style={{ fontSize: 12 }}>
                      {source.title}
                      {source.source_name ? `（${source.source_name}）` : ''}
                      {' · '}
                      相似度 {(source.similarity * 100).toFixed(1)}%
                    </Text>
                  ))}
                </Space>
              }
            />
          )}

          <div
            style={{
              borderTop: '1px solid #f0f0f0',
              paddingTop: 12,
              marginTop: 8,
            }}
          >
            <TextArea
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onPressEnter={(event) => {
                if (!event.shiftKey) {
                  event.preventDefault()
                  void handleSend()
                }
              }}
              placeholder="请输入问题，Enter 发送，Shift + Enter 换行（最多 4000 字）"
              autoSize={{ minRows: 2, maxRows: 5 }}
              maxLength={4000}
              disabled={sending}
            />
            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                marginTop: 8,
              }}
            >
              <Text type="secondary" style={{ fontSize: 12 }}>
                AI 回复由模型生成，请核对重要业务信息。
              </Text>
              <Button
                type="primary"
                icon={<SendOutlined />}
                loading={sending}
                disabled={!input.trim() || sending}
                onClick={() => void handleSend()}
              >
                发送
              </Button>
            </div>
          </div>
        </Card>
      </div>

      <Modal
        title="重命名会话"
        open={renameOpen}
        onCancel={() => setRenameOpen(false)}
        onOk={() => void handleRename()}
        confirmLoading={actionLoading}
        okText="保存"
        cancelText="取消"
      >
        <Input
          value={renameValue}
          onChange={(event) => setRenameValue(event.target.value)}
          maxLength={200}
          showCount
          onPressEnter={() => void handleRename()}
          placeholder="请输入会话标题"
        />
      </Modal>
    </div>
  )
}

export default AssistantPage
