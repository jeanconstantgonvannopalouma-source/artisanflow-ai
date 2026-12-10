import os

# Chemins
frontend_dir = os.path.join("..", "frontend")
if not os.path.exists(frontend_dir):
    frontend_dir = "frontend"

public_dir = os.path.join(frontend_dir, "public")
src_dir = os.path.join(frontend_dir, "src")
components_dir = os.path.join(src_dir, "components")

print("1/3 - Creation du Manifest PWA et des meta-tags mobiles...")

# 1. Creation du manifest.json
manifest_content = '''{
  "name": "ArtisanFlow AI",
  "short_name": "ArtisanFlow",
  "description": "Système d'exploitation pour artisans du bâtiment",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#0f172a",
  "theme_color": "#1e3a8a",
  "icons": [
    {
      "src": "https://cdn-icons-png.flaticon.com/512/1063/1063376.png",
      "sizes": "512x512",
      "type": "image/png",
      "purpose": "any maskable"
    }
  ]
}
'''
with open(os.path.join(public_dir, "manifest.json"), "w", encoding="utf-8") as f:
    f.write(manifest_content)

# 2. Mise a jour du Layout pour le support mobile (viewport, theme-color, manifest)
layout_path = os.path.join(src_dir, "app", "layout.tsx")
with open(layout_path, "r", encoding="utf-8") as f:
    layout_content = f.read()

if "manifest.json" not in layout_content:
    # Insertion des meta tags dans l'en-tete
    header_tags = '''    <link rel="manifest" href="/manifest.json" />
    <meta name="apple-mobile-web-app-capable" content="yes" />
    <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent" />
    <meta name="theme-color" content="#1e3a8a" />'''
    layout_content = layout_content.replace("</head>", f"{header_tags}\n  </head>")
    
    with open(layout_path, "w", encoding="utf-8") as f:
        f.write(layout_content)
    print("   -> Balises PWA ajoutées au layout.")

# 3. Creation de la barre de navigation mobile (MobileNav.tsx)
print("2/3 - Creation du composant MobileNav (Barre de pouce)...")
mobile_nav_code = '''"use client";
import React from 'react';

export default function MobileNav() {
    return (
        <div className="md:hidden fixed bottom-0 left-0 right-0 bg-slate-900 border-t border-slate-800 px-6 py-3 flex justify-between items-center z-50 pb-8">
            <button className="flex flex-col items-center gap-1 text-slate-400 hover:text-white transition-colors">
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />
                </svg>
                <span className="text-[10px] font-medium">Tableau</span>
            </button>
            <button className="flex flex-col items-center gap-1 text-slate-400 hover:text-white transition-colors">
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
                </svg>
                <span className="text-[10px] font-medium">Planning</span>
            </button>
            <div className="-mt-12">
                <button className="bg-blue-600 p-4 rounded-full shadow-lg shadow-blue-600/40 text-white border-4 border-slate-950">
                    <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 4v16m8-8H4" />
                    </svg>
                </button>
            </div>
            <button className="flex flex-col items-center gap-1 text-slate-400 hover:text-white transition-colors">
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                </svg>
                <span className="text-[10px] font-medium">Clients</span>
            </button>
            <button className="flex flex-col items-center gap-1 text-slate-400 hover:text-white transition-colors">
                <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 10h18M7 15h1m4 0h1m-7 4h12a2 2 0 002-2V5a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                </svg>
                <span className="text-[10px] font-medium">Devis</span>
            </button>
        </div>
    );
}
'''
with open(os.path.join(components_dir, "MobileNav.tsx"), "w", encoding="utf-8") as f:
    f.write(mobile_nav_code)

# 4. Injecter MobileNav dans le layout principal
if "MobileNav" not in layout_content:
    layout_content = layout_content.replace('import Sidebar', 'import Sidebar from "../components/Sidebar";\nimport MobileNav from "../components/MobileNav";')
    layout_content = layout_content.replace('{children}', '{children}\n            <MobileNav />')
    with open(layout_path, "w", encoding="utf-8") as f:
        f.write(layout_content)
    print("   -> MobileNav injecté dans le layout.")

# 5. Optimisation Responsive : Cacher la Sidebar sur mobile
sidebar_path = os.path.join(components_dir, "Sidebar.tsx")
if os.path.exists(sidebar_path):
    with open(sidebar_path, "r", encoding="utf-8") as f:
        sidebar_code = f.read()
    if "hidden md:flex" not in sidebar_code:
        sidebar_code = sidebar_code.replace('className="w-64', 'className="hidden md:flex w-64')
        with open(sidebar_path, "w", encoding="utf-8") as f:
            f.write(sidebar_code)
        print("3/3 - Sidebar masquée sur mobile pour laisser place à la MobileNav.")

print("\n📱 CONFIGURATION MOBILE TERMINEE !")
print("Marc peut maintenant :")
print("1. Ouvrir le site sur son iPhone/Android.")
print("2. 'Ajouter a l'ecran d'accueil'.")
print("3. L'utiliser comme une app native avec la barre de navigation en bas.")
