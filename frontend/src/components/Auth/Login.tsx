import React, { useState } from "react";
import { KeyRound, Mail, ShieldAlert, Lock, ArrowRight, Eye, EyeOff, ShieldCheck, Hash } from "lucide-react";
import { api, API_BASE } from "../../utils/api";
import { motion } from "motion/react";

interface LoginProps {
  onLoginSuccess: (user: { name: string; email: string; id: number }) => void;
  onNavigateToRegister: () => void;
}

export default function Login({ onLoginSuccess, onNavigateToRegister }: LoginProps) {
  // Modes: "login" | "forgot" | "reset"
  const [mode, setMode] = useState<"login" | "forgot" | "reset">("login");
  
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code2fa, setCode2fa] = useState("");
  const [is2FARequired, setIs2FARequired] = useState(false);
  
  // Forgot/Reset state
  const [otp, setOtp] = useState("");
  const [resetCode2fa, setResetCode2fa] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleLoginSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setStatusMessage(null);
    setLoading(true);

    try {
      const data = await api.login(email, password, is2FARequired ? code2fa : undefined);
      
      if (data.is_2fa_required) {
        setIs2FARequired(true);
        setError(null);
      } else {
        // The session token is delivered as an httpOnly cookie; only
        // non-sensitive display info is persisted for the UI.
        localStorage.setItem("userName", data.name);
        localStorage.setItem("userEmail", data.email);
        localStorage.setItem("userId", String(data.user_id));

        onLoginSuccess({
          name: data.name,
          email: data.email,
          id: data.user_id,
        });
      }
    } catch (err: any) {
      setError(err.message || "Login failed");
    } finally {
      setLoading(false);
    }
  };

  const handleForgotSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setStatusMessage(null);
    setLoading(true);

    try {
      const res = await api.forgotPassword(email);
      setStatusMessage("Verification OTP code sent to your email. Check sent_emails/ folder.");
      setMode("reset");
    } catch (err: any) {
      setError(err.message || "Failed to request OTP code.");
    } finally {
      setLoading(false);
    }
  };

  const handleResetSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setStatusMessage(null);

    if (newPassword.length < 8) {
      setError("New password must be at least 8 characters long");
      return;
    }

    if (newPassword !== confirmPassword) {
      setError("Passwords do not match");
      return;
    }

    setLoading(true);
    try {
      const res = await api.resetPassword(email, otp, newPassword, resetCode2fa || undefined);
      setStatusMessage("Master password successfully reset! Please login.");
      setMode("login");
      setPassword("");
      setNewPassword("");
      setConfirmPassword("");
      setOtp("");
      setResetCode2fa("");
    } catch (err: any) {
      setError(err.message || "Failed to reset password.");
    } finally {
      setLoading(false);
    }
  };

  const handleBackToLogin = () => {
    setMode("login");
    setError(null);
    setStatusMessage(null);
    setPassword("");
    setOtp("");
  };

  const gradientStyle = {
    backgroundImage: 'linear-gradient(to right, #3D81E3 0%, #a855f7 30%, #a4f4fd 50%, #3D81E3 70%, #a855f7 100%)',
    backgroundSize: '200% auto',
    WebkitBackgroundClip: 'text',
    backgroundClip: 'text',
    color: 'transparent',
    WebkitTextFillColor: 'transparent',
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.6, ease: "easeOut" }}
      className="w-full max-w-md p-8 rounded-3xl bg-black/40 backdrop-blur-2xl shadow-2xl border border-transparent relative overflow-hidden"
    >
      {/* Decorative gradient blur */}
      <div className="absolute -top-12 -right-12 w-32 h-32 bg-blue-500/10 rounded-full blur-3xl pointer-events-none"></div>
      <div className="absolute -bottom-12 -left-12 w-32 h-32 bg-indigo-500/10 rounded-full blur-3xl pointer-events-none"></div>

      {/* Header section based on state */}
      <div className="text-center mb-8 relative">
        <div className="w-12 h-12 bg-gradient-to-tr from-blue-500 to-indigo-500 rounded-2xl flex items-center justify-center mx-auto mb-3 shadow-lg shadow-blue-500/20">
          <KeyRound className="w-6 h-6 text-white" />
        </div>
        <h1 
          style={mode === "login" ? gradientStyle : undefined}
          className={`text-2xl font-extrabold tracking-tight ${mode === "login" ? "animate-shiny" : "bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-indigo-400"}`}
        >
          {mode === "login" ? "Vaultify" : mode === "forgot" ? "Recover Master Password" : "Reset Credentials"}
        </h1>
        <p className="text-slate-400 text-xs mt-1">
          {is2FARequired 
            ? "Two-Factor Authentication Required" 
            : mode === "login" 
            ? "Access your secure credential vault" 
            : mode === "forgot" 
            ? "Request email verification code" 
            : "Define your new master vault key"}
        </p>
      </div>

      {/* Status or Success Notification */}
      {statusMessage && (
        <div className="mb-5 p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 text-xs flex items-center gap-2 animate-fade-in">
          <ShieldCheck className="w-4.5 h-4.5 shrink-0" />
          <span>{statusMessage}</span>
        </div>
      )}

      {/* Error alert */}
      {error && (
        <div className="mb-5 p-3 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 text-xs flex items-center gap-2 animate-fade-in">
          <ShieldAlert className="w-4.5 h-4.5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Mode Forms */}
      {mode === "login" && (
        <form onSubmit={handleLoginSubmit} className="space-y-4">
          {!is2FARequired ? (
            <>
              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
                  Email Address
                </label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                    <Mail className="w-4.5 h-4.5" />
                  </span>
                  <input
                    type="email"
                    required
                    placeholder="name@company.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full pl-10 pr-4 py-2.5 rounded-xl glass-input text-sm"
                  />
                </div>
              </div>

              <div>
                <div className="flex justify-between items-center mb-1.5">
                  <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider">
                    Master Password
                  </label>
                  <button
                    type="button"
                    onClick={() => setMode("forgot")}
                    className="text-[10px] text-sky-400 hover:text-sky-300 font-bold tracking-wide transition-colors"
                  >
                    Forgot?
                  </button>
                </div>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                    <Lock className="w-4.5 h-4.5" />
                  </span>
                  <input
                    type={showPassword ? "text" : "password"}
                    required
                    placeholder="••••••••"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full pl-10 pr-10 py-2.5 rounded-xl glass-input text-sm"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute inset-y-0 right-0 pr-3 flex items-center text-slate-500 hover:text-slate-300"
                  >
                    {showPassword ? <EyeOff className="w-4.5 h-4.5" /> : <Eye className="w-4.5 h-4.5" />}
                  </button>
                </div>
              </div>
            </>
          ) : (
            <div className="animate-fade-in">
              <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
                2FA Authentication Code
              </label>
              <div className="relative">
                <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                  <KeyRound className="w-4.5 h-4.5" />
                </span>
                <input
                  type="text"
                  required
                  placeholder="Enter 6-digit code"
                  value={code2fa}
                  onChange={(e) => setCode2fa(e.target.value)}
                  maxLength={6}
                  pattern="\d{6}"
                  className="w-full pl-10 pr-4 py-2.5 rounded-xl glass-input text-sm text-center font-mono tracking-widest text-lg"
                />
              </div>
              <p className="text-slate-400 text-[11px] mt-2 leading-relaxed">
                Open the authenticator app on your mobile device to view your authentication code.
              </p>
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full mt-2 py-2.5 bg-gradient-to-r from-sky-500 to-indigo-500 hover:from-sky-600 hover:to-indigo-600 text-white font-bold rounded-xl shadow-lg shadow-sky-500/10 hover:shadow-sky-500/25 active:scale-98 transition-all flex items-center justify-center gap-1.5 text-sm disabled:opacity-50"
          >
            {loading ? "Authenticating..." : is2FARequired ? "Verify and Login" : "Sign In"}
            {!loading && <ArrowRight className="w-4.5 h-4.5" />}
          </button>
        </form>
      )}

      {mode === "forgot" && (
        <form onSubmit={handleForgotSubmit} className="space-y-4 animate-fade-in">
          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
              Email Address
            </label>
            <div className="relative">
              <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                <Mail className="w-4.5 h-4.5" />
              </span>
              <input
                type="email"
                required
                placeholder="name@company.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full pl-10 pr-4 py-2.5 rounded-xl glass-input text-sm"
              />
            </div>
            <p className="text-slate-400 text-[10px] mt-1.5 leading-relaxed">
              We'll send a 6-digit OTP to this email if it matches an existing Vaultify account.
            </p>
          </div>

          <div className="flex gap-3 pt-2">
            <button
              type="button"
              onClick={handleBackToLogin}
              className="flex-1 py-2.5 rounded-xl bg-dark-800 hover:bg-dark-700 text-slate-300 font-bold transition-all text-xs"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="flex-1 py-2.5 rounded-xl bg-gradient-to-r from-sky-500 to-indigo-500 hover:from-sky-600 hover:to-indigo-600 text-white font-bold transition-all text-xs disabled:opacity-50"
            >
              {loading ? "Sending OTP..." : "Request OTP"}
            </button>
          </div>
        </form>
      )}

      {mode === "reset" && (
        <form onSubmit={handleResetSubmit} className="space-y-4 animate-fade-in">
          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
              OTP Verification Code
            </label>
            <div className="relative">
              <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                <Hash className="w-4.5 h-4.5" />
              </span>
              <input
                type="text"
                required
                placeholder="Enter 6-digit OTP"
                value={otp}
                onChange={(e) => setOtp(e.target.value)}
                maxLength={6}
                pattern="\d{6}"
                className="w-full pl-10 pr-4 py-2 rounded-xl glass-input text-xs text-center font-mono font-bold tracking-widest"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
              2FA Code (only if enabled)
            </label>
            <div className="relative">
              <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                <KeyRound className="w-4.5 h-4.5" />
              </span>
              <input
                type="text"
                placeholder="Authenticator code (if 2FA is on)"
                value={resetCode2fa}
                onChange={(e) => setResetCode2fa(e.target.value)}
                maxLength={6}
                pattern="\d{6}"
                className="w-full pl-10 pr-4 py-2 rounded-xl glass-input text-xs text-center font-mono font-bold tracking-widest"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
              New Master Password
            </label>
            <div className="relative">
              <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                <Lock className="w-4.5 h-4.5" />
              </span>
              <input
                type="password"
                required
                placeholder="Min. 8 characters"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="w-full pl-10 pr-4 py-2 rounded-xl glass-input text-xs"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
              Confirm New Master Password
            </label>
            <div className="relative">
              <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                <Lock className="w-4.5 h-4.5" />
              </span>
              <input
                type="password"
                required
                placeholder="Repeat password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="w-full pl-10 pr-4 py-2 rounded-xl glass-input text-xs"
              />
            </div>
          </div>

          <div className="flex gap-3 pt-2">
            <button
              type="button"
              onClick={handleBackToLogin}
              className="flex-1 py-2.5 rounded-xl bg-dark-800 hover:bg-dark-700 text-slate-300 font-bold transition-all text-xs"
            >
              Cancel Reset
            </button>
            <button
              type="submit"
              disabled={loading}
              className="flex-1 py-2.5 rounded-xl bg-gradient-to-r from-sky-500 to-indigo-500 hover:from-sky-600 hover:to-indigo-600 text-white font-bold transition-all text-xs disabled:opacity-50"
            >
              {loading ? "Resetting..." : "Reset Password"}
            </button>
          </div>
        </form>
      )}

      {is2FARequired && mode === "login" && (
        <button
          onClick={() => {
            setIs2FARequired(false);
            setCode2fa("");
            setError(null);
          }}
          className="w-full mt-4 text-xs text-sky-400 hover:text-sky-300 font-medium transition-colors"
        >
          Back to email and password
        </button>
      )}

      {mode === "login" && (
        <>
          <div className="mt-5 space-y-4">
            <div className="relative flex py-2 items-center">
              <div className="flex-grow border-t border-white/5"></div>
              <span className="flex-shrink mx-3 text-[10px] font-bold text-slate-500 uppercase tracking-widest">Or continue with</span>
              <div className="flex-grow border-t border-white/5"></div>
            </div>

            <button
              type="button"
              onClick={() => {
                window.location.href = `${API_BASE}/auth/google/login`;
              }}
              className="w-full flex items-center justify-center gap-2.5 py-2.5 bg-dark-900 hover:bg-white/5 border border-white/5 hover:border-white/10 rounded-xl text-xs font-bold text-slate-200 transition-all active:scale-98"
            >
              <svg className="w-4 h-4" viewBox="0 0 24 24">
                <path fill="#EA4335" d="M12 5.04c1.66 0 3.2.57 4.38 1.69l3.27-3.27C17.67 1.58 14.99 1 12 1 7.35 1 3.37 3.68 1.43 7.6l3.86 3C6.22 7.6 8.87 5.04 12 5.04z"/>
                <path fill="#4285F4" d="M23.49 12.27c0-.81-.07-1.59-.2-2.34H12v4.48h6.44c-.28 1.47-1.11 2.71-2.36 3.55l3.66 2.84c2.14-1.98 3.39-4.89 3.39-8.53z"/>
                <path fill="#FBBC05" d="M5.29 14.6c-.23-.68-.36-1.41-.36-2.17s.13-1.49.36-2.17l-3.86-3C.56 8.78 0 10.33 0 12s.56 3.22 1.43 4.74l3.86-3.14z"/>
                <path fill="#34A853" d="M12 23c3.24 0 5.97-1.07 7.96-2.91l-3.66-2.84c-1.19.8-2.71 1.28-4.3 1.28-3.13 0-5.78-2.56-6.73-5.56l-3.86 3C3.37 20.32 7.35 23 12 23z"/>
              </svg>
              <span>Sign In with Google</span>
            </button>
          </div>

          <div className="mt-6 text-center text-xs text-slate-400">
            Don't have an account?{" "}
            <button
              onClick={onNavigateToRegister}
              className="text-sky-400 hover:text-sky-300 font-semibold transition-colors focus:outline-none"
            >
              Create Account
            </button>
          </div>
        </>
      )}
    </motion.div>
  );
}
