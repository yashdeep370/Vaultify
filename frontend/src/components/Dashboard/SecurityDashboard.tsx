import React, { useState, useEffect } from "react";
import { ShieldAlert, AlertTriangle, Clock, RefreshCw, KeyRound, Edit2, ShieldCheck, Check } from "lucide-react";
import { api } from "../../utils/api";

interface SecurityDashboardProps {
  onEditCredential: (cred: any) => void;
  refreshTrigger: number;
}

export default function SecurityDashboard({ onEditCredential, refreshTrigger }: SecurityDashboardProps) {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"weak" | "reused" | "old">("weak");

  const fetchDashboardData = async () => {
    setLoading(true);
    try {
      const res = await api.getDashboardData();
      setData(res);
    } catch (err: any) {
      setError(err.message || "Failed to load dashboard data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboardData();
  }, [refreshTrigger]);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-slate-400">
        <RefreshCw className="w-8 h-8 animate-spin text-sky-500 mb-2" />
        <p className="text-xs">Analyzing vault security posture...</p>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="p-4 rounded-xl bg-red-500/10 border border-red-500/20 text-red-400 text-xs">
        {error || "Failed to load dashboard data"}
      </div>
    );
  }

  const {
    total_credentials,
    weak_passwords_count,
    reused_passwords_count,
    old_passwords_count,
    weak_credentials,
    reused_credentials,
    old_credentials,
  } = data;

  const getHealthScore = () => {
    if (total_credentials === 0) return 100;
    const issues = weak_passwords_count + (reused_passwords_count / 2) + (old_passwords_count / 3);
    const score = Math.max(0, Math.min(100, Math.round(100 - (issues / total_credentials) * 100)));
    return score;
  };

  const healthScore = getHealthScore();
  const scoreColor =
    healthScore > 80
      ? "text-emerald-400 border-emerald-500/20 bg-emerald-500/5"
      : healthScore > 50
      ? "text-yellow-400 border-yellow-500/20 bg-yellow-500/5"
      : "text-red-400 border-red-500/20 bg-red-500/5";

  const activeCredentials =
    activeTab === "weak"
      ? weak_credentials
      : activeTab === "reused"
      ? reused_credentials
      : old_credentials;

  return (
    <div className="space-y-6 animate-fade-in">
      
      {/* Top Banner: Health Score & Overview */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {/* Health score gauge */}
        <div className={`glass-card border rounded-2xl p-5 flex items-center justify-between col-span-1 md:col-span-1 ${scoreColor}`}>
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-1">Security Score</h3>
            <p className="text-3xl font-extrabold">{healthScore}%</p>
            <span className="text-[10px] opacity-80 mt-1 block">
              {healthScore > 80 ? "Excellent Protection" : healthScore > 50 ? "Needs Improvement" : "Vulnerable Vault"}
            </span>
          </div>
          <div className="p-3 bg-white/5 rounded-xl border border-white/5">
            {healthScore > 80 ? <ShieldCheck className="w-8 h-8" /> : <ShieldAlert className="w-8 h-8" />}
          </div>
        </div>

        {/* Quick summary stats */}
        <div className="glass-card border border-white/5 rounded-2xl p-5 md:col-span-2 flex flex-col justify-center">
          <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-2">Vault Health Statistics</h3>
          <div className="grid grid-cols-3 gap-2 text-center">
            <div className="bg-dark-900/40 p-2.5 rounded-xl border border-dark-800/40">
              <span className="text-[10px] text-slate-500 block uppercase font-medium">Passwords</span>
              <span className="text-lg font-bold text-slate-200">{total_credentials}</span>
            </div>
            <div className="bg-dark-900/40 p-2.5 rounded-xl border border-dark-800/40">
              <span className="text-[10px] text-slate-500 block uppercase font-medium">Healthy</span>
              <span className="text-lg font-bold text-emerald-400">
                {total_credentials - weak_passwords_count}
              </span>
            </div>
            <div className="bg-dark-900/40 p-2.5 rounded-xl border border-dark-800/40">
              <span className="text-[10px] text-slate-500 block uppercase font-medium">Issues</span>
              <span className="text-lg font-bold text-red-400">
                {weak_passwords_count + reused_passwords_count + old_passwords_count}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Tabs / Filter Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {/* Weak Passwords tab */}
        <button
          onClick={() => setActiveTab("weak")}
          className={`glass-card p-4 rounded-2xl text-left border transition-all flex items-center justify-between ${
            activeTab === "weak"
              ? "border-red-500/50 bg-red-500/5 shadow-lg shadow-red-500/2"
              : "border-white/5 hover:border-white/10"
          }`}
        >
          <div className="space-y-0.5">
            <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider block">Weak Passwords</span>
            <span className="text-2xl font-extrabold text-slate-100">{weak_passwords_count}</span>
            <span className="text-[10px] text-slate-400 block">Too short or simple</span>
          </div>
          <div className="p-2.5 bg-red-500/10 rounded-xl text-red-400 border border-red-500/10">
            <ShieldAlert className="w-5 h-5" />
          </div>
        </button>

        {/* Reused Passwords tab */}
        <button
          onClick={() => setActiveTab("reused")}
          className={`glass-card p-4 rounded-2xl text-left border transition-all flex items-center justify-between ${
            activeTab === "reused"
              ? "border-yellow-500/50 bg-yellow-500/5 shadow-lg shadow-yellow-500/2"
              : "border-white/5 hover:border-white/10"
          }`}
        >
          <div className="space-y-0.5">
            <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider block">Reused Passwords</span>
            <span className="text-2xl font-extrabold text-slate-100">{reused_passwords_count}</span>
            <span className="text-[10px] text-slate-400 block">Duplicated credentials</span>
          </div>
          <div className="p-2.5 bg-yellow-500/10 rounded-xl text-yellow-400 border border-yellow-500/10">
            <AlertTriangle className="w-5 h-5" />
          </div>
        </button>

        {/* Old Passwords tab */}
        <button
          onClick={() => setActiveTab("old")}
          className={`glass-card p-4 rounded-2xl text-left border transition-all flex items-center justify-between ${
            activeTab === "old"
              ? "border-sky-500/50 bg-sky-500/5 shadow-lg shadow-sky-500/2"
              : "border-white/5 hover:border-white/10"
          }`}
        >
          <div className="space-y-0.5">
            <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider block">Old Passwords</span>
            <span className="text-2xl font-extrabold text-slate-100">{old_passwords_count}</span>
            <span className="text-[10px] text-slate-400 block">Not updated in 90 days</span>
          </div>
          <div className="p-2.5 bg-sky-500/10 rounded-xl text-sky-400 border border-sky-500/10">
            <Clock className="w-5 h-5" />
          </div>
        </button>
      </div>

      {/* List of Vulnerable Accounts */}
      <div className="glass-card border border-white/5 rounded-2xl p-5">
        <h4 className="text-sm font-bold text-slate-200 mb-4 flex items-center gap-1.5 capitalize">
          {activeTab} Passwords Queue ({activeCredentials.length})
        </h4>

        {activeCredentials.length === 0 ? (
          <div className="text-center py-10 text-slate-400">
            <ShieldCheck className="w-10 h-10 text-emerald-400/80 mx-auto mb-2" />
            <p className="text-xs font-semibold">No issues found in this category!</p>
            <p className="text-[10px] text-slate-500 mt-0.5">Your credentials look secure.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-dark-800 text-slate-400 font-bold uppercase text-[9px] tracking-wider">
                  <th className="py-2.5 px-3">Service</th>
                  <th className="py-2.5 px-3">Username</th>
                  <th className="py-2.5 px-3">Issue Reason</th>
                  <th className="py-2.5 px-3">Age</th>
                  <th className="py-2.5 px-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody>
                {activeCredentials.map((cred: any) => {
                  const daysOld = Math.floor(
                    (new Date().getTime() - new Date(cred.updated_at).getTime()) / (1000 * 60 * 60 * 24)
                  );
                  return (
                    <tr
                      key={cred.id}
                      className="border-b border-dark-800/40 hover:bg-white/1 transition-colors group text-slate-300"
                    >
                      <td className="py-3 px-3 font-semibold text-slate-100">{cred.website_name}</td>
                      <td className="py-3 px-3 font-mono">{cred.username}</td>
                      <td className="py-3 px-3">
                        {activeTab === "weak" ? (
                          <span className="text-red-400 bg-red-500/10 border border-red-500/15 px-2 py-0.5 rounded text-[10px]">
                            Complexity Failed
                          </span>
                        ) : activeTab === "reused" ? (
                          <span className="text-yellow-400 bg-yellow-500/10 border border-yellow-500/15 px-2 py-0.5 rounded text-[10px]">
                            Duplicate Password
                          </span>
                        ) : (
                          <span className="text-sky-400 bg-sky-500/10 border border-sky-500/15 px-2 py-0.5 rounded text-[10px]">
                            Expired (90d+)
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-3 text-slate-400">{daysOld} days old</td>
                      <td className="py-3 px-3 text-right">
                        {cred.permission === "owner" || cred.permission === "edit" ? (
                          <button
                            onClick={() => onEditCredential(cred)}
                            className="inline-flex items-center gap-1 text-[10px] font-bold text-sky-400 hover:text-sky-300 bg-sky-500/5 hover:bg-sky-500/10 border border-sky-500/20 rounded-lg px-2.5 py-1.5 transition-all active:scale-95"
                          >
                            <Edit2 className="w-3 h-3" />
                            <span>Fix</span>
                          </button>
                        ) : (
                          <span className="text-[10px] text-slate-500">Read-Only</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
