import React, { useState, useEffect } from "react";
import { X, Globe, User, Mail, Lock, FileText, Tag, Wand2, Eye, EyeOff } from "lucide-react";
import PasswordGenerator from "./PasswordGenerator";
import { api } from "../../utils/api";

interface CredentialFormProps {
  isOpen: boolean;
  onClose: () => void;
  onSaveSuccess: () => void;
  credentialToEdit?: any; // If present, edit mode
}

export default function CredentialForm({ isOpen, onClose, onSaveSuccess, credentialToEdit }: CredentialFormProps) {
  const [websiteName, setWebsiteName] = useState("");
  const [url, setUrl] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [notes, setNotes] = useState("");
  const [tags, setTags] = useState("");

  const [showPassword, setShowPassword] = useState(false);
  const [showGenerator, setShowGenerator] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (credentialToEdit) {
      setWebsiteName(credentialToEdit.website_name || "");
      setUrl(credentialToEdit.url || "");
      setUsername(credentialToEdit.username || "");
      setEmail(credentialToEdit.email || "");
      // Existing passwords are not prefetched; leaving the field blank keeps
      // the current password unchanged.
      setPassword("");
      setNotes(credentialToEdit.notes || "");
      setTags(credentialToEdit.tags || "");
    } else {
      setWebsiteName("");
      setUrl("");
      setUsername("");
      setEmail("");
      setPassword("");
      setNotes("");
      setTags("");
    }
    setError(null);
    setShowGenerator(false);
    setShowPassword(false);
  }, [credentialToEdit, isOpen]);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    const payload = {
      website_name: websiteName,
      url: url || undefined,
      username,
      email: email || undefined,
      // On edit, an empty field means "keep the current password"
      password: password || undefined,
      notes: notes || undefined,
      tags: tags || undefined,
    };

    try {
      if (credentialToEdit) {
        await api.updateCredential(credentialToEdit.id, payload);
      } else {
        await api.createCredential(payload);
      }
      onSaveSuccess();
      onClose();
    } catch (err: any) {
      setError(err.message || "Failed to save credential");
    } finally {
      setLoading(false);
    }
  };

  const handleUseGeneratedPassword = (generatedPass: string) => {
    setPassword(generatedPass);
    setShowGenerator(false);
    setShowPassword(true);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto">
      <div className="relative w-full max-w-2xl bg-dark-900 border border-white/10 rounded-2xl shadow-2xl overflow-hidden flex flex-col md:flex-row animate-fade-in max-h-[90vh]">
        
        {/* Left side: Main form */}
        <div className="flex-1 p-6 overflow-y-auto max-h-[85vh] md:max-h-[90vh]">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-xl font-bold text-slate-100">
              {credentialToEdit ? "Edit Credential" : "Add Credential"}
            </h2>
            <button
              onClick={onClose}
              className="text-slate-400 hover:text-slate-200 p-1.5 rounded-lg hover:bg-white/5 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {error && (
            <div className="mb-4 p-3 bg-red-500/10 border border-red-500/20 text-red-400 text-xs rounded-xl">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
                  Website Name
                </label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                    <Globe className="w-4 h-4" />
                  </span>
                  <input
                    type="text"
                    required
                    placeholder="GitHub"
                    value={websiteName}
                    onChange={(e) => setWebsiteName(e.target.value)}
                    className="w-full pl-9 pr-4 py-2 rounded-xl glass-input text-xs"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
                  Website URL
                </label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                    <Globe className="w-4 h-4" />
                  </span>
                  <input
                    type="url"
                    placeholder="https://github.com"
                    value={url}
                    onChange={(e) => setUrl(e.target.value)}
                    className="w-full pl-9 pr-4 py-2 rounded-xl glass-input text-xs"
                  />
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
                  Username
                </label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                    <User className="w-4 h-4" />
                  </span>
                  <input
                    type="text"
                    required
                    placeholder="yashdeep123"
                    value={username}
                    onChange={(e) => setUsername(e.target.value)}
                    className="w-full pl-9 pr-4 py-2 rounded-xl glass-input text-xs"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
                  Email Address
                </label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                    <Mail className="w-4 h-4" />
                  </span>
                  <input
                    type="email"
                    placeholder="yash@gmail.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full pl-9 pr-4 py-2 rounded-xl glass-input text-xs"
                  />
                </div>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
                Password
              </label>
              <div className="relative">
                <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                  <Lock className="w-4 h-4" />
                </span>
                <input
                  type={showPassword ? "text" : "password"}
                  required={!credentialToEdit}
                  placeholder={credentialToEdit ? "Leave blank to keep current password" : "••••••••••••••••"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full pl-9 pr-24 py-2 rounded-xl glass-input text-xs font-mono"
                />
                <div className="absolute inset-y-0 right-0 pr-3 flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="text-slate-500 hover:text-slate-300 p-1"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                  <button
                    type="button"
                    onClick={() => setShowGenerator(!showGenerator)}
                    className={`flex items-center gap-1 text-[10px] px-2 py-1.5 rounded-lg border font-semibold transition-all ${
                      showGenerator
                        ? "bg-sky-500/10 border-sky-500/30 text-sky-400"
                        : "bg-dark-800 border-dark-700 text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    <Wand2 className="w-3.5 h-3.5" />
                    <span>Gen</span>
                  </button>
                </div>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
                Tags / Folders
              </label>
              <div className="relative">
                <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                  <Tag className="w-4 h-4" />
                </span>
                <input
                  type="text"
                  placeholder="work, personal, social (comma-separated)"
                  value={tags}
                  onChange={(e) => setTags(e.target.value)}
                  className="w-full pl-9 pr-4 py-2 rounded-xl glass-input text-xs"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
                Notes
              </label>
              <div className="relative">
                <span className="absolute top-3 left-3 flex items-center text-slate-500 pointer-events-none">
                  <FileText className="w-4 h-4" />
                </span>
                <textarea
                  placeholder="Add secret notes or recovery codes here..."
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  rows={3}
                  className="w-full pl-9 pr-4 py-2 rounded-xl glass-input text-xs resize-none"
                />
              </div>
            </div>

            <div className="flex gap-3 justify-end pt-4 border-t border-dark-700/50 mt-6">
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
                {loading ? "Saving..." : credentialToEdit ? "Save Changes" : "Add Credential"}
              </button>
            </div>
          </form>
        </div>

        {/* Right side: Password Generator Panel */}
        {showGenerator && (
          <div className="w-full md:w-[320px] bg-dark-950/80 border-t md:border-t-0 md:border-l border-white/5 p-6 flex flex-col justify-center animate-fade-in max-h-[85vh] md:max-h-[90vh] overflow-y-auto">
            <PasswordGenerator onUsePassword={handleUseGeneratedPassword} />
          </div>
        )}

      </div>
    </div>
  );
}
