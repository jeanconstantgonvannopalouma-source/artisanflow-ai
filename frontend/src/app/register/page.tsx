"use client";
import { useState, useEffect, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Building2, LockKeyhole, Mail, UserPlus, User, Briefcase, AlertCircle } from "lucide-react";
import { createClient } from "@/lib/supabase/client";

export default function RegisterPage() {
  const router = useRouter();
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Au chargement, on nettoie toute session résiduelle pour garantir un environnement sain
  useEffect(() => {
    const supabase = createClient();
    supabase.auth.signOut().catch(() => {});
  }, []);

  const handleRegister = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError("");

    if (password.length < 6) {
      setError("Le mot de passe doit contenir au moins 6 caractères.");
      return;
    }

    setLoading(true);

    try {
      const supabase = createClient();
      const cleanEmail = email.trim().toLowerCase();

      const { data, error: authError } = await supabase.auth.signUp({
        email: cleanEmail,
        password,
        options: {
          data: {
            first_name: firstName.trim(),
            last_name: lastName.trim(),
            company_name: companyName.trim() || `Entreprise ${lastName.trim()}`,
            full_name: `${firstName.trim()} ${lastName.trim()}`.trim(),
          },
        },
      });

      if (authError) {
        throw authError;
      }

      // Détection stricte : Si l'utilisateur existe déjà, Supabase renvoie identities: []
      if (data?.user && Array.isArray(data.user.identities) && data.user.identities.length === 0) {
        setError("Un compte existe déjà avec cette adresse email. Veuillez vous connecter avec votre mot de passe.");
        setLoading(false);
        return;
      }

      // Redirection UNIQUE si une session authentifiée réelle a été créée
      if (data?.session) {
        router.replace("/workspace");
        router.refresh();
      } else {
        // Cas où la confirmation email est activée côté Supabase
        router.replace("/login?registered=true");
      }
    } catch (err: any) {
      console.error("Erreur inscription:", err);
      const msg = err?.message || "";
      if (msg.toLowerCase().includes("already registered") || msg.toLowerCase().includes("already exists")) {
        setError("Un compte existe déjà avec cet email. Veuillez vous connecter.");
      } else {
        setError(msg || "Impossible de créer le compte. Vérifiez vos informations.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen flex items-center justify-center bg-slate-50 px-4 py-10">
      <section className="w-full max-w-lg rounded-3xl bg-white p-8 shadow-xl border border-slate-100">
        <div className="flex flex-col items-center text-center mb-8">
          <div className="bg-blue-600 p-4 rounded-2xl text-white mb-4">
            <Building2 size={32} />
          </div>
          <h1 className="text-2xl font-black text-slate-900">
            ArtisanFlow AI
          </h1>
          <p className="text-sm text-slate-500 mt-2">
            Créez votre espace professionnel BTP en 30 secondes.
          </p>
        </div>

        <form onSubmit={handleRegister} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label
                htmlFor="register-firstname"
                className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1.5"
              >
                Prénom
              </label>
              <div className="relative">
                <User size={18} className="absolute left-3 top-3 text-slate-400" />
                <input
                  id="register-firstname"
                  type="text"
                  required
                  value={firstName}
                  onChange={(e) => setFirstName(e.target.value)}
                  className="w-full pl-10 pr-4 py-2.5 border border-slate-200 rounded-xl bg-white text-slate-900 focus:ring-2 focus:ring-blue-500 focus:outline-none text-sm"
                  placeholder="Jean"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="register-lastname"
                className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1.5"
              >
                Nom
              </label>
              <div className="relative">
                <User size={18} className="absolute left-3 top-3 text-slate-400" />
                <input
                  id="register-lastname"
                  type="text"
                  required
                  value={lastName}
                  onChange={(e) => setLastName(e.target.value)}
                  className="w-full pl-10 pr-4 py-2.5 border border-slate-200 rounded-xl bg-white text-slate-900 focus:ring-2 focus:ring-blue-500 focus:outline-none text-sm"
                  placeholder="Dupont"
                />
              </div>
            </div>
          </div>

          <div>
            <label
              htmlFor="register-company"
              className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1.5"
            >
              Nom de l'Entreprise / Raison Sociale
            </label>
            <div className="relative">
              <Briefcase size={18} className="absolute left-3 top-3 text-slate-400" />
              <input
                id="register-company"
                type="text"
                required
                value={companyName}
                onChange={(e) => setCompanyName(e.target.value)}
                className="w-full pl-10 pr-4 py-2.5 border border-slate-200 rounded-xl bg-white text-slate-900 focus:ring-2 focus:ring-blue-500 focus:outline-none text-sm"
                placeholder="Dupont Rénovation BTP"
              />
            </div>
          </div>

          <div>
            <label
              htmlFor="register-email"
              className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1.5"
            >
              Adresse email professionnelle
            </label>
            <div className="relative">
              <Mail size={18} className="absolute left-3 top-3 text-slate-400" />
              <input
                id="register-email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full pl-10 pr-4 py-2.5 border border-slate-200 rounded-xl bg-white text-slate-900 focus:ring-2 focus:ring-blue-500 focus:outline-none text-sm"
                placeholder="contact@dupont-btp.fr"
              />
            </div>
          </div>

          <div>
            <label
              htmlFor="register-password"
              className="block text-xs font-bold text-slate-700 uppercase tracking-wider mb-1.5"
            >
              Mot de passe
            </label>
            <div className="relative">
              <LockKeyhole size={18} className="absolute left-3 top-3 text-slate-400" />
              <input
                id="register-password"
                type="password"
                required
                autoComplete="new-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full pl-10 pr-4 py-2.5 border border-slate-200 rounded-xl bg-white text-slate-900 focus:ring-2 focus:ring-blue-500 focus:outline-none text-sm"
                placeholder="Minimum 6 caractères"
              />
            </div>
          </div>

          {error && (
            <div role="alert" className="rounded-xl bg-rose-50 border border-rose-200 p-3 text-xs text-rose-800 font-semibold flex items-center gap-2">
              <AlertCircle size={16} className="text-rose-600 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full flex justify-center items-center gap-2 py-3 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white font-bold transition shadow-md shadow-blue-600/20 text-sm mt-2"
          >
            <UserPlus size={18} />
            {loading ? "Création de votre espace..." : "Créer mon espace BTP"}
          </button>
        </form>

        <div className="mt-6 text-center text-sm space-y-2">
          <p className="text-slate-500 text-xs">
            Vous avez déjà un compte ?{" "}
            <Link href="/login" className="text-blue-600 font-bold hover:underline">
              Se connecter
            </Link>
          </p>
          <p>
            <Link href="/" className="text-slate-400 hover:text-slate-600 text-xs">
              &larr; Retour à l'accueil
            </Link>
          </p>
        </div>
      </section>
    </main>
  );
}
