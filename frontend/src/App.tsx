import React, { useState, useEffect } from "react";
import { KeyRound, ShieldCheck, ShieldAlert, LogOut, LayoutGrid, Shield, Share2, History, Plus, Search, Folder, RefreshCw, X, ShieldX } from "lucide-react";
import { api } from "./utils/api";
import Login from "./components/Auth/Login";
import Register from "./components/Auth/Register";
import CredentialCard from "./components/Vault/CredentialCard";
import CredentialForm from "./components/Vault/CredentialForm";
import ShareModal from "./components/Vault/ShareModal";
import SharingCenter from "./components/Vault/SharingCenter";
import SecurityDashboard from "./components/Dashboard/SecurityDashboard";
import ActivityLogs from "./components/Dashboard/ActivityLogs";
import EmergencyAccess from "./components/Vault/EmergencyAccess";
import { motion } from "motion/react";

interface UserInfo {
  name: string;
  email: string;
  id: number;
}

export default function App() {
  const [auth, setAuth] = useState<UserInfo | null>(null);
  const [authView, setAuthView] = useState<"login" | "register">("login");
  const [activeTab, setActiveTab] = useState<"vault" | "dashboard" | "sharing" | "logs" | "emergency">("vault");
  
  // Vault credentials state
  const [credentials, setCredentials] = useState<any[]>([]);
  const [loadingCreds, setLoadingCreds] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedTag, setSelectedTag] = useState<string | null>(null);
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  // Modals state
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [credentialToEdit, setCredentialToEdit] = useState<any>(null);
  const [isShareOpen, setIsShareOpen] = useState(false);
  const [credentialToShare, setCredentialToShare] = useState<any>(null);

  // 2FA state
  const [show2FAModal, setShow2FAModal] = useState(false);
  const [setup2FAData, setSetup2FAData] = useState<{ secret: string; qr_code_uri: string } | null>(null);
  const [code2fa, setCode2fa] = useState("");
  const [is2FAEnabled, setIs2FAEnabled] = useState(false);
  const [error2FA, setError2FA] = useState<string | null>(null);
  const [loading2FA, setLoading2FA] = useState(false);

  const persistAuth = (user: UserInfo) => {
    // Only non-sensitive display info is stored; the session itself lives in
    // an httpOnly cookie that JS can't read.
    localStorage.setItem("userName", user.name);
    localStorage.setItem("userEmail", user.email);
    localStorage.setItem("userId", String(user.id));
    setAuth(user);
  };

  // Check login on mount (including the Google OAuth one-time login code)
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const loginCode = params.get("login_code");

    if (loginCode) {
      // Clean up URL query parameters from browser address bar
      window.history.replaceState({}, document.title, "/");
      api
        .googleExchange(loginCode)
        .then((data) => {
          persistAuth({ name: data.name, email: data.email, id: data.user_id });
        })
        .catch((err) => {
          console.error("Google sign-in exchange failed", err);
        });
      return;
    }

    const name = localStorage.getItem("userName");
    const email = localStorage.getItem("userEmail");
    const id = localStorage.getItem("userId");

    if (name && email && id) {
      // Confirm the session cookie is still valid before restoring the UI
      api
        .getMe()
        .then(() => setAuth({ name, email, id: Number(id) }))
        .catch(() => localStorage.clear());
    }
  }, []);

  // Inspect Protection: Disabled in local development for ease of debugging
  useEffect(() => {
    // DevTools allowed for debugging
  }, []);

  // Sync vault credentials on refresh or login
  useEffect(() => {
    if (auth) {
      fetchCredentials();
      check2FAStatus();
    }
  }, [auth, refreshTrigger]);

  const check2FAStatus = async () => {
    try {
      const user = await api.getMe();
      setIs2FAEnabled(!!user.is_2fa_enabled);
    } catch {
      // ignore
    }
  };

  const fetchCredentials = async () => {
    setLoadingCreds(true);
    try {
      const data = await api.getCredentials();
      setCredentials(data);
    } catch (err) {
      console.error("Failed to fetch credentials", err);
    } finally {
      setLoadingCreds(false);
    }
  };

  const handleLoginSuccess = (tokenData: UserInfo) => {
    setAuth(tokenData);
    setRefreshTrigger((prev) => prev + 1);
  };

  const handleLogout = () => {
    api.logout().catch(() => {
      // Session cookie is cleared server-side; ignore network errors
    });
    localStorage.clear();
    setAuth(null);
    setCredentials([]);
    setActiveTab("vault");
  };

  // 2FA Flow
  const handleSetup2FA = async () => {
    setError2FA(null);
    setLoading2FA(true);
    try {
      const res = await api.setup2FA();
      setSetup2FAData(res);
      setShow2FAModal(true);
    } catch (err: any) {
      alert(err.message || "Failed to initiate 2FA");
    } finally {
      setLoading2FA(false);
    }
  };

  const handleVerify2FA = async (e: React.FormEvent) => {
    e.preventDefault();
    setError2FA(null);
    setLoading2FA(true);
    try {
      await api.verify2FA(code2fa);
      setIs2FAEnabled(true);
      setShow2FAModal(false);
      setSetup2FAData(null);
      setCode2fa("");
      setRefreshTrigger((prev) => prev + 1);
    } catch (err: any) {
      setError2FA(err.message || "Invalid 2FA code");
    } finally {
      setLoading2FA(false);
    }
  };

  const handleDisable2FA = async () => {
    if (!confirm("Are you sure you want to disable 2FA security? This reduces vault protection.")) return;
    try {
      await api.disable2FA();
      setIs2FAEnabled(false);
      setRefreshTrigger((prev) => prev + 1);
      alert("2FA has been disabled");
    } catch (err: any) {
      alert(err.message || "Failed to disable 2FA");
    }
  };

  // Vault Actions
  const handleEditCredential = (cred: any) => {
    setCredentialToEdit(cred);
    setIsFormOpen(true);
  };

  const handleDeleteCredential = async (id: number) => {
    if (!confirm("Are you sure you want to permanently delete this credential?")) return;
    try {
      await api.deleteCredential(id);
      setRefreshTrigger((prev) => prev + 1);
    } catch (err: any) {
      alert(err.message || "Failed to delete credential");
    }
  };

  const handleShareCredential = (cred: any) => {
    setCredentialToShare(cred);
    setIsShareOpen(true);
  };

  // Filter calculations
  const allTags = Array.from(
    new Set(
      credentials
        .flatMap((c) => (c.tags ? c.tags.split(",").map((t: string) => t.trim()) : []))
        .filter(Boolean)
    )
  );

  const filteredCredentials = credentials.filter((cred) => {
    const matchesSearch =
      cred.website_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      cred.username.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (cred.email && cred.email.toLowerCase().includes(searchQuery.toLowerCase()));
      
    if (selectedTag) {
      const tagsList = cred.tags ? cred.tags.split(",").map((t: string) => t.trim()) : [];
      return matchesSearch && tagsList.includes(selectedTag);
    }
    return matchesSearch;
  });

  if (!auth) {
    return (
      <div className="relative min-h-screen overflow-x-hidden bg-[#0c0c0c] text-white flex items-center justify-center py-12 px-4 md:px-8">
        {/* Global background video (fixed, behind everything) */}
        <div className="fixed inset-0 z-0 pointer-events-none">
          <video autoPlay loop muted playsInline
            className="w-full h-full object-cover pointer-events-none opacity-40"
            src="https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260508_064122_c4750c0e-7476-4b44-94a2-a85a65c63bf2.mp4" />
        </div>

        {/* Global background guidelines */}
        <div className="hidden md:block pointer-events-none fixed inset-y-0 left-1/2 -translate-x-[calc(50%+36rem)] w-px bg-white/10 z-[5]" />
        <div className="hidden md:block pointer-events-none fixed inset-y-0 left-1/2 translate-x-[calc(-50%+36rem)] w-px bg-white/10 z-[5]" />

        {/* Global SVG noise filter */}
        <svg className="absolute w-0 h-0 pointer-events-none" aria-hidden="true">
          <filter id="c3-noise">
            <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" stitchTiles="stitch" />
            <feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 0.35 0" />
            <feComposite in2="SourceGraphic" operator="in" result="noise" />
            <feBlend in="SourceGraphic" in2="noise" mode="multiply" />
          </filter>
        </svg>

        <div className="relative z-10 w-full max-w-6xl grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          {/* Left Column: Authentic Form */}
          <div className="lg:col-span-5 w-full flex justify-center lg:justify-start">
            {authView === "login" ? (
              <Login
                onLoginSuccess={handleLoginSuccess}
                onNavigateToRegister={() => setAuthView("register")}
              />
            ) : (
              <Register
                onRegisterSuccess={() => setAuthView("login")}
                onNavigateToLogin={() => setAuthView("login")}
              />
            )}
          </div>

          {/* Right Column: Realistic Mockup Dashboard */}
          <div className="hidden lg:block lg:col-span-7 space-y-6">
            <div className="space-y-4">
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-blue-500/10 border border-blue-500/25 text-blue-400">
                <span className="w-1.5 h-1.5 rounded-full bg-blue-400 animate-ping"></span>
                Next-Gen Zero-Knowledge
              </span>
              <h2 className="text-4xl lg:text-5xl font-black tracking-tight leading-[1.1] bg-clip-text text-transparent bg-gradient-to-r from-white via-slate-200 to-slate-400">
                Secure. Store. Access. <br />
                <span className="text-blue-400">Anywhere.</span>
              </h2>
              <p className="text-slate-400 text-sm max-w-lg leading-relaxed">
                Protect passwords, generate secure credentials, and manage activity logs with hardware-grade zero-knowledge encryption directly inside your browser.
              </p>
            </div>

            {/* macOS Mock window */}
            <div className="relative rounded-2xl border border-white/10 bg-black/60 backdrop-blur-2xl shadow-2xl overflow-hidden p-6 select-none pointer-events-none transition-transform duration-500 hover:scale-[1.02]">
              {/* Window Controls */}
              <div className="flex items-center gap-1.5 pb-4 border-b border-white/5 mb-5">
                <div className="w-3 h-3 rounded-full bg-[#ff5f56]"></div>
                <div className="w-3 h-3 rounded-full bg-[#ffbd2e]"></div>
                <div className="w-3 h-3 rounded-full bg-[#27c93f]"></div>
                <span className="text-[10px] text-slate-500 font-mono ml-4">vaultify://dashboard</span>
              </div>

              {/* Mock App Layout */}
              <div className="grid grid-cols-12 gap-4">
                {/* Mock Sidebar */}
                <div className="col-span-3 space-y-3.5 border-r border-white/5 pr-4">
                  <div className="h-5 w-full bg-white/10 rounded-md"></div>
                  <div className="h-5 w-4/5 bg-white/5 rounded-md"></div>
                  <div className="h-5 w-3/4 bg-white/5 rounded-md"></div>
                  <div className="h-5 w-2/3 bg-white/5 rounded-md"></div>
                </div>

                {/* Mock Items list */}
                <div className="col-span-9 space-y-3 pl-2">
                  <div className="flex justify-between items-center bg-white/[0.02] border border-white/5 p-3 rounded-xl">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-lg bg-red-500/10 border border-red-500/20 flex items-center justify-center text-red-400 text-xs font-bold font-sans">G</div>
                      <div>
                        <div className="h-3 w-16 bg-white/20 rounded"></div>
                        <div className="h-2 w-32 bg-white/10 rounded mt-1.5"></div>
                      </div>
                    </div>
                    <span className="px-2 py-0.5 rounded-full text-[9px] font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">Strong</span>
                  </div>

                  <div className="flex justify-between items-center bg-white/[0.02] border border-white/5 p-3 rounded-xl">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-lg bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-400 text-xs font-bold font-sans">A</div>
                      <div>
                        <div className="h-3 w-20 bg-white/20 rounded"></div>
                        <div className="h-2 w-24 bg-white/10 rounded mt-1.5"></div>
                      </div>
                    </div>
                    <span className="px-2 py-0.5 rounded-full text-[9px] font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">Strong</span>
                  </div>

                  <div className="flex justify-between items-center bg-white/[0.02] border border-white/5 p-3 rounded-xl">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-lg bg-orange-500/10 border border-orange-500/20 flex items-center justify-center text-orange-400 text-xs font-bold font-sans">G</div>
                      <div>
                        <div className="h-3 w-12 bg-white/20 rounded"></div>
                        <div className="h-2 w-28 bg-white/10 rounded mt-1.5"></div>
                      </div>
                    </div>
                    <span className="px-2 py-0.5 rounded-full text-[9px] font-bold bg-amber-500/10 text-amber-400 border border-amber-500/20">Medium</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="relative min-h-screen flex flex-col md:flex-row text-white bg-[#0c0c0c] overflow-x-hidden">
      {/* Global background video */}
      <div className="fixed inset-0 z-0 pointer-events-none">
        <video autoPlay loop muted playsInline
          className="w-full h-full object-cover pointer-events-none opacity-20"
          src="https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260508_064122_c4750c0e-7476-4b44-94a2-a85a65c63bf2.mp4" />
      </div>

      {/* Guidelines */}
      <div className="hidden md:block pointer-events-none fixed inset-y-0 left-1/2 -translate-x-[calc(50%+36rem)] w-px bg-white/10 z-[5]" />
      <div className="hidden md:block pointer-events-none fixed inset-y-0 left-1/2 translate-x-[calc(-50%+36rem)] w-px bg-white/10 z-[5]" />

      {/* SVG noise filter */}
      <svg className="absolute w-0 h-0 pointer-events-none" aria-hidden="true">
        <filter id="c3-noise">
          <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" stitchTiles="stitch" />
          <feColorMatrix type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 0.35 0" />
          <feComposite in2="SourceGraphic" operator="in" result="noise" />
          <feBlend in="SourceGraphic" in2="noise" mode="multiply" />
        </filter>
      </svg>
      
      {/* Left Sidebar Navigation */}
      <aside className="w-full md:w-64 bg-black/40 backdrop-blur-xl border-b md:border-b-0 md:border-r border-white/10 flex flex-col justify-between shrink-0 p-5 z-20">
        <div className="space-y-6">
          {/* Logo */}
          <div className="flex items-center gap-2.5 pb-4 border-b border-white/10">
            <div className="w-9 h-9 bg-gradient-to-tr from-blue-500 to-indigo-500 rounded-xl flex items-center justify-center shadow-lg shadow-blue-500/10">
              <KeyRound className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="font-extrabold text-sm tracking-tight text-white">Vaultify</h1>
              <span className="text-[9px] font-semibold text-slate-500 uppercase tracking-widest">Cinematic Suite</span>
            </div>
          </div>

          {/* Navigation Items */}
          <nav className="space-y-1.5">
            <button
              onClick={() => setActiveTab("vault")}
              className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-xl text-xs font-bold transition-all ${
                activeTab === "vault"
                  ? "bg-gradient-to-r from-sky-500/10 to-indigo-500/10 border border-sky-500/20 text-sky-400"
                  : "text-slate-400 hover:text-slate-200 hover:bg-white/5 border border-transparent"
              }`}
            >
              <LayoutGrid className="w-4.5 h-4.5" />
              <span>Credential Vault</span>
            </button>
            <button
              onClick={() => setActiveTab("dashboard")}
              className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-xl text-xs font-bold transition-all ${
                activeTab === "dashboard"
                  ? "bg-gradient-to-r from-sky-500/10 to-indigo-500/10 border border-sky-500/20 text-sky-400"
                  : "text-slate-400 hover:text-slate-200 hover:bg-white/5 border border-transparent"
              }`}
            >
              <Shield className="w-4.5 h-4.5" />
              <span>Security Dashboard</span>
            </button>
            <button
              onClick={() => setActiveTab("sharing")}
              className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-xl text-xs font-bold transition-all ${
                activeTab === "sharing"
                  ? "bg-gradient-to-r from-sky-500/10 to-indigo-500/10 border border-sky-500/20 text-sky-400"
                  : "text-slate-400 hover:text-slate-200 hover:bg-white/5 border border-transparent"
              }`}
            >
              <Share2 className="w-4.5 h-4.5" />
              <span>Sharing Center</span>
            </button>
            <button
              onClick={() => setActiveTab("emergency")}
              className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-xl text-xs font-bold transition-all ${
                activeTab === "emergency"
                  ? "bg-gradient-to-r from-sky-500/10 to-indigo-500/10 border border-sky-500/20 text-sky-400"
                  : "text-slate-400 hover:text-slate-200 hover:bg-white/5 border border-transparent"
              }`}
            >
              <ShieldAlert className="w-4.5 h-4.5" />
              <span>Emergency Access</span>
            </button>
            <button
              onClick={() => setActiveTab("logs")}
              className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-xl text-xs font-bold transition-all ${
                activeTab === "logs"
                  ? "bg-gradient-to-r from-sky-500/10 to-indigo-500/10 border border-sky-500/20 text-sky-400"
                  : "text-slate-400 hover:text-slate-200 hover:bg-white/5 border border-transparent"
              }`}
            >
              <History className="w-4.5 h-4.5" />
              <span>Activity Logs</span>
            </button>
          </nav>
        </div>

        {/* User Card */}
        <div className="pt-4 border-t border-white/5 mt-6 space-y-4">
          <div className="bg-dark-950/40 border border-white/5 rounded-xl p-3 flex items-start gap-2.5">
            <div className="w-8 h-8 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center text-slate-300 font-bold uppercase shrink-0 text-xs">
              {auth.name.substring(0, 2)}
            </div>
            <div className="truncate flex-1">
              <p className="text-xs font-bold text-slate-200 truncate">{auth.name}</p>
              <p className="text-[10px] text-slate-500 truncate font-mono">{auth.email}</p>
            </div>
          </div>

          {/* 2FA Actions inside Sidebar */}
          <div className="px-1 space-y-2">
            {is2FAEnabled ? (
              <button
                onClick={handleDisable2FA}
                className="w-full flex items-center justify-between text-[10px] font-semibold text-emerald-400 hover:text-red-400 hover:bg-red-500/5 border border-emerald-500/20 hover:border-red-500/20 px-3 py-2 rounded-xl transition-all"
              >
                <div className="flex items-center gap-1.5">
                  <ShieldCheck className="w-3.5 h-3.5 shrink-0" />
                  <span>2FA Security On</span>
                </div>
                <span className="text-[8px] uppercase tracking-wider text-slate-500 group-hover:text-red-400">Disable</span>
              </button>
            ) : (
              <button
                onClick={handleSetup2FA}
                className="w-full flex items-center gap-1.5 text-[10px] font-semibold text-amber-500 hover:text-amber-400 bg-amber-500/5 hover:bg-amber-500/10 border border-amber-500/20 px-3 py-2 rounded-xl transition-all"
              >
                <ShieldAlert className="w-3.5 h-3.5 shrink-0" />
                <span>Enable 2FA Protection</span>
              </button>
            )}

            <button
              onClick={handleLogout}
              className="w-full flex items-center gap-1.5 text-[10px] font-semibold text-slate-400 hover:text-red-400 hover:bg-red-500/5 px-3 py-2 rounded-xl transition-all"
            >
              <LogOut className="w-3.5 h-3.5 shrink-0" />
              <span>Log Out Account</span>
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content Pane */}
      <main className="flex-1 p-6 md:p-8 overflow-y-auto max-h-[100vh]">
        {activeTab === "vault" && (
          <div className="space-y-6">
            
            {/* Header toolbar */}
            <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
              <div>
                <h2 className="text-xl font-bold text-slate-100">Credential Vault</h2>
                <p className="text-xs text-slate-400 mt-0.5">Manage and organize your secure records</p>
              </div>

              <button
                onClick={() => {
                  setCredentialToEdit(null);
                  setIsFormOpen(true);
                }}
                className="flex items-center gap-1.5 text-xs font-bold text-white bg-gradient-to-r from-sky-500 to-indigo-500 hover:from-sky-600 hover:to-indigo-600 px-4 py-2.5 rounded-xl shadow-lg shadow-sky-500/10 active:scale-95 transition-all self-stretch sm:self-auto justify-center"
              >
                <Plus className="w-4 h-4" />
                <span>Add Credential</span>
              </button>
            </div>

            {/* Search and filtering */}
            <div className="flex flex-col md:flex-row gap-3">
              <div className="relative flex-1">
                <span className="absolute inset-y-0 left-0 pl-3.5 flex items-center text-slate-500 pointer-events-none">
                  <Search className="w-4 h-4" />
                </span>
                <input
                  type="text"
                  placeholder="Search vault (GitHub, Yashdeep, email...)"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full pl-10 pr-4 py-2.5 rounded-xl glass-input text-xs"
                />
              </div>

              <button
                onClick={fetchCredentials}
                disabled={loadingCreds}
                className="px-4 py-2.5 bg-dark-900 border border-white/5 hover:border-white/10 rounded-xl text-slate-400 hover:text-slate-200 transition-all flex items-center justify-center gap-1.5"
                title="Sync Vault"
              >
                <RefreshCw className={`w-4 h-4 ${loadingCreds ? "animate-spin" : ""}`} />
                <span className="text-xs font-semibold">Sync</span>
              </button>
            </div>

            {/* Folder / Tag pills */}
            {allTags.length > 0 && (
              <div className="flex items-center gap-2 overflow-x-auto pb-1.5 scrollbar-thin">
                <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider flex items-center gap-1">
                  <Folder className="w-3.5 h-3.5" />
                  <span>Tags:</span>
                </span>
                <button
                  onClick={() => setSelectedTag(null)}
                  className={`text-[10px] font-bold px-3 py-1.5 rounded-lg border transition-all ${
                    selectedTag === null
                      ? "bg-sky-500/10 border-sky-500/30 text-sky-400"
                      : "bg-dark-900 border-white/5 text-slate-400 hover:text-slate-200"
                  }`}
                >
                  All
                </button>
                {allTags.map((tag) => (
                  <button
                    key={tag}
                    onClick={() => setSelectedTag(tag)}
                    className={`text-[10px] font-bold px-3 py-1.5 rounded-lg border transition-all ${
                      selectedTag === tag
                        ? "bg-sky-500/10 border-sky-500/30 text-sky-400"
                        : "bg-dark-900 border-white/5 text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    {tag}
                  </button>
                ))}
              </div>
            )}

            {/* Credentials Grid */}
            {loadingCreds && credentials.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-20 text-slate-500 text-xs">
                <RefreshCw className="w-8 h-8 animate-spin text-sky-500 mb-2" />
                <span>Decrypting credentials container...</span>
              </div>
            ) : filteredCredentials.length === 0 ? (
              <div className="glass-card border border-white/5 rounded-2xl p-12 text-center text-slate-500 text-xs max-w-md mx-auto">
                <ShieldX className="w-10 h-10 text-slate-500/80 mx-auto mb-3" />
                <p className="font-semibold text-slate-400">Vault Empty / No Matches</p>
                <p className="text-[10px] text-slate-500 mt-1 leading-relaxed">
                  Start by adding your first credential or modify your query criteria.
                </p>
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
                {filteredCredentials.map((cred) => (
                  <CredentialCard
                    key={cred.id}
                    credential={cred}
                    onEdit={handleEditCredential}
                    onDelete={handleDeleteCredential}
                    onShare={handleShareCredential}
                  />
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === "dashboard" && (
          <div className="space-y-6">
            <div>
              <h2 className="text-xl font-bold text-slate-100">Security Dashboard</h2>
              <p className="text-xs text-slate-400 mt-0.5">Evaluate and fix vulnerabilities inside your vault</p>
            </div>
            <SecurityDashboard
              onEditCredential={handleEditCredential}
              refreshTrigger={refreshTrigger}
            />
          </div>
        )}

        {activeTab === "sharing" && (
          <div className="space-y-6">
            <div>
              <h2 className="text-xl font-bold text-slate-100">Credential Sharing Center</h2>
              <p className="text-xs text-slate-400 mt-0.5">Control organization sharing structures and permissions</p>
            </div>
            <SharingCenter
              refreshTrigger={refreshTrigger}
              onRefreshNeeded={() => setRefreshTrigger((prev) => prev + 1)}
            />
          </div>
        )}

        {activeTab === "logs" && (
          <div className="space-y-6">
            <div>
              <h2 className="text-xl font-bold text-slate-100">Activity Logs</h2>
              <p className="text-xs text-slate-400 mt-0.5">Audit trail of security and access events</p>
            </div>
            <ActivityLogs />
          </div>
        )}

        {activeTab === "emergency" && (
          <div className="space-y-6">
            <div>
              <h2 className="text-xl font-bold text-slate-100">Emergency Access</h2>
              <p className="text-xs text-slate-400 mt-0.5">Nominate trusted recovery contacts or request access to vaults entrusted to you</p>
            </div>
            <EmergencyAccess
              refreshTrigger={refreshTrigger}
              onRefreshNeeded={() => setRefreshTrigger((prev) => prev + 1)}
            />
          </div>
        )}
      </main>

      {/* Forms & Shared Modals */}
      <CredentialForm
        isOpen={isFormOpen}
        onClose={() => {
          setIsFormOpen(false);
          setCredentialToEdit(null);
        }}
        onSaveSuccess={() => setRefreshTrigger((prev) => prev + 1)}
        credentialToEdit={credentialToEdit}
      />

      <ShareModal
        isOpen={isShareOpen}
        onClose={() => {
          setIsShareOpen(false);
          setCredentialToShare(null);
        }}
        credentialToShare={credentialToShare}
      />

      {/* 2FA Setup Modal */}
      {show2FAModal && setup2FAData && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
          <div className="relative w-full max-w-md bg-dark-900 border border-white/10 rounded-2xl shadow-2xl p-6 overflow-hidden animate-fade-in">
            <div className="flex justify-between items-center mb-4 pb-2 border-b border-dark-800">
              <h3 className="font-bold text-slate-100 flex items-center gap-1.5">
                <ShieldAlert className="w-5 h-5 text-amber-500" />
                <span>Configure Two-Factor Auth</span>
              </h3>
              <button
                onClick={() => {
                  setShow2FAModal(false);
                  setSetup2FAData(null);
                  setCode2fa("");
                }}
                className="text-slate-400 hover:text-slate-200 p-1.5 rounded-lg hover:bg-white/5 transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {error2FA && (
              <div className="mb-4 p-2.5 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-xs">
                {error2FA}
              </div>
            )}

            <div className="space-y-4 text-xs">
              <p className="text-slate-400 leading-relaxed">
                Scan the QR code below using Google Authenticator, Duo, or any TOTP compatible authenticator app to enable 2FA protection.
              </p>

              {/* Scanable QR Code mock utilizing Google-like public charting APIs */}
              <div className="bg-white p-3 rounded-xl w-[170px] h-[170px] mx-auto border border-dark-700 shadow-lg flex items-center justify-center">
                <img
                  src={`https://api.qrserver.com/v1/create-qr-code/?size=150x150&data=${encodeURIComponent(setup2FAData.qr_code_uri)}`}
                  alt="2FA QR Code"
                  className="w-full h-full"
                />
              </div>

              {/* Secret Key Display */}
              <div className="bg-dark-950/50 border border-dark-800 rounded-xl p-3 text-center">
                <span className="text-[9px] text-slate-500 font-bold uppercase tracking-wider block mb-1">Manual Entry Key</span>
                <span className="font-mono text-sky-400 text-sm font-bold tracking-wider select-all">{setup2FAData.secret}</span>
              </div>

              <form onSubmit={handleVerify2FA} className="space-y-3.5 pt-2 border-t border-dark-800">
                <div>
                  <label className="block text-[10px] font-bold text-slate-400 mb-1 uppercase tracking-wider">
                    Enter Authenticator Verification Code
                  </label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. 123456"
                    value={code2fa}
                    onChange={(e) => setCode2fa(e.target.value)}
                    maxLength={6}
                    pattern="\d{6}"
                    className="w-full py-2.5 rounded-xl glass-input text-sm text-center font-mono tracking-widest text-lg"
                  />
                </div>

                <div className="flex gap-2 justify-end pt-1">
                  <button
                    type="button"
                    onClick={() => {
                      setShow2FAModal(false);
                      setSetup2FAData(null);
                      setCode2fa("");
                    }}
                    className="px-4 py-2 rounded-xl bg-dark-800 hover:bg-dark-700 text-slate-300 font-bold transition-all text-xs"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={loading2FA}
                    className="px-4 py-2 rounded-xl bg-gradient-to-r from-sky-500 to-indigo-500 hover:from-sky-600 hover:to-indigo-600 text-white font-bold transition-all text-xs disabled:opacity-50"
                  >
                    {loading2FA ? "Activating..." : "Enable 2FA"}
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
