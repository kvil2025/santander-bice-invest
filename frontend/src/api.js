const BASE = '/api'

// Client-only localStorage keys (stored strictly on the user's own PC/device, NEVER on Vercel)
const AI_STORAGE_KEY = 'aurea_byok_ai_config_v1'
const PORTFOLIO_STORAGE_KEY = 'aurea_private_portfolio_v1'
const PREDICTIONS_STORAGE_KEY = 'aurea_monthly_predictions_v1'
const CHAT_STORAGE_KEY = 'aurea_copilot_chat_v1'

export function getLocalAiConfig() {
  try {
    const raw = localStorage.getItem(AI_STORAGE_KEY)
    if (!raw) return { provider: 'gemini', model: 'gemini-2.5-flash', apiKey: '' }
    const parsed = JSON.parse(raw)
    return {
      provider: parsed.provider || 'gemini',
      model: parsed.model || 'gemini-2.5-flash',
      apiKey: parsed.apiKey || '',
    }
  } catch {
    return { provider: 'gemini', model: 'gemini-2.5-flash', apiKey: '' }
  }
}

export function saveLocalAiConfig(cfg) {
  localStorage.setItem(
    AI_STORAGE_KEY,
    JSON.stringify({
      provider: cfg.provider || 'gemini',
      model: cfg.model || '',
      apiKey: (cfg.apiKey || '').trim(),
    })
  )
}

export function clearLocalAiConfig() {
  localStorage.removeItem(AI_STORAGE_KEY)
}

export function getLocalPortfolio() {
  try {
    const raw = localStorage.getItem(PORTFOLIO_STORAGE_KEY)
    return raw ? JSON.parse(raw) : []
  } catch {
    return []
  }
}

export function saveLocalPortfolio(items) {
  localStorage.setItem(PORTFOLIO_STORAGE_KEY, JSON.stringify(items))
}

export function getLocalPredictions() {
  try {
    const raw = localStorage.getItem(PREDICTIONS_STORAGE_KEY)
    return raw ? JSON.parse(raw) : []
  } catch {
    return []
  }
}

export function saveLocalPredictions(items) {
  localStorage.setItem(PREDICTIONS_STORAGE_KEY, JSON.stringify(items))
}

export function getLocalChat() {
  try {
    const raw = localStorage.getItem(CHAT_STORAGE_KEY)
    return raw ? JSON.parse(raw) : []
  } catch {
    return []
  }
}

export function saveLocalChat(items) {
  localStorage.setItem(CHAT_STORAGE_KEY, JSON.stringify(items.slice(-30)))
}

function aiHeaders() {
  const ai = getLocalAiConfig()
  if (!ai.apiKey) return {}
  return {
    'X-AI-Provider': ai.provider,
    'X-AI-Model': ai.model,
    'X-AI-Key': ai.apiKey,
  }
}

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  })
  if (!res.ok) {
    let msg = `Error HTTP ${res.status}`
    try {
      const data = await res.json()
      msg = data.detail || msg
    } catch {
      // ignore
    }
    throw new Error(msg)
  }
  return res.json()
}

export const api = {
  health: () => request('/health'),
  overview: () => request('/overview'),
  macro: () => request('/macro'),
  featuredStocks: () => request('/stocks/featured'),
  searchStocks: (q) => request(`/stocks/search?q=${encodeURIComponent(q)}`),
  batchQuotes: (tickers) => request('/stocks/quotes', { method: 'POST', body: JSON.stringify({ tickers }) }),
  stockChart: (ticker, range = '1y', interval = '1wk') =>
    request(`/stocks/${encodeURIComponent(ticker)}/chart?range=${range}&interval=${interval}`),
  stockProfile: (ticker) => request(`/stocks/${encodeURIComponent(ticker)}/profile`),
  recalculateDcf: (payload) => request('/analysis/dcf', { method: 'POST', body: JSON.stringify(payload) }),
  runAnalysis: (payload) =>
    request('/analysis/run', {
      method: 'POST',
      headers: payload.use_ai ? aiHeaders() : {},
      body: JSON.stringify(payload),
    }),
  chat: (payload) =>
    request('/chat', {
      method: 'POST',
      headers: aiHeaders(),
      body: JSON.stringify(payload),
    }),
  generatePrediction: (payload) =>
    request('/predictions/generate', {
      method: 'POST',
      headers: aiHeaders(),
      body: JSON.stringify(payload),
    }),
  communityPulse: () => request('/community/pulse'),
  triggerCloudVerify: () => request('/cron/verify-predictions', { method: 'POST' }),
  listFunds: ({ bank = 'all', asset_class = 'all', q = '', refresh = false } = {}) => {
    const params = new URLSearchParams()
    if (bank && bank !== 'all') params.set('bank', bank)
    if (asset_class && asset_class !== 'all') params.set('asset_class', asset_class)
    if (q) params.set('q', q)
    if (refresh) params.set('refresh', 'true')
    return request(`/funds?${params.toString()}`)
  },
  evaluateFund: (payload) => request('/funds/evaluate', { method: 'POST', body: JSON.stringify(payload) }),
}

export function fmtPrice(val, currency = 'CLP') {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return 'N/D'
  const num = Number(val)
  if (currency === 'CLP') {
    return `$${num.toLocaleString('es-CL', { minimumFractionDigits: num < 1000 ? 2 : 0, maximumFractionDigits: num < 1000 ? 2 : 0 })} CLP`
  }
  return `$${num.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ${currency}`
}

export function fmtCompact(val, currency = '') {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return 'N/D'
  const num = Number(val)
  const abs = Math.abs(num)
  const sign = num < 0 ? '-' : ''
  let str
  if (abs >= 1e12) str = `${sign}${(abs / 1e12).toFixed(2)}T`
  else if (abs >= 1e9) str = `${sign}${(abs / 1e9).toFixed(2)}B`
  else if (abs >= 1e6) str = `${sign}${(abs / 1e6).toFixed(2)}M`
  else str = num.toLocaleString('es-CL', { maximumFractionDigits: 2 })
  return currency ? `${str} ${currency}` : str
}

export function fmtPct(val, withSign = false) {
  if (val === null || val === undefined || Number.isNaN(Number(val))) return 'N/D'
  const num = Number(val)
  const sign = withSign && num > 0 ? '+' : ''
  return `${sign}${num.toFixed(2)}%`
}
