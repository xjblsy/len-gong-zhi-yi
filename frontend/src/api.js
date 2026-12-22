const BASE = import.meta.env.VITE_API_BASE || ''

export function getToken() {
  return localStorage.getItem('token') || ''
}

export async function api(path, { method = 'GET', body, form } = {}) {
  const headers = {}
  const t = getToken()
  if (t) headers.Authorization = 'Bearer ' + t
  let payload
  if (form) {
    payload = form
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }
  const res = await fetch(BASE + '/api' + path, { method, headers, body: payload })
  let data = null
  try {
    data = await res.json()
  } catch (e) {
    /* 非 JSON 响应 */
  }
  if (res.status === 401) {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    if (!location.hash.includes('login')) location.hash = '#/login'
  }
  if (!res.ok) throw new Error((data && data.detail) || '请求失败，请稍后再试')
  return data
}

export async function downloadFile(path, filename) {
  const headers = {}
  const t = getToken()
  if (t) headers.Authorization = 'Bearer ' + t
  const res = await fetch(BASE + '/api' + path, { headers })
  if (!res.ok) {
    let detail = '下载失败'
    try {
      const data = await res.json()
      detail = data.detail || detail
    } catch (e) {
      /* 非 JSON */
    }
    throw new Error(detail)
  }
  const blob = await res.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

export function fmtTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  if (isNaN(d.getTime())) return ''
  const pad = (n) => String(n).padStart(2, '0')
  const now = new Date()
  const md = `${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
  const hm = `${pad(d.getHours())}:${pad(d.getMinutes())}`
  return d.getFullYear() !== now.getFullYear() ? `${d.getFullYear()}-${md} ${hm}` : `${md} ${hm}`
}

export function fmtFull(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  if (isNaN(d.getTime())) return ''
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}
