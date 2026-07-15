// In development the Vite proxy forwards /api to the backend so the session
// cookie stays first-party. Override with VITE_API_BASE for other setups.
export const API_BASE = (import.meta.env.VITE_API_BASE as string) || "/api";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    // Auth uses an httpOnly session cookie (never readable from JS)
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
  });

  if (!res.ok) {
    let errMsg = "An unexpected error occurred.";
    try {
      const errData = await res.json();
      errMsg = errData.detail || errMsg;
    } catch {
      // ignore
    }
    throw new Error(errMsg);
  }

  if (res.status === 204) {
    return {} as T;
  }

  return res.json();
}

export const api = {
  // --- Auth ---
  async register(name: string, email: string, password: string, phone_number?: string) {
    return request<any>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ name, email, password, phone_number }),
    });
  },

  async login(email: string, password: string, code2fa?: string) {
    return request<any>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password, code2fa }),
    });
  },

  async setup2FA() {
    return request<any>("/auth/2fa/setup", {
      method: "POST",
    });
  },

  async verify2FA(code: string) {
    return request<any>("/auth/2fa/verify", {
      method: "POST",
      body: JSON.stringify({ code }),
    });
  },

  async disable2FA() {
    return request<any>("/auth/2fa/disable", {
      method: "POST",
    });
  },

  async getMe() {
    return request<any>("/auth/me");
  },

  async logout() {
    return request<any>("/auth/logout", {
      method: "POST",
    });
  },

  // Exchanges the one-time code from the Google OAuth redirect for a session
  async googleExchange(code: string) {
    return request<any>("/auth/google/exchange", {
      method: "POST",
      body: JSON.stringify({ code }),
    });
  },

  // --- Vault ---
  async getCredentials() {
    return request<any[]>("/vault/credentials");
  },

  async createCredential(cred: any) {
    return request<any>("/vault/credentials", {
      method: "POST",
      body: JSON.stringify(cred),
    });
  },

  async updateCredential(id: number, cred: any) {
    return request<any>(`/vault/credentials/${id}`, {
      method: "PUT",
      body: JSON.stringify(cred),
    });
  },

  async deleteCredential(id: number) {
    return request<any>(`/vault/credentials/${id}`, {
      method: "DELETE",
    });
  },

  // Listings never include passwords; reveal each one on demand
  async revealPassword(id: number) {
    return request<{ password: string }>(`/vault/credentials/${id}/password`);
  },

  // --- Sharing ---
  async getShares() {
    return request<any[]>("/shares");
  },

  async shareCredential(credentialId: number, email: string, permission: string) {
    return request<any>("/shares/share", {
      method: "POST",
      body: JSON.stringify({
        credential_id: credentialId,
        shared_to_email: email,
        permission,
      }),
    });
  },

  async updateSharePermission(shareId: number, permission: string) {
    return request<any>(`/shares/${shareId}?permission=${permission}`, {
      method: "PUT",
    });
  },

  async revokeShare(shareId: number) {
    return request<any>(`/shares/${shareId}`, {
      method: "DELETE",
    });
  },

  // --- Dashboard & Logs ---
  async getDashboardData() {
    return request<any>("/dashboard/security");
  },

  async getActivityLogs() {
    return request<any[]>("/logs");
  },

  // --- Recovery & Emergency Contacts ---
  async forgotPassword(email: string) {
    return request<any>("/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  },

  async resetPassword(email: string, otp: string, newPassword: string, code2fa?: string) {
    return request<any>("/auth/reset-password", {
      method: "POST",
      body: JSON.stringify({ email, otp, new_password: newPassword, code2fa: code2fa || undefined }),
    });
  },

  async getEmergencyContacts() {
    return request<any[]>("/emergency/contacts");
  },

  async addEmergencyContact(contactEmail: string, contactPhone: string | null, waitDays: number) {
    return request<any>("/emergency/contacts", {
      method: "POST",
      body: JSON.stringify({
        contact_email: contactEmail,
        contact_phone: contactPhone || undefined,
        wait_days: waitDays,
      }),
    });
  },

  async approveEmergencyContact(contactId: number) {
    return request<any>(`/emergency/contacts/${contactId}/approve`, {
      method: "PUT",
    });
  },

  async claimEmergencyAccess(contactId: number) {
    return request<any>(`/emergency/contacts/${contactId}/claim`, {
      method: "POST",
    });
  },

  async vetoEmergencyClaim(contactId: number) {
    return request<any>(`/emergency/contacts/${contactId}/veto`, {
      method: "POST",
    });
  },

  async deleteEmergencyContact(contactId: number) {
    return request<any>(`/emergency/contacts/${contactId}`, {
      method: "DELETE",
    });
  },
};
