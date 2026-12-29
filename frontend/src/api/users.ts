import http from './http'

export interface ManagedUser {
  id: number
  username: string
  email: string
  role: 'admin' | 'agent' | 'customer'
  phone: string | null
}

export interface CreateUserPayload {
  username: string
  email: string
  password: string
  phone: string | null
}

export async function getUsers(params?: {
  skip?: number
  limit?: number
}) {
  const response = await http.get<ManagedUser[]>(
    '/api/v1/users/',
    { params },
  )
  return response.data
}

export async function createUser(data: CreateUserPayload) {
  const response = await http.post<ManagedUser>(
    '/api/v1/users/',
    data,
  )
  return response.data
}

export async function updateUserRole(
  userId: number,
  role: ManagedUser['role'],
) {
  const response = await http.patch<ManagedUser>(
    `/api/v1/users/${userId}/role`,
    { role },
  )
  return response.data
}
