import http from './http'

export type TicketPriority = 'low' | 'normal' | 'high'
export type TicketStatus = 'open' | 'in_progress' | 'resolved' | 'closed'

export interface Ticket {
  id: number
  title: string
  description: string
  priority: TicketPriority
  status: TicketStatus
  customer_id: number
  assigned_to_id: number | null
  created_at: string
  updated_at: string
}

export interface TicketComment {
  id: number
  ticket_id: number
  user_id: number
  content: string
  created_at: string
}

export interface TicketCreatePayload {
  title: string
  description: string
  priority: TicketPriority
}

export async function getTickets(role: string | undefined): Promise<Ticket[]> {
  const path =
    role === 'admin'
      ? '/api/v1/tickets/all'
      : role === 'agent'
        ? '/api/v1/tickets/assigned'
        : '/api/v1/tickets/'

  const response = await http.get<Ticket[]>(path)
  return response.data
}

export async function getTicket(ticketId: number): Promise<Ticket> {
  const response = await http.get<Ticket>(`/api/v1/tickets/${ticketId}`)
  return response.data
}

export async function createTicket(
  payload: TicketCreatePayload,
): Promise<Ticket> {
  const response = await http.post<Ticket>('/api/v1/tickets/', payload)
  return response.data
}

export async function updateTicketStatus(
  ticketId: number,
  status: TicketStatus,
): Promise<Ticket> {
  const response = await http.patch<Ticket>(
    `/api/v1/tickets/${ticketId}/status`,
    { status },
  )
  return response.data
}

export async function assignTicket(
  ticketId: number,
  agentId: number,
): Promise<Ticket> {
  const response = await http.patch<Ticket>(
    `/api/v1/tickets/${ticketId}/assign`,
    { agent_id: agentId },
  )
  return response.data
}

export async function getTicketComments(
  ticketId: number,
): Promise<TicketComment[]> {
  const response = await http.get<TicketComment[]>(
    `/api/v1/tickets/${ticketId}/comments`,
  )
  return response.data
}

export async function createTicketComment(
  ticketId: number,
  content: string,
): Promise<TicketComment> {
  const response = await http.post<TicketComment>(
    `/api/v1/tickets/${ticketId}/comments`,
    { content },
  )
  return response.data
}
