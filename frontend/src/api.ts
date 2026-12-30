const SERVER_ERROR = "Can't reach the server. Try again."

async function sendRequest(url: string, options: RequestInit) {
  let response
  try {
    response = await fetch(url, options)
  } catch {
    throw new Error(SERVER_ERROR)
  }

  if (response.status >= 500) {
    throw new Error(SERVER_ERROR)
  }

  // 204 means it worked, but there is nothing to read
  if (response.status === 204) {
    return null
  }

  const data = await response.json()

  if (response.status === 401) {
    localStorage.removeItem('token')
  }
  if (response.status === 422) {
    throw new Error('Please check the details you entered')
  }
  if (!response.ok) {
    throw new Error(data.detail)
  }

  return data
}

export function registerUser(fullName: string, email: string, password: string) {
  return sendRequest('/api/auth/register', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ full_name: fullName, email, password }),
  })
}

export async function loginUser(email: string, password: string) {
  const data = await sendRequest('/api/auth/login', {
    method: 'POST',
    body: new URLSearchParams({ username: email, password }),
  })
  localStorage.setItem('token', data.access_token)
}

export function getProfile() {
  const token = localStorage.getItem('token')
  return sendRequest('/api/auth/me', {
    headers: { Authorization: `Bearer ${token}` },
  })
}

export async function loginWithGoogle(credential: string) {
  const data = await sendRequest('/api/auth/google', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ credential }),
  })
  localStorage.setItem('token', data.access_token)
}

export type Transaction = {
  id: number
  type: string
  amount: string | null
  transaction_date: string | null
  merchant: string | null
  category: string
  read_by: string
  needs_review: boolean
}

function getHeaders() {
  return {
    'Content-Type': 'application/json',
    Authorization: `Bearer ${localStorage.getItem('token')}`,
  }
}

export function getTransactions(): Promise<Transaction[]> {
  return sendRequest('/api/transactions', { headers: getHeaders() })
}

export function addEmail(subject: string, text: string) {
  return sendRequest('/api/transactions/from-email', {
    method: 'POST',
    headers: getHeaders(),
    body: JSON.stringify({ subject, text }),
  })
}

export function updateTransaction(id: number, changes: object) {
  return sendRequest(`/api/transactions/${id}`, {
    method: 'PATCH',
    headers: getHeaders(),
    body: JSON.stringify(changes),
  })
}

export function deleteTransaction(id: number) {
  return sendRequest(`/api/transactions/${id}`, { method: 'DELETE', headers: getHeaders() })
}

export type DashboardData = {
  spent: string
  refunds: string
  needs_review: number
  categories: { category: string; amount: string }[]
  months: { month: string; amount: string }[]
  recent: Transaction[]
}

export function getDashboard(month: string): Promise<DashboardData> {
  return sendRequest(`/api/dashboard?month=${month}`, { headers: getHeaders() })
}

export type Subscription = {
  merchant: string
  amount: string
  last_date: string
  next_date: string
  days_left: number
  active: boolean
  payments: { date: string; amount: string }[]
}

export type SubscriptionsData = {
  monthly_total: string
  subscriptions: Subscription[]
}

export function getSubscriptions(): Promise<SubscriptionsData> {
  return sendRequest('/api/insights/subscriptions', { headers: getHeaders() })
}

export type UnusualCategory = {
  category: string
  spent: string
  usual: string
  biggest_merchant: string | null
  biggest_amount: string
}

export type UnusualData = {
  enough_months: boolean
  categories: UnusualCategory[]
}

export function getUnusual(month: string): Promise<UnusualData> {
  return sendRequest(`/api/insights/unusual?month=${month}`, { headers: getHeaders() })
}

export type ForecastData = {
  month: string
  spent: string
  history: { month: string; amount: string }[]
  forecast: {
    expected: string
    low: string
    high: string
    best_method: string
    methods: { name: string; error: string }[]
  } | null
}

export function getForecast(): Promise<ForecastData> {
  return sendRequest('/api/insights/forecast', { headers: getHeaders() })
}
export type GmailStatus = {
  connected: boolean
  gmail_address: string | null
  months: number | null
  last_synced_at: string | null
  needs_reconnect: boolean
}

export function getGmailStatus(): Promise<GmailStatus> {
  return sendRequest('/api/gmail', { headers: getHeaders() })
}

export function getConnectUrl(months: number): Promise<{ url: string }> {
  return sendRequest('/api/gmail/connect-url', {
    method: 'POST',
    headers: getHeaders(),
    body: JSON.stringify({ months }),
  })
}

export function connectGmail(code: string, state: string): Promise<GmailStatus> {
  return sendRequest('/api/gmail/connect', {
    method: 'POST',
    headers: getHeaders(),
    body: JSON.stringify({ code, state }),
  })
}

export function updateMonths(months: number): Promise<GmailStatus> {
  return sendRequest('/api/gmail', {
    method: 'PATCH',
    headers: getHeaders(),
    body: JSON.stringify({ months }),
  })
}

export function disconnectGmail() {
  return sendRequest('/api/gmail', { method: 'DELETE', headers: getHeaders() })
}

export type SyncResult = {
  read: number
  saved: number
  joined: number
  needs_review: number
  remaining: number
}

export function syncGmail(): Promise<SyncResult> {
  return sendRequest('/api/gmail/sync', { method: 'POST', headers: getHeaders() })
}