const API_URL = import.meta.env.VITE_API_URL

// fetch() only rejects on network errors, so also throw on 4xx/5xx responses.
export async function api(path, { body, ...options } = {}) {
    const res = await fetch(`${API_URL}${path}`, {
        ...options,
        headers: body ? { 'Content-Type': 'application/json' } : undefined,
        body: body ? JSON.stringify(body) : undefined,
    })
    const data = await res.json().catch(() => null)
    if (!res.ok) {
        // FastAPI validation errors come back as { detail: [{ msg }] }
        const detail = Array.isArray(data?.detail) ? data.detail.map(d => d.msg).join(', ') : data?.detail
        throw new Error(detail || `Request failed (${res.status})`)
    }
    return data
}
