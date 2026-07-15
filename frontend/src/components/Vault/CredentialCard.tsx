import React, { useState } from "react";
import { Eye, EyeOff, Copy, Check, Edit2, Trash2, Share2, ExternalLink, Calendar, ShieldCheck, ShieldAlert, FileText, RefreshCw } from "lucide-react";
import { api } from "../../utils/api";

interface CredentialCardProps {
  credential: any;
  onEdit: (cred: any) => void;
  onDelete: (id: number) => void;
  onShare: (cred: any) => void;
}

export default function CredentialCard({ credential, onEdit, onDelete, onShare }: CredentialCardProps) {
  const [showPassword, setShowPassword] = useState(false);
  const [copiedUser, setCopiedUser] = useState(false);
  const [copiedPass, setCopiedPass] = useState(false);
  // Passwords are no longer shipped with the listing; fetched on demand
  const [password, setPassword] = useState<string | null>(null);
  const [loadingPass, setLoadingPass] = useState(false);

  const fetchPassword = async (): Promise<string> => {
    if (password !== null) return password;
    setLoadingPass(true);
    try {
      const res = await api.revealPassword(credential.id);
      setPassword(res.password);
      return res.password;
    } finally {
      setLoadingPass(false);
    }
  };

  const copyUsername = () => {
    navigator.clipboard.writeText(credential.username);
    setCopiedUser(true);
    setTimeout(() => setCopiedUser(false), 1500);
  };

  const togglePassword = async () => {
    if (showPassword) {
      setShowPassword(false);
      return;
    }
    try {
      await fetchPassword();
      setShowPassword(true);
    } catch (err: any) {
      alert(err.message || "Failed to reveal password");
    }
  };

  const copyPassword = async () => {
    try {
      const value = await fetchPassword();
      navigator.clipboard.writeText(value);
      setCopiedPass(true);
      setTimeout(() => setCopiedPass(false), 1500);
    } catch (err: any) {
      alert(err.message || "Failed to copy password");
    }
  };

  const isOwner = credential.permission === "owner";
  const canEdit = credential.permission === "owner" || credential.permission === "edit";

  // Parse tags
  const tagsList = credential.tags
    ? credential.tags.split(",").map((t: string) => t.trim()).filter(Boolean)
    : [];

  return (
    <div className="glass-card rounded-2xl p-5 border border-white/5 hover:border-white/15 hover:shadow-xl hover:shadow-sky-500/5 transition-all duration-300 relative group flex flex-col justify-between overflow-hidden animate-fade-in">
      {/* Background soft glow for interactive polish */}
      <div className="absolute inset-0 bg-gradient-to-br from-sky-500/0 via-indigo-500/0 to-sky-500/0 group-hover:to-sky-500/2 transition-all duration-300 pointer-events-none"></div>

      <div>
        {/* Header: website info & permission badge */}
        <div className="flex justify-between items-start gap-2 mb-3.5">
          <div>
            <h3 className="font-bold text-slate-100 group-hover:text-sky-400 transition-colors text-base truncate max-w-[170px]" title={credential.website_name}>
              {credential.website_name}
            </h3>
            {credential.url && (
              <a
                href={credential.url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-[10px] text-slate-500 hover:text-sky-400 flex items-center gap-0.5 mt-0.5 break-all max-w-[170px]"
              >
                <span className="truncate">{credential.url.replace(/^https?:\/\//i, '')}</span>
                <ExternalLink className="w-2.5 h-2.5 shrink-0" />
              </a>
            )}
          </div>

          {/* Permission Pills */}
          {isOwner ? (
            <span className="text-[9px] font-bold px-2 py-0.5 rounded-full border border-sky-500/20 bg-sky-500/10 text-sky-400">
              OWNER
            </span>
          ) : credential.permission === "edit" ? (
            <span className="text-[9px] font-bold px-2 py-0.5 rounded-full border border-yellow-500/20 bg-yellow-500/10 text-yellow-400" title={`Shared by ${credential.owner_name}`}>
              EDITOR
            </span>
          ) : credential.permission === "emergency" ? (
            <span className="text-[9px] font-bold px-2 py-0.5 rounded-full border border-red-500/20 bg-red-500/10 text-red-400 animate-pulse" title={`Emergency Access to ${credential.owner_name}'s Vault`}>
              EMERGENCY
            </span>
          ) : (
            <span className="text-[9px] font-bold px-2 py-0.5 rounded-full border border-slate-600 bg-slate-800 text-slate-400" title={`Shared by ${credential.owner_name}`}>
              READ-ONLY
            </span>
          )}
        </div>

        {/* Credentials detail fields */}
        <div className="space-y-2.5 text-xs">
          {/* Username */}
          <div className="flex justify-between items-center bg-dark-950/40 border border-dark-700/30 rounded-xl px-3 py-1.5 gap-2">
            <div className="truncate flex-1">
              <span className="text-[9px] text-slate-500 block uppercase font-semibold tracking-wider">Username</span>
              <span className="font-medium text-slate-200 truncate block">{credential.username}</span>
            </div>
            <button
              onClick={copyUsername}
              className="text-slate-500 hover:text-slate-300 p-1.5 rounded-lg hover:bg-dark-800/80 transition-all shrink-0"
              title="Copy Username"
            >
              {copiedUser ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
            </button>
          </div>

          {/* Email (if available) */}
          {credential.email && (
            <div className="flex justify-between items-center bg-dark-950/40 border border-dark-700/30 rounded-xl px-3 py-1.5 gap-2">
              <div className="truncate flex-1">
                <span className="text-[9px] text-slate-500 block uppercase font-semibold tracking-wider">Email</span>
                <span className="font-medium text-slate-200 truncate block">{credential.email}</span>
              </div>
            </div>
          )}

          {/* Password */}
          <div className="flex justify-between items-center bg-dark-950/40 border border-dark-700/30 rounded-xl px-3 py-1.5 gap-2">
            <div className="truncate flex-1">
              <span className="text-[9px] text-slate-500 block uppercase font-semibold tracking-wider">Password</span>
              <span className="font-mono text-slate-200 truncate block tracking-wider font-semibold">
                {showPassword && password !== null ? password : "••••••••••••"}
              </span>
            </div>
            <div className="flex gap-1 shrink-0">
              <button
                onClick={togglePassword}
                disabled={loadingPass}
                className="text-slate-500 hover:text-slate-300 p-1.5 rounded-lg hover:bg-dark-800/80 transition-all disabled:opacity-50"
                title={showPassword ? "Hide Password" : "Show Password"}
              >
                {loadingPass ? (
                  <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                ) : showPassword ? (
                  <EyeOff className="w-3.5 h-3.5" />
                ) : (
                  <Eye className="w-3.5 h-3.5" />
                )}
              </button>
              <button
                onClick={copyPassword}
                className="text-slate-500 hover:text-slate-300 p-1.5 rounded-lg hover:bg-dark-800/80 transition-all"
                title="Copy Password"
              >
                {copiedPass ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
              </button>
            </div>
          </div>

          {/* Notes (if available) */}
          {credential.notes && (
            <div className="bg-dark-950/30 border border-dark-800/50 rounded-xl p-2.5 text-[11px] leading-relaxed text-slate-400 flex items-start gap-1.5">
              <FileText className="w-3.5 h-3.5 text-slate-500 mt-0.5 shrink-0" />
              <p className="line-clamp-2 italic">{credential.notes}</p>
            </div>
          )}
        </div>
      </div>

      <div className="mt-4 pt-3 border-t border-dark-850 flex flex-col gap-3">
        {/* Tags badges */}
        {tagsList.length > 0 && (
          <div className="flex flex-wrap gap-1">
            {tagsList.map((tag: string, idx: number) => (
              <span key={idx} className="text-[9px] font-medium px-2 py-0.5 rounded bg-dark-800 border border-dark-700/60 text-slate-400">
                #{tag}
              </span>
            ))}
          </div>
        )}

        {/* Footer actions: Conditionally rendered */}
        <div className="flex justify-between items-center">
          <span className="text-[9px] text-slate-500 flex items-center gap-1">
            <Calendar className="w-3 h-3" />
            <span>{new Date(credential.updated_at).toLocaleDateString()}</span>
          </span>

          <div className="flex gap-1">
            {isOwner && (
              <button
                onClick={() => onShare(credential)}
                className="p-1.5 text-slate-500 hover:text-indigo-400 hover:bg-white/5 rounded-lg transition-all"
                title="Share Access"
              >
                <Share2 className="w-4 h-4" />
              </button>
            )}
            {canEdit && (
              <button
                onClick={() => onEdit(credential)}
                className="p-1.5 text-slate-500 hover:text-sky-400 hover:bg-white/5 rounded-lg transition-all"
                title="Edit Details"
              >
                <Edit2 className="w-4 h-4" />
              </button>
            )}
            {isOwner && (
              <button
                onClick={() => onDelete(credential.id)}
                className="p-1.5 text-slate-500 hover:text-red-400 hover:bg-white/5 rounded-lg transition-all"
                title="Delete Account"
              >
                <Trash2 className="w-4 h-4" />
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
