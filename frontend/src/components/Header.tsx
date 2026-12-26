"use client";
import React, { useState } from "react";
import Link from "next/link";
import { Wrench, Settings, LayoutDashboard, Calendar, Users, LogOut } from "lucide-react";
import CompanySettingsModal from "./CompanySettings";
import { createClient } from "@/lib/supabase/client";
import { useRouter } from "next/navigation";

interface HeaderProps {
  tenantId?: string;
  activeTab?: 'dashboard' | 'planning' | 'clients';
  onTabChange?: (tab: 'dashboard' | 'planning' | 'clients') => void;
  onOpenSettings?: () => void;
}

export default function Header({ tenantId, activeTab, onTabChange, onOpenSettings }: HeaderProps) {
  const [settingsOpen, setSettingsOpen] = useState(false);
  const router = useRouter();

  const handleOpenSettings = () => {
    if (onOpenSettings) {
      onOpenSettings();
    } else {
      setSettingsOpen(true);
    }
  };

  const handleSignOut = async () => {
    try {
      const supabase = createClient();
      await supabase.auth.signOut();
      router.push("/login");
    } catch {
      router.push("/login");
    }
  };

  return (
    <>
      <header className="bg-white border-b border-slate-200 sticky top-0 z-40 shadow-xs">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          
          {/* Logo & Marque SaaS BTP */}
          <div className="flex items-center gap-3">
            <Link href="/" className="flex items-center gap-2.5 group">
              <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center text-white shadow-md shadow-blue-500/20 group-hover:scale-105 transition">
                <Wrench className="w-5 h-5" />
              </div>
              <div>
                <div className="font-bold text-slate-900 text-lg leading-tight tracking-tight">
                  ArtisanFlow <span className="text-blue-600 font-black">AI</span>
                </div>
                <p className="text-[11px] text-slate-500 font-medium leading-none">
                  BTP & Rénovation
                </p>
              </div>
            </Link>
          </div>

          {/* Navigation Rapide Header (si onTabChange fourni) */}
          {onTabChange && (
            <nav className="hidden md:flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => onTabChange('dashboard')}
                className={`flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-bold transition ${
                  activeTab === 'dashboard'
                    ? "bg-blue-50 text-blue-700 shadow-xs"
                    : "text-slate-600 hover:text-slate-900 hover:bg-slate-100"
                }`}
              >
                <LayoutDashboard className="w-4 h-4 text-blue-600" />
                Tableau de Bord
              </button>

              <button
                type="button"
                onClick={() => onTabChange('planning')}
                className={`flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-bold transition ${
                  activeTab === 'planning'
                    ? "bg-blue-50 text-blue-700 shadow-xs"
                    : "text-slate-600 hover:text-slate-900 hover:bg-slate-100"
                }`}
              >
                <Calendar className="w-4 h-4 text-blue-600" />
                Planning Chantier
              </button>

              <button
                type="button"
                onClick={() => onTabChange('clients')}
                className={`flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-bold transition ${
                  activeTab === 'clients'
                    ? "bg-blue-50 text-blue-700 shadow-xs"
                    : "text-slate-600 hover:text-slate-900 hover:bg-slate-100"
                }`}
              >
                <Users className="w-4 h-4 text-blue-600" />
                Hub Clients 360°
              </button>
            </nav>
          )}

          {/* Actions Droite : Paramètres, Déconnexion & Statut IA */}
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={handleOpenSettings}
              className="flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-bold text-slate-700 bg-slate-100 hover:bg-slate-200 transition shadow-xs"
            >
              <Settings className="w-4 h-4 text-slate-500" />
              <span className="hidden sm:inline">Paramètres</span>
            </button>

            <button
              type="button"
              onClick={handleSignOut}
              title="Se déconnecter"
              className="flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-bold text-rose-700 bg-rose-50 hover:bg-rose-100 transition border border-rose-200/80 shadow-xs"
            >
              <LogOut className="w-4 h-4" />
              <span className="hidden sm:inline">Déconnexion</span>
            </button>

            <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-bold bg-emerald-50 text-emerald-700 border border-emerald-200/80 shadow-xs">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
              IA Connectée
            </span>
          </div>
        </div>
      </header>

      {/* Modal Paramètres Entreprise */}
      <CompanySettingsModal
        isOpen={settingsOpen}
        onClose={() => setSettingsOpen(false)}
      />
    </>
  );
}
