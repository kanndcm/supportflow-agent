import http from './http'

export interface Conversation {
  id: number
  user_id: number
  title: string
  created_at: string
  updated_at: string
}

export interface ConversationMessage {
  id: number
  conversation_id: number
  role: string
  content: string | null
  tool_calls: Array<{
    id?: string
    type?: string
    function?: {
      name?: string
      arguments?: string
    }
  }> | null
  tool_call_id: string | null
  name: string | null
  created_at: string
}

export interface KnowledgeSource {
  document_id: number
  chunk_id: number
  title: string
  source_name: string | null
  chunk_index: number
  similarity: number
}

export interface AgentChatResponse {
  reply: string
  conversation_id: number
  sources: KnowledgeSource[]
}

export async function getConversations() {
  const response = await http.get<Conversation[]>('/api/v1/conversations', {
    params: { skip: 0, limit: 100 },
  })
  return response.data
}

export async function getConversationMessages(id: number) {
  const response = await http.get<ConversationMessage[]>(
    `/api/v1/conversations/${id}/messages`,
  )
  return response.data
}

export async function sendAgentMessage(
  message: string,
  conversationId?: number,
) {
  const response = await http.post<AgentChatResponse>(
    '/api/v1/agent/chat',
    {
      message,
      conversation_id: conversationId ?? null,
    },
  )
  return response.data
}

export async function renameConversation(id: number, title: string) {
  const response = await http.patch<Conversation>(
    `/api/v1/conversations/${id}`,
    { title },
  )
  return response.data
}

export async function deleteConversation(id: number) {
  await http.delete(`/api/v1/conversations/${id}`)
}
