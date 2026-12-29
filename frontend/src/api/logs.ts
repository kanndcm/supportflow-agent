import http from './http'

export interface AgentToolLog {
  id: number
  user_id: number | null
  tool_name: string
  arguments: Record<string, unknown>
  success: boolean
  result: Record<string, unknown> | null
  error_message: string | null
  duration_ms: number
  created_at: string
}

export async function getAgentToolLogs(params?: {
  tool_name?: string
  success?: boolean
  limit?: number
}) {
  const response = await http.get<AgentToolLog[]>(
    '/api/v1/agent/tool-logs',
    { params },
  )
  return response.data
}
