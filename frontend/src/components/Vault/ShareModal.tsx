import React, { useState } from "react";
import { X, Mail, Shield, CheckCircle2 } from "lucide-react";
import { api } from "../../utils/api";

interface ShareModalProps {
  isOpen: boolean;
  onClose: () => void;
  credentialToShare: any;
}

export default function ShareModal({ isOpen, onClose, credentialToShare }: ShareModalProps) {
  const [email, setEmail] = useState("");
  const [permission, setPermission] = useState("view");
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);

  if (!isOpen || !credentialToShare) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      await api.shareCredential(credentialToShare.id, email, permission);
      setSuccess(true);
      setTimeout(() => {
        setSuccess(false);
        setEmail("");
        onClose();
      }, 2000);
    } catch (err: any) {
      setError(err.message || "Failed to share credential");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
      <div className="relative w-full max-w-md bg-dark-900 border border-white/10 rounded-2xl shadow-2xl p-6 overflow-hidden animate-fade-in">
        <div className="absolute -top-12 -right-12 w-24 h-24 bg-sky-500/5 rounded-full blur-2xl pointer-events-none"></div>

        <div className="flex justify-between items-center mb-5">
          <h2 className="text-lg font-bold text-slate-100">Share Credential</h2>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-slate-200 p-1.5 rounded-lg hover:bg-white/5 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {success ? (
          <div className="text-center py-6 animate-fade-in">
            <div className="w-12 h-12 bg-emerald-500/20 border border-emerald-500/30 rounded-xl flex items-center justify-center mx-auto mb-3">
              <CheckCircle2 className="w-6 h-6 text-emerald-400" />
            </div>
            <h3 className="font-bold text-slate-200">Shared Successfully!</h3>
            <p className="text-xs text-slate-400 mt-1 leading-relaxed">
              <strong>{credentialToShare.website_name}</strong> credentials shared with <br />
              <span className="text-sky-400 font-mono">{email}</span> ({permission} mode).
            </p>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="p-3 bg-dark-950/40 border border-dark-700/50 rounded-xl mb-2">
              <div className="text-[10px] text-slate-500 font-bold uppercase tracking-wider">Sharing Credential</div>
              <div className="text-sm font-bold text-sky-400">{credentialToShare.website_name}</div>
              <div className="text-xs text-slate-400 font-mono mt-0.5">{credentialToShare.username}</div>
            </div>

            {error && (
              <div className="p-2.5 rounded-lg bg-red-500/10 border border-red-500/20 text-red-400 text-xs">
                {error}
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
                Recipient Email
              </label>
              <div className="relative">
                <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                  <Mail className="w-4 h-4" />
                </span>
                <input
                  type="email"
                  required
                  placeholder="aman@company.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full pl-9 pr-4 py-2 rounded-xl glass-input text-xs"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
                Permissions Level
              </label>
              <div className="relative">
                <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                  <Shield className="w-4 h-4" />
                </span>
                <select
                  value={permission}
                  onChange={(e) => setPermission(e.target.value)}
                  className="w-full pl-9 pr-4 py-2 rounded-xl glass-input text-xs appearance-none cursor-pointer bg-dark-900"
                >
                  <option value="view">View Only (Read credentials, cannot modify)</option>
                  <option value="edit">Editor (Read credentials and update fields)</option>
                </select>
              </div>
            </div>

            <div className="flex gap-2 justify-end pt-3 mt-4">
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 rounded-xl bg-dark-800 hover:bg-dark-700 text-slate-300 font-bold transition-all text-xs"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={loading}
                className="px-4 py-2 rounded-xl bg-gradient-to-r from-sky-500 to-indigo-500 hover:from-sky-600 hover:to-indigo-600 text-white font-bold transition-all text-xs disabled:opacity-50"
              >
                {loading ? "Sharing..." : "Confirm Share"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
