const SERVER_ERROR = "Can't reach the server. Try again.";

async function sendRequest(url: string, options: RequestInit) {
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error(SERVER_ERROR);
  }

  if (response.status >= 500) {
    throw new Error(SERVER_ERROR);
  }

  const data = await response.json();

  if (response.status === 401) {
    localStorage.removeItem("token");
  }

  if (response.status === 422) {
    throw new Error("Please check the details you entered");
  }
  if (!response.ok) {
    throw new Error(data.detail);
  }

  return data;
}

export function registerUser(
  fullName: string,
  email: string,
  password: string,
) {
  return sendRequest("/api/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ full_name: fullName, email, password }),
  });
}

export async function loginUser(email: string, password: string) {
  const data = await sendRequest("/api/auth/login", {
    method: "POST",
    body: new URLSearchParams({ username: email, password }),
  });
  localStorage.setItem("token", data.access_token);
}

export function getProfile() {
  const token = localStorage.getItem("token");
  return sendRequest("/api/auth/me", {
    headers: { Authorization: `Bearer ${token}` },
  });
}

export async function loginWithGoogle(credential: string) {
  const data = await sendRequest("/api/auth/google", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ credential }),
  });
  localStorage.setItem("token", data.access_token);
}

export type Transaction = {
  id: number;
  type: string;
  amount: string | null;
  transaction_date: string | null;
  merchant: string | null;
  category: string;
  read_by: string;
  needs_review: boolean;
};

function getHeaders() {
  return {
    "Content-Type": "application/json",
    Authorization: `Bearer ${localStorage.getItem("token")}`,
  };
}

export function getTransactions(): Promise<Transaction[]> {
  return sendRequest("/api/transactions", { headers: getHeaders() });
}

export function addEmail(subject: string, text: string) {
  return sendRequest("/api/transactions/from-email", {
    method: "POST",
    headers: getHeaders(),
    body: JSON.stringify({ subject, text }),
  });
}

export function updateTransaction(id: number, changes: object) {
  return sendRequest(`/api/transactions/${id}`, {
    method: "PATCH",
    headers: getHeaders(),
    body: JSON.stringify(changes),
  });
}
