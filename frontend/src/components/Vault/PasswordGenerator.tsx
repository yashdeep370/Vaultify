import React, { useState, useEffect } from "react";
import { Copy, RefreshCw, Check } from "lucide-react";

interface PasswordGeneratorProps {
  onUsePassword?: (password: string) => void;
}

export default function PasswordGenerator({ onUsePassword }: PasswordGeneratorProps) {
  const [length, setLength] = useState<number>(16);
  const [uppercase, setUppercase] = useState<boolean>(true);
  const [lowercase, setLowercase] = useState<boolean>(true);
  const [numbers, setNumbers] = useState<boolean>(true);
  const [symbols, setSymbols] = useState<boolean>(true);
  const [password, setPassword] = useState<string>("");
  const [copied, setCopied] = useState<boolean>(false);

  const generatePassword = () => {
    let charset = "";
    if (uppercase) charset += "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
    if (lowercase) charset += "abcdefghijklmnopqrstuvwxyz";
    if (numbers) charset += "0123456789";
    if (symbols) charset += "!@#$%^&*()_+-=[]{}|;:',.<>?/`~";

    if (charset === "") {
      setPassword("Please select at least one option");
      return;
    }

    let result = "";
    for (let i = 0; i < length; i++) {
      const randomIndex = Math.floor(Math.random() * charset.length);
      result += charset[randomIndex];
    }
    setPassword(result);
    setCopied(false);
  };

  useEffect(() => {
    generatePassword();
  }, [length, uppercase, lowercase, numbers, symbols]);

  const copyToClipboard = () => {
    if (!password || password === "Please select at least one option") return;
    navigator.clipboard.writeText(password);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const getStrength = () => {
    if (length < 8) return { label: "Very Weak", color: "text-red-500", bar: "bg-red-500 w-1/4" };
    
    let score = 0;
    if (uppercase) score++;
    if (lowercase) score++;
    if (numbers) score++;
    if (symbols) score++;
    if (length >= 12) score++;
    if (length >= 16) score++;

    if (score <= 2) return { label: "Weak", color: "text-red-400", bar: "bg-red-400 w-2/5" };
    if (score <= 4) return { label: "Medium", color: "text-yellow-500", bar: "bg-yellow-500 w-3/5" };
    if (score === 5) return { label: "Strong", color: "text-green-500", bar: "bg-green-500 w-4/5" };
    return { label: "Very Strong", color: "text-emerald-400", bar: "bg-emerald-400 w-full" };
  };

  const strength = getStrength();

  return (
    <div className="glass-card rounded-2xl p-6 w-full max-w-md mx-auto">
      <h2 className="text-xl font-bold mb-4 bg-clip-text text-transparent bg-gradient-to-r from-sky-400 to-indigo-400">
        Password Generator
      </h2>

      {/* Password display area */}
      <div className="flex items-center justify-between bg-dark-900/60 border border-dark-700/50 rounded-xl p-3 mb-4">
        <span className="font-mono text-lg break-all select-all flex-1 text-slate-100 pr-2">
          {password}
        </span>
        <div className="flex items-center gap-1.5 shrink-0">
          <button
            onClick={copyToClipboard}
            className="p-2 text-slate-400 hover:text-sky-400 hover:bg-dark-700/30 rounded-lg transition-all"
            title="Copy Password"
          >
            {copied ? <Check className="w-5 h-5 text-emerald-400" /> : <Copy className="w-5 h-5" />}
          </button>
          <button
            onClick={generatePassword}
            className="p-2 text-slate-400 hover:text-indigo-400 hover:bg-dark-700/30 rounded-lg transition-all"
            title="Regenerate"
          >
            <RefreshCw className="w-5 h-5" />
          </button>
        </div>
      </div>

      {/* Strength indicator */}
      <div className="mb-6">
        <div className="flex justify-between text-xs font-semibold mb-1 text-slate-400">
          <span>STRENGTH:</span>
          <span className={strength.color}>{strength.label.toUpperCase()}</span>
        </div>
        <div className="h-2 w-full bg-dark-800 rounded-full overflow-hidden">
          <div className={`h-full rounded-full transition-all duration-300 ${strength.bar}`}></div>
        </div>
      </div>

      {/* Length slider */}
      <div className="mb-6">
        <div className="flex justify-between text-sm font-medium mb-2">
          <span className="text-slate-300">Length:</span>
          <span className="text-sky-400 font-bold">{length}</span>
        </div>
        <input
          type="range"
          min="6"
          max="64"
          value={length}
          onChange={(e) => setLength(parseInt(e.target.value))}
          className="w-full h-1.5 bg-dark-800 rounded-lg appearance-none cursor-pointer accent-sky-500"
        />
      </div>

      {/* Options grid */}
      <div className="grid grid-cols-2 gap-4 mb-6">
        <label className="flex items-center gap-2 cursor-pointer group text-sm text-slate-300">
          <input
            type="checkbox"
            checked={uppercase}
            onChange={(e) => setUppercase(e.target.checked)}
            className="w-4 h-4 rounded text-sky-500 bg-dark-900 border-dark-700 focus:ring-sky-500 focus:ring-offset-dark-950 focus:ring-2"
          />
          <span className="group-hover:text-slate-100 transition-colors">Uppercase (A-Z)</span>
        </label>
        <label className="flex items-center gap-2 cursor-pointer group text-sm text-slate-300">
          <input
            type="checkbox"
            checked={lowercase}
            onChange={(e) => setLowercase(e.target.checked)}
            className="w-4 h-4 rounded text-sky-500 bg-dark-900 border-dark-700 focus:ring-sky-500 focus:ring-offset-dark-950 focus:ring-2"
          />
          <span className="group-hover:text-slate-100 transition-colors">Lowercase (a-z)</span>
        </label>
        <label className="flex items-center gap-2 cursor-pointer group text-sm text-slate-300">
          <input
            type="checkbox"
            checked={numbers}
            onChange={(e) => setNumbers(e.target.checked)}
            className="w-4 h-4 rounded text-sky-500 bg-dark-900 border-dark-700 focus:ring-sky-500 focus:ring-offset-dark-950 focus:ring-2"
          />
          <span className="group-hover:text-slate-100 transition-colors">Numbers (0-9)</span>
        </label>
        <label className="flex items-center gap-2 cursor-pointer group text-sm text-slate-300">
          <input
            type="checkbox"
            checked={symbols}
            onChange={(e) => setSymbols(e.target.checked)}
            className="w-4 h-4 rounded text-sky-500 bg-dark-900 border-dark-700 focus:ring-sky-500 focus:ring-offset-dark-950 focus:ring-2"
          />
          <span className="group-hover:text-slate-100 transition-colors">Symbols (&amp;#@)</span>
        </label>
      </div>

      {onUsePassword && (
        <button
          onClick={() => onUsePassword(password)}
          disabled={password === "Please select at least one option"}
          className="w-full py-2.5 px-4 bg-gradient-to-r from-sky-500 to-indigo-500 hover:from-sky-600 hover:to-indigo-600 text-white rounded-xl font-bold shadow-lg shadow-sky-500/10 hover:shadow-sky-500/20 active:scale-95 transition-all text-sm disabled:opacity-50 disabled:pointer-events-none"
        >
          Use This Password
        </button>
      )}
    </div>
  );
}
