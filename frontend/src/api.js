async function request(path, options = {}) {
  let response
  try {
    response = await fetch(`/api${path}`, options)
  } catch {
    throw new Error('network')
  }
  if (response.status === 204) return null

  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const message = typeof data?.detail === 'string' ? data.detail : null
    throw new Error(message || `Request failed (${response.status})`)
  }
  return data
}

function sendJson(path, body) {
  return request(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export const api = {
  getStatus: () => request('/status'),

  getDocuments: () => request('/documents'),
  uploadDocument: (file) => {
    const form = new FormData()
    form.append('file', file)
    return request('/documents', { method: 'POST', body: form })
  },
  reindexDocument: (id) => request(`/documents/${id}/reindex`, { method: 'POST' }),
  createOverview: (id, language) => sendJson(`/documents/${id}/overview`, { language }),
  deleteDocument: (id) => request(`/documents/${id}`, { method: 'DELETE' }),
  documentUrl: (id, page) => `/api/documents/${id}/file#page=${page}`,

  getConversations: () => request('/conversations'),
  createConversation: (title) => sendJson('/conversations', { title }),
  deleteConversation: (id) => request(`/conversations/${id}`, { method: 'DELETE' }),
  getMessages: (id) => request(`/conversations/${id}/messages`),
  askQuestion: (id, question, documentIds) =>
    sendJson(`/conversations/${id}/messages`, { question, document_ids: documentIds }),
}
