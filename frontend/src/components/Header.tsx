"use client";

import React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Wrench, Settings, LayoutDashboard, Calendar, Users, LogOut } from "lucide-react";
import { supabase } from "@/lib/supabaseClient";

interface HeaderProps {
  tenantId?: string;
  activeTab?: 'dashboard' | 'planning' | 'clients';
  onTabChange?: (tab: 'dashboard' | 'planning' | 'clients') => void;
  onOpenSettings?: () => void;
}

export default function Header({ tenantId, activeTab, onTabChange, onOpenSettings }: HeaderProps) {
  const router = useRouter();

  const handleLogout = async () => {
    try {
      await supabase.auth.signOut();
      router.push("/login");
    } catch (err) {
      console.error("Erreur déconnexion:", err);
      router.push("/login");
    }
  };

  return (
    <header className="bg-white border-b border-slate-200 sticky top-0 z-40 shadow-xs">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        {/* Logo & Titre */}
        <div className="flex items-center gap-3">
          <Link href="/workspace" className="flex items-center gap-2 group">
            <div className="p-2 bg-blue-600 group-hover:bg-blue-700 text-white rounded-xl shadow-md shadow-blue-500/20 transition">
              <Wrench size={18} />
            </div>
            <div>
              <span className="font-black text-slate-900 text-sm tracking-tight block">ArtisanFlow AI</span>
              <span className="text-[10px] font-bold text-slate-400 block -mt-0.5">Édition BTP 2027</span>
            </div>
          </Link>
        </div>

        {/* Actions Rapides */}
        <div className="flex items-center gap-2 sm:gap-3">
          <Link
            href="/settings"
            className="flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-bold text-slate-700 bg-slate-100 hover:bg-slate-200 transition"
          >
            <Settings className="w-4 h-4 text-slate-500" />
            <span className="hidden sm:inline">Paramètres</span>
          </Link>

          <button
            type="button"
            onClick={handleLogout}
            title="Se déconnecter"
            className="p-2 rounded-xl text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition"
          >
            <LogOut size={16} />
          </button>
        </div>
      </div>
    </header>
  );
}
