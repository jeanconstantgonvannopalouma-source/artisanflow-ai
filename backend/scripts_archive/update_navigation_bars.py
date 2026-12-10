import os

header_path = os.path.join("..", "frontend", "src", "components", "Header.tsx")
mobilenav_path = os.path.join("..", "frontend", "src", "components", "MobileNav.tsx")

# 1. Mise a jour Header.tsx
header_code = """\"use client\";

import React from \"react\";
import Link from \"next/link\";
import { usePathname } from \"next/navigation\";
import { Wrench, CalendarCheck, Settings, Home, HardHat } from \"lucide-react\";

export default function Header() {
  const pathname = usePathname();

  const links = [
    { href: \"/\", label: \"Tableau de Bord\", icon: Home },
    { href: \"/interventions\", label: \"Chantiers & Terrain\", icon: HardHat },
    { href: \"/settings\", label: \"Paramètres & Tarifs\", icon: Settings },
  ];

  return (
    <header className=\"bg-white border-b border-slate-200 sticky top-0 z-40 shadow-xs\">
      <div className=\"max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between\">
        {/* Logo & Slogan */}
        <div className=\"flex items-center gap-3\">
          <Link href=\"/\" className=\"flex items-center gap-2.5 group\">
            <div className=\"w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center text-white shadow-md shadow-blue-500/20 group-hover:scale-105 transition\">
              <Wrench className=\"w-5 h-5\" />
            </div>
            <div>
              <div className=\"font-bold text-slate-900 text-lg leading-tight tracking-tight\">
                ArtisanFlow <span className=\"text-blue-600 font-black\">AI</span>
              </div>
              <p className=\"text-[11px] text-slate-500 font-medium leading-none\">
                BTP & Rénovation
              </p>
            </div>
          </Link>
        </div>

        {/* Desktop Navigation */}
        <nav className=\"hidden md:flex items-center gap-1.5\">
          {links.map((link) => {
            const Icon = link.icon;
            const isActive = pathname === link.href;
            return (
              <Link
                key={link.href}
                href={link.href}
                className={`flex items-center gap-2 px-3.5 py-2 rounded-lg text-sm font-semibold transition ${
                  isActive
                    ? \"bg-blue-50 text-blue-700 shadow-xs\"
                    : \"text-slate-600 hover:text-slate-900 hover:bg-slate-100\"
                }`}
              >
                <Icon className={`w-4 h-4 ${isActive ? \"text-blue-600\" : \"text-slate-400\"}`} />
                {link.label}
              </Link>
            );
          })}
        </nav>

        {/* Status Badge */}
        <div className=\"flex items-center gap-2\">
          <span className=\"inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200\">
            <span className=\"w-2 h-2 rounded-full bg-emerald-500 animate-pulse\"></span>
            IA Connectée
          </span>
        </div>
      </div>
    </header>
  );
}
"""

with open(header_path, "w", encoding="utf-8") as f:
    f.write(header_code)
print("Header.tsx mis a niveau avec succes !")

# 2. Mise a jour MobileNav.tsx
mobilenav_code = """\"use client\";

import React from \"react\";
import Link from \"next/link\";
import { usePathname } from \"next/navigation\";
import { Home, HardHat, Settings, Mic } from \"lucide-react\";

export default function MobileNav() {
  const pathname = usePathname();

  const links = [
    { href: \"/\", label: \"Accueil\", icon: Home },
    { href: \"/interventions\", label: \"Chantiers\", icon: HardHat },
    { href: \"/settings\", label: \"Tarifs\", icon: Settings },
  ];

  return (
    <div className=\"md:hidden fixed bottom-0 left-0 right-0 bg-white/95 backdrop-blur-md border-t border-slate-200 z-50 px-6 py-2 shadow-lg flex items-center justify-around\">
      {links.map((link) => {
        const Icon = link.icon;
        const isActive = pathname === link.href;
        return (
          <Link
            key={link.href}
            href={link.href}
            className={`flex flex-col items-center gap-1 py-1 px-3 rounded-lg text-xs font-medium transition ${
              isActive ? \"text-blue-600 font-bold\" : \"text-slate-500 hover:text-slate-900\"
            }`}
          >
            <Icon className={`w-5 h-5 ${isActive ? \"text-blue-600\" : \"text-slate-400\"}`} />
            <span>{link.label}</span>
          </Link>
        );
      })}
    </div>
  );
}
"""

with open(mobilenav_path, "w", encoding="utf-8") as f:
    f.write(mobilenav_code)
print("MobileNav.tsx mis a niveau avec succes !")
