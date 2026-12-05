// Thin fetch wrapper for the Quickmind FastAPI backend.
const TOKEN_KEY = 'quickmind_token'

function readToken() {
    try {
        return localStorage.getItem(TOKEN_KEY)
    } catch {
        return null
    }
}

export function getToken() {
    return readToken()
}

export function setToken(token) {
    try {
        if (token) localStorage.setItem(TOKEN_KEY, token)
        else localStorage.removeItem(TOKEN_KEY)
    } catch {
        // Storage unavailable (private mode etc.) — session lasts for this page only.
    }
}

export class ApiError extends Error {
    constructor(message, status, data) {
        super(message)
        this.name = 'ApiError'
        this.status = status
        this.data = data
    }
}

function errorMessage(data, fallback) {
    const detail = data?.detail
    if (typeof detail === 'string') return detail
    // FastAPI validation errors: [{ loc, msg, ... }]
    if (Array.isArray(detail) && detail.length) {
        return detail.map(d => d.msg?.replace(/^Value error, /, '')).filter(Boolean).join('. ') || fallback
    }
    return data?.error || fallback
}

async function request(method, path, body) {
    const headers = { Accept: 'application/json' }
    const token = readToken()
    if (token) headers.Authorization = `Bearer ${token}`
    if (body !== undefined) headers['Content-Type'] = 'application/json'

    let response
    try {
        response = await fetch(`/api${path}`, {
            method,
            headers,
            body: body !== undefined ? JSON.stringify(body) : undefined,
        })
    } catch (err) {
        throw new ApiError('Network error — please check your connection.', 0, null)
    }

    const data = await response.json().catch(() => null)
    if (!response.ok) {
        throw new ApiError(errorMessage(data, `Request failed (${response.status})`), response.status, data)
    }
    return data
}

export const api = {
    get: (path) => request('GET', path),
    post: (path, body) => request('POST', path, body ?? {}),
    put: (path, body) => request('PUT', path, body ?? {}),
}
