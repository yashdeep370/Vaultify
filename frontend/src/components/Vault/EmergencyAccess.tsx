import React, { useState, useEffect } from "react";
import { Shield, ShieldAlert, Plus, Trash2, Clock, Check, RefreshCw, Phone, User, CheckCircle2, ShieldX, Ban } from "lucide-react";
import { api } from "../../utils/api";

interface EmergencyAccessProps {
  refreshTrigger: number;
  onRefreshNeeded: () => void;
}

export default function EmergencyAccess({ refreshTrigger, onRefreshNeeded }: EmergencyAccessProps) {
  const [contacts, setContacts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Form states
  const [contactEmail, setContactEmail] = useState("");
  const [contactPhone, setContactPhone] = useState("");
  const [waitDays, setWaitDays] = useState<number>(30);
  const [adding, setAdding] = useState(false);

  const currentUserEmail = localStorage.getItem("userEmail");

  const fetchContacts = async () => {
    setLoading(true);
    try {
      const res = await api.getEmergencyContacts();
      setContacts(res);
    } catch (err: any) {
      setError(err.message || "Failed to load emergency contacts");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchContacts();
  }, [refreshTrigger]);

  const handleAddContact = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setAdding(true);
    try {
      await api.addEmergencyContact(contactEmail, contactPhone || null, waitDays);
      setContactEmail("");
      setContactPhone("");
      setWaitDays(30);
      fetchContacts();
      onRefreshNeeded();
    } catch (err: any) {
      setError(err.message || "Failed to add emergency contact");
    } finally {
      setAdding(false);
    }
  };

  const handleApprove = async (contactId: number) => {
    try {
      await api.approveEmergencyContact(contactId);
      fetchContacts();
      onRefreshNeeded();
    } catch (err: any) {
      alert(err.message || "Failed to approve contact invite");
    }
  };

  const handleClaim = async (contactId: number) => {
    if (!confirm("Are you sure you want to initiate emergency vault claim? An email security alert will be sent immediately to the owner.")) return;
    try {
      await api.claimEmergencyAccess(contactId);
      fetchContacts();
      onRefreshNeeded();
    } catch (err: any) {
      alert(err.message || "Failed to claim access");
    }
  };

  const handleVeto = async (contactId: number) => {
    if (!confirm("Are you sure you want to VETO/REJECT this claim? This will immediately cancel the countdown timer and block access.")) return;
    try {
      await api.vetoEmergencyClaim(contactId);
      fetchContacts();
      onRefreshNeeded();
    } catch (err: any) {
      alert(err.message || "Failed to veto claim");
    }
  };

  const handleRevoke = async (contactId: number) => {
    if (!confirm("Are you sure you want to revoke this emergency trust connection?")) return;
    try {
      await api.deleteEmergencyContact(contactId);
      fetchContacts();
      onRefreshNeeded();
    } catch (err: any) {
      alert(err.message || "Failed to revoke contact");
    }
  };

  if (loading && contacts.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-20 text-slate-400">
        <RefreshCw className="w-8 h-8 animate-spin text-indigo-500 mb-2" />
        <p className="text-xs">Loading emergency configuration...</p>
      </div>
    );
  }

  // Partition contacts
  // Sent trusts: contacts listed by the user (where current user email is owner_email)
  const sentTrusts = contacts.filter((c) => c.owner_email === currentUserEmail);
  
  // Received trusts: user is listed as contact (where current user email is contact_email)
  const receivedTrusts = contacts.filter((c) => c.contact_email === currentUserEmail);

  return (
    <div className="space-y-6 animate-fade-in">

      {/* Grid: Left Column Form + Contacts Listed, Right Column Received */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Left 1: Configure Contacts Form */}
        <div className="lg:col-span-1 glass-card border border-white/5 rounded-2xl p-5 flex flex-col justify-between">
          <div>
            <h3 className="text-sm font-bold text-slate-100 mb-4 flex items-center gap-1.5">
              <Plus className="w-4.5 h-4.5 text-sky-400" />
              <span>Add Recovery Contact</span>
            </h3>
            <p className="text-[11px] text-slate-400 leading-relaxed mb-4">
              Nominate a trusted individual who can request read access to your vault in the event of prolonged account inactivity.
            </p>

            <form onSubmit={handleAddContact} className="space-y-3.5">
              <div>
                <label className="block text-[10px] font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
                  Contact Email
                </label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                    <User className="w-3.5 h-3.5" />
                  </span>
                  <input
                    type="email"
                    required
                    placeholder="trustee@company.com"
                    value={contactEmail}
                    onChange={(e) => setContactEmail(e.target.value)}
                    className="w-full pl-9 pr-4 py-1.5 rounded-xl glass-input text-xs"
                  />
                </div>
              </div>

              <div>
                <label className="block text-[10px] font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
                  Contact Phone (Optional)
                </label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                    <Phone className="w-3.5 h-3.5" />
                  </span>
                  <input
                    type="tel"
                    placeholder="+91 99999 99999"
                    value={contactPhone}
                    onChange={(e) => setContactPhone(e.target.value)}
                    className="w-full pl-9 pr-4 py-1.5 rounded-xl glass-input text-xs"
                  />
                </div>
              </div>

              <div>
                <label className="block text-[10px] font-semibold text-slate-400 mb-1.5 uppercase tracking-wider">
                  Inactivity Wait Period (Days)
                </label>
                <div className="relative">
                  <span className="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 pointer-events-none">
                    <Clock className="w-3.5 h-3.5" />
                  </span>
                  <input
                    type="number"
                    required
                    min="0"
                    placeholder="30"
                    value={waitDays}
                    onChange={(e) => setWaitDays(parseInt(e.target.value) || 0)}
                    className="w-full pl-9 pr-4 py-1.5 rounded-xl glass-input text-xs"
                  />
                </div>
              </div>

              <button
                type="submit"
                disabled={adding}
                className="w-full mt-2 py-2 rounded-xl bg-gradient-to-r from-sky-500 to-indigo-500 hover:from-sky-600 hover:to-indigo-600 text-white font-bold transition-all text-xs disabled:opacity-50"
              >
                {adding ? "Adding Contact..." : "Invite Contact"}
              </button>
            </form>
          </div>
        </div>

        {/* Left 2: Your Recovery Contacts (People you trust) */}
        <div className="lg:col-span-2 glass-card border border-white/5 rounded-2xl p-5 space-y-4">
          <div className="flex justify-between items-center pb-2 border-b border-dark-800">
            <h3 className="text-sm font-bold text-slate-100 flex items-center gap-1.5">
              <Shield className="w-4.5 h-4.5 text-sky-400" />
              <span>Your Trusted Contacts</span>
            </h3>
            <button onClick={fetchContacts} className="text-[10px] text-slate-400 hover:text-slate-200">
              Refresh
            </button>
          </div>

          {sentTrusts.length === 0 ? (
            <div className="text-center py-10 text-slate-500 text-xs">
              <p>You haven't added any emergency contacts yet.</p>
            </div>
          ) : (
            <div className="space-y-3">
              {sentTrusts.map((c: any) => {
                const isClaimActive = c.access_requested_at !== null;
                return (
                  <div
                    key={c.id}
                    className={`border rounded-xl p-4 transition-all ${
                      isClaimActive
                        ? "bg-red-500/5 border-red-500/30"
                        : "bg-dark-900/30 border-dark-800 hover:border-dark-700"
                    }`}
                  >
                    <div className="flex justify-between items-start">
                      <div className="space-y-1">
                        <p className="text-xs font-bold text-slate-200">{c.contact_email}</p>
                        {c.contact_phone && (
                          <p className="text-[10px] text-slate-400 flex items-center gap-1 font-mono">
                            <Phone className="w-3 h-3 text-slate-500" />
                            <span>{c.contact_phone}</span>
                          </p>
                        )}
                        <p className="text-[10px] text-slate-500 flex items-center gap-1.5 mt-1">
                          <Clock className="w-3 h-3" />
                          <span>Wait duration: <strong>{c.wait_days} days</strong></span>
                          <span>•</span>
                          <span className={`capitalize font-bold ${c.status === "approved" ? "text-emerald-400" : "text-amber-500"}`}>
                            {c.status}
                          </span>
                        </p>
                      </div>

                      <div className="flex gap-1.5">
                        {isClaimActive ? (
                          <button
                            onClick={() => handleVeto(c.id)}
                            className="flex items-center gap-1 text-[10px] font-bold text-red-400 bg-red-500/10 border border-red-500/20 hover:bg-red-500/20 rounded-lg px-2.5 py-1.5 transition-all"
                          >
                            <Ban className="w-3.5 h-3.5" />
                            <span>VETO CLAIM</span>
                          </button>
                        ) : (
                          <button
                            onClick={() => handleRevoke(c.id)}
                            className="p-1.5 text-slate-500 hover:text-red-400 hover:bg-white/5 rounded-lg transition-all"
                            title="Remove Trustee"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        )}
                      </div>
                    </div>

                    {isClaimActive && (
                      <div className="mt-3 p-2 bg-red-950/20 border border-red-500/15 rounded-lg text-[10px] text-red-400 flex items-start gap-1.5 leading-relaxed animate-pulse">
                        <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
                        <div>
                          <strong>Warning: Emergency recovery initiated!</strong> Access to your vault will be granted to {c.contact_email} unless you veto this claim. Log in before the wait period ends to override.
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Section 2: Vaults Entrusted to You */}
      <div className="glass-card border border-white/5 rounded-2xl p-5">
        <h3 className="text-sm font-bold text-slate-100 pb-2 border-b border-dark-800 mb-4 flex items-center gap-1.5">
          <ShieldAlert className="w-4.5 h-4.5 text-indigo-400" />
          <span>Vaults Entrusted to You</span>
        </h3>

        {receivedTrusts.length === 0 ? (
          <div className="text-center py-8 text-slate-500 text-xs">
            <p>No other users have nominated you as an emergency contact.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-dark-800 text-slate-500 font-bold uppercase text-[9px] tracking-wider">
                  <th className="py-2.5 px-3">Owner Account</th>
                  <th className="py-2.5 px-3">Wait Period</th>
                  <th className="py-2.5 px-3">Status</th>
                  <th className="py-2.5 px-3">Claim Progress</th>
                  <th className="py-2.5 px-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {receivedTrusts.map((c: any) => {
                  const isClaimed = c.access_requested_at !== null;
                  
                  // Compute if waiting duration has passed
                  let timePassed = false;
                  let timeLeftStr = "";
                  
                  if (isClaimed) {
                    const claimTime = new Date(c.access_requested_at).getTime();
                    const now = new Date().getTime();
                    const diffDays = (now - claimTime) / (1000 * 60 * 60 * 24);
                    timePassed = diffDays >= c.wait_days;
                    
                    if (timePassed) {
                      timeLeftStr = "Access Unlocked";
                    } else {
                      const remainDays = Math.ceil(c.wait_days - diffDays);
                      timeLeftStr = `${remainDays} days remaining`;
                    }
                  }

                  return (
                    <tr key={c.id} className="border-b border-dark-800/40 hover:bg-white/1 transition-colors text-slate-300">
                      <td className="py-3 px-3">
                        <div>
                          <p className="font-semibold text-slate-100">{c.owner_name}</p>
                          <p className="text-[10px] text-slate-500 font-mono">{c.owner_email}</p>
                        </div>
                      </td>
                      <td className="py-3 px-3 font-semibold text-slate-400">{c.wait_days} Days</td>
                      <td className="py-3 px-3">
                        {c.status === "pending" ? (
                          <span className="text-[9px] font-bold px-2 py-0.5 rounded-full border border-amber-500/20 bg-amber-500/10 text-amber-500">
                            PENDING ACCEPTANCE
                          </span>
                        ) : (
                          <span className="text-[9px] font-bold px-2 py-0.5 rounded-full border border-emerald-500/20 bg-emerald-500/10 text-emerald-400">
                            APPROVED
                          </span>
                        )}
                      </td>
                      <td className="py-3 px-3">
                        {isClaimed ? (
                          <span className={`text-[10px] font-bold px-2 py-0.75 rounded ${
                            timePassed ? "text-emerald-400 bg-emerald-500/5 border border-emerald-500/15" : "text-amber-400 bg-amber-500/5 border border-amber-500/15"
                          }`}>
                            {timeLeftStr}
                          </span>
                        ) : (
                          <span className="text-slate-500 text-[10px]">No Active Claim</span>
                        )}
                      </td>
                      <td className="py-3 px-3 text-right">
                        <div className="flex justify-end gap-1.5">
                          {c.status === "pending" && (
                            <button
                              onClick={() => handleApprove(c.id)}
                              className="inline-flex items-center gap-1 text-[10px] font-bold text-emerald-400 bg-emerald-500/5 hover:bg-emerald-500/10 border border-emerald-500/20 rounded-lg px-2.5 py-1.5 transition-all"
                            >
                              <CheckCircle2 className="w-3.5 h-3.5" />
                              <span>Approve Request</span>
                            </button>
                          )}
                          
                          {c.status === "approved" && !isClaimed && (
                            <button
                              onClick={() => handleClaim(c.id)}
                              className="inline-flex items-center gap-1 text-[10px] font-bold text-sky-400 bg-sky-500/5 hover:bg-sky-500/10 border border-sky-500/20 rounded-lg px-2.5 py-1.5 transition-all"
                            >
                              <ShieldAlert className="w-3.5 h-3.5" />
                              <span>Initiate Vault Claim</span>
                            </button>
                          )}

                          {isClaimed && timePassed && (
                            <span className="text-[10px] font-bold text-emerald-400 flex items-center gap-1 bg-emerald-500/5 border border-emerald-500/15 px-2 py-1.5 rounded-lg">
                              <Check className="w-3.5 h-3.5" />
                              <span>Passwords Decrypted</span>
                            </span>
                          )}

                          {isClaimed && !timePassed && (
                            <span className="text-[10px] text-slate-500 italic px-2 py-1.5">
                              Awaiting Countdown...
                            </span>
                          )}

                          <button
                            onClick={() => handleRevoke(c.id)}
                            className="p-1.5 text-slate-500 hover:text-red-400 hover:bg-white/5 rounded-lg transition-all"
                            title="Opt Out of Trust"
                          >
                            <Ban className="w-4 h-4" />
                          </button>
                        </div>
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
