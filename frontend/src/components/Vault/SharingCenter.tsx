import React, { useState, useEffect } from "react";
import { Share2, RefreshCw, Trash2, Shield, Eye, ShieldAlert, Check } from "lucide-react";
import { api } from "../../utils/api";

interface SharingCenterProps {
  refreshTrigger: number;
  onRefreshNeeded: () => void;
}

export default function SharingCenter({ refreshTrigger, onRefreshNeeded }: SharingCenterProps) {
  const [shares, setShares] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  const currentUserId = Number(localStorage.getItem("userId"));

  const fetchShares = async () => {
    setLoading(true);
    try {
      const res = await api.getShares();
      setShares(res);
    } catch (err: any) {
      setError(err.message || "Failed to load shares data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchShares();
  }, [refreshTrigger]);

  const handleUpdatePermission = async (shareId: number, permission: string) => {
    try {
      await api.updateSharePermission(shareId, permission);
      fetchShares();
      onRefreshNeeded();
    } catch (err: any) {
      alert(err.message || "Failed to update permission");
    }
  };

  const handleRevokeShare = async (shareId: number) => {
    if (!confirm("Are you sure you want to revoke share access for this account?")) return;
    try {
      await api.revokeShare(shareId);
      fetchShares();
      onRefreshNeeded();
    } catch (err: any) {
      alert(err.message || "Failed to revoke share access");
    }
  };

  if (loading && shares.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-slate-400">
        <RefreshCw className="w-8 h-8 animate-spin text-indigo-500 mb-2" />
        <p className="text-xs">Loading sharing dashboard...</p>
      </div>
    );
  }

  // Filter shares
  // Shared by me: shares where the recipient is NOT the current user
  // Wait, let's look at the database. In list_shares:
  // - shares_sent has shared_to_user_id (which is not current user)
  // - shares_received has shared_to_user_id == currentUserId
  // So we can partition them by matching shared_to_user_id.
  const sharedByMe = shares.filter((s) => s.shared_to_user_id !== currentUserId);
  const sharedWithMe = shares.filter((s) => s.shared_to_user_id === currentUserId);

  return (
    <div className="space-y-6 animate-fade-in">
      
      {/* Section 1: Credentials Shared by You */}
      <div className="glass-card border border-white/5 rounded-2xl p-5">
        <div className="flex justify-between items-center mb-4 pb-2 border-b border-dark-800">
          <div className="flex items-center gap-2">
            <Share2 className="w-4.5 h-4.5 text-sky-400" />
            <h3 className="text-sm font-bold text-slate-100">Credentials Shared by You</h3>
          </div>
          <button
            onClick={fetchShares}
            className="text-xs text-slate-400 hover:text-slate-200 transition-colors"
          >
            Refresh
          </button>
        </div>

        {error && (
          <div className="p-3 bg-red-500/10 border border-red-500/20 text-red-400 text-xs rounded-xl mb-4">
            {error}
          </div>
        )}

        {sharedByMe.length === 0 ? (
          <div className="text-center py-8 text-slate-500 text-xs">
            <p>You haven't shared any credentials yet.</p>
            <p className="text-[10px] text-slate-600 mt-1">
              Go to the Vault and click the Share icon on a card to grant access.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-dark-800 text-slate-500 font-bold uppercase text-[9px] tracking-wider">
                  <th className="py-2.5 px-3">Service</th>
                  <th className="py-2.5 px-3">Username</th>
                  <th className="py-2.5 px-3">Shared With</th>
                  <th className="py-2.5 px-3">Permissions</th>
                  <th className="py-2.5 px-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {sharedByMe.map((share: any) => (
                  <tr key={share.id} className="border-b border-dark-800/40 hover:bg-white/1 transition-colors text-slate-300">
                    <td className="py-3 px-3 font-semibold text-slate-100">{share.website_name}</td>
                    <td className="py-3 px-3 font-mono">{share.username}</td>
                    <td className="py-3 px-3">
                      <div>
                        <p className="font-medium text-slate-200">{share.shared_to_name}</p>
                        <p className="text-[10px] text-slate-500 font-mono">{share.shared_to_email}</p>
                      </div>
                    </td>
                    <td className="py-3 px-3">
                      <select
                        value={share.permission}
                        onChange={(e) => handleUpdatePermission(share.id, e.target.value)}
                        className="bg-dark-900 border border-dark-700/60 text-slate-300 text-[10px] font-medium rounded-lg px-2.5 py-1.5 focus:outline-none focus:ring-1 focus:ring-sky-500 cursor-pointer"
                      >
                        <option value="view">View Only</option>
                        <option value="edit">Can Edit</option>
                      </select>
                    </td>
                    <td className="py-3 px-3 text-right">
                      <button
                        onClick={() => handleRevokeShare(share.id)}
                        className="p-1.5 text-slate-500 hover:text-red-400 hover:bg-white/5 rounded-lg transition-all"
                        title="Revoke Share"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Section 2: Credentials Shared with You */}
      <div className="glass-card border border-white/5 rounded-2xl p-5">
        <div className="flex justify-between items-center mb-4 pb-2 border-b border-dark-800">
          <div className="flex items-center gap-2">
            <Shield className="w-4.5 h-4.5 text-indigo-400" />
            <h3 className="text-sm font-bold text-slate-100">Credentials Shared with You</h3>
          </div>
        </div>

        {sharedWithMe.length === 0 ? (
          <div className="text-center py-8 text-slate-500 text-xs">
            <p>No credentials have been shared with you yet.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-dark-800 text-slate-500 font-bold uppercase text-[9px] tracking-wider">
                  <th className="py-2.5 px-3">Service</th>
                  <th className="py-2.5 px-3">Username</th>
                  <th className="py-2.5 px-3">Permission Granted</th>
                  <th className="py-2.5 px-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {sharedWithMe.map((share: any) => (
                  <tr key={share.id} className="border-b border-dark-800/40 hover:bg-white/1 transition-colors text-slate-300">
                    <td className="py-3 px-3 font-semibold text-slate-100">{share.website_name}</td>
                    <td className="py-3 px-3 font-mono">{share.username}</td>
                    <td className="py-3 px-3">
                      {share.permission === "edit" ? (
                        <span className="text-[9px] font-bold px-2 py-0.5 rounded-full border border-yellow-500/20 bg-yellow-500/10 text-yellow-400">
                          EDITOR
                        </span>
                      ) : (
                        <span className="text-[9px] font-bold px-2 py-0.5 rounded-full border border-slate-600 bg-slate-800 text-slate-400">
                          READ-ONLY
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-3 text-right">
                      <button
                        onClick={() => handleRevokeShare(share.id)}
                        className="inline-flex items-center gap-1 text-[10px] text-slate-400 hover:text-red-400 hover:bg-white/5 border border-dark-700 hover:border-red-500/20 px-2 py-1 rounded-lg transition-all"
                        title="Remove Access"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                        <span>Remove</span>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

    </div>
  );
}
