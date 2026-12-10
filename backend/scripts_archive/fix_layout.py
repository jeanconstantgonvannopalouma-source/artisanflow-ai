import os

# Trouver le chemin vers frontend
frontend_dir = os.path.join("..", "frontend")
if not os.path.exists(frontend_dir):
    frontend_dir = "frontend"

src_dir = os.path.join(frontend_dir, "src")
app_dir = os.path.join(src_dir, "app")
components_dir = os.path.join(src_dir, "components")

# 1. Réécriture propre de MobileNav.tsx
mobile_nav_code = '''"use client";
import React from 'react';

export default function MobileNav() {
    return (
        <nav className="md:hidden fixed bottom-0 left-0 right-0 bg-slate-900/95 backdrop-blur-md border-t border-slate-800 px-6 py-2.5 flex justify-between items-center z-50">
            <button 
                onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
                className="flex flex-col items-center gap-1 text-slate-400 hover:text-white transition-colors"
            >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />
                </svg>
                <span className="text-[10px] font-medium">Accueil</span>
            </button>
            <button 
                onClick={() => {
                    window.scrollTo({ top: 400, behavior: 'smooth' });
                }}
                className="flex flex-col items-center gap-1 text-slate-400 hover:text-white transition-colors"
            >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
                </svg>
                <span className="text-[10px] font-medium">Planning</span>
            </button>
            <div className="-mt-8">
                <button 
                    onClick={() => {
                        window.scrollTo({ top: 0, behavior: 'smooth' });
                    }}
                    className="bg-blue-600 hover:bg-blue-700 p-3.5 rounded-full shadow-lg shadow-blue-600/40 text-white border-4 border-slate-900 transition-transform active:scale-95"
                    title="Dicter ou ajouter"
                >
                    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 4v16m8-8H4" />
                    </svg>
                </button>
            </div>
            <button 
                onClick={() => {
                    window.scrollTo({ top: 800, behavior: 'smooth' });
                }}
                className="flex flex-col items-center gap-1 text-slate-400 hover:text-white transition-colors"
            >
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                </svg>
                <span className="text-[10px] font-medium">Clients</span>
            </button>
            <button 
                onClick={() => {
                    window.scrollTo({ top: 1200, behavior: 'smooth' });
                }}
                className="flex flex-col items-center gap-1 text-slate-400 hover:text-white transition-colors"
            >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 10h18M7 15h1m4 0h1m-7 4h12a2 2 0 002-2V5a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                </svg>
                <span className="text-[10px] font-medium">Devis</span>
            </button>
        </nav>
    );
}
'''
with open(os.path.join(components_dir, "MobileNav.tsx"), "w", encoding="utf-8") as f:
    f.write(mobile_nav_code)
print("1/2 - MobileNav.tsx généré.")

# 2. Réécriture propre de layout.tsx avec import explicite
layout_code = '''import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import MobileNav from "../components/MobileNav";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "ArtisanFlow AI - Marc Plomberie SARL",
  description: "OS Administratif et Financier pour Artisans du Bâtiment",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="fr" className="h-full bg-slate-50">
      <head>
        <link rel="manifest" href="/manifest.json" />
        <meta name="apple-mobile-web-app-capable" content="yes" />
        <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
        <meta name="theme-color" content="#1e3a8a" />
      </head>
      <body className={`${inter.className} min-h-full flex flex-col antialiased`} suppressHydrationWarning>
        {children}
        <MobileNav />
      </body>
    </html>
  );
}
'''
with open(os.path.join(app_dir, "layout.tsx"), "w", encoding="utf-8") as f:
    f.write(layout_code)
print("2/2 - layout.tsx corrigé avec tous les imports.")
print("✅ Correction terminée sans erreur !")
