import http from './http'

export interface KnowledgeDocument {
  id: number
  title: string
  content: string
  source_name: string | null
  source_type: string
  status: string
  is_deleted: boolean
  created_by_id: number | null
  created_at: string
  updated_at: string
}

export interface KnowledgePayload {
  title: string
  content: string
  source_name: string | null
  source_type: string
}

export interface KnowledgeIndexResult {
  document_id: number
  chunk_count: number
  status: string
}

export async function getKnowledgeDocuments(params?: {
  status?: string
  include_deleted?: boolean
  skip?: number
  limit?: number
}) {
  const response = await http.get<KnowledgeDocument[]>(
    '/api/v1/knowledge-documents',
    { params },
  )
  return response.data
}

export async function createKnowledgeDocument(data: KnowledgePayload) {
  const response = await http.post<KnowledgeDocument>(
    '/api/v1/knowledge-documents',
    data,
  )
  return response.data
}

export async function updateKnowledgeDocument(
  id: number,
  data: Partial<KnowledgePayload>,
) {
  const response = await http.put<KnowledgeDocument>(
    `/api/v1/knowledge-documents/${id}`,
    data,
  )
  return response.data
}

export async function indexKnowledgeDocument(id: number) {
  const response = await http.post<KnowledgeIndexResult>(
    `/api/v1/knowledge-documents/${id}/index`,
  )
  return response.data
}

export async function publishKnowledgeDocument(id: number) {
  const response = await http.post(
    `/api/v1/knowledge-documents/${id}/publish`,
  )
  return response.data
}

export async function deleteKnowledgeDocument(id: number) {
  const response = await http.delete(
    `/api/v1/knowledge-documents/${id}`,
  )
  return response.data
}
