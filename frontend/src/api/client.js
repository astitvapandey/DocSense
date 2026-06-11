// generate a unique session ID for this browser session
// each page load gets a fresh isolated document store
const SESSION_ID = crypto.randomUUID()

import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const client = axios.create({
    baseURL: API_BASE,
    headers: {
        'Content-Type': 'application/json',
    },
    timeout: 60000, // 60 seconds - LLM generation can be slow
})

export const queryDocuments = async (question, topK = null, topN = null, provider = null) => {
    const response = await client.post('/api/v1/query', {
        question,
        top_k: topK,
        top_n: topN,
        provider: provider,
        session_id: SESSION_ID
    })
    return response.data
}

export const ingestFile = async (file) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('session_id', SESSION_ID)
    const response = await client.post('/api/v1/ingest/file', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
}

export const getStats = async () => {
    const response = await client.get('/api/v1/metrics/stats')
    return response.data
}