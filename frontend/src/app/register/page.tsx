"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Building2, LockKeyhole, Mail, UserPlus, User } from "lucide-react";
import { createClient } from "@/lib/supabase/client";

export default function RegisterPage() {
  const router = useRouter();

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleRegister = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError("");
    setLoading(true);

    try {
      const supabase = createClient();

      const { data, error: authError } = await supabase.auth.signUp({
        email: email.trim(),
        password,
        options: {
          data: {
            full_name: fullName.trim(),
          },
          emailRedirectTo: `${window.location.origin}/workspace`,
        },
      });

      if (authError) {
        throw authError;
      }

      // Si Supabase renvoie une session directe ou nécessite une confirmation
      router.replace("/workspace");
      router.refresh();
    } catch (err: any) {
      setError(
        err?.message || "Création de compte impossible. Vérifie tes informations."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen flex items-center justify-center bg-slate-50 px-4 py-10">
      <section className="w-full max-w-md rounded-3xl bg-white p-8 shadow-xl border border-slate-100">

        <div className="flex flex-col items-center text-center mb-8">
          <div className="bg-blue-600 p-4 rounded-2xl text-white mb-4">
            <Building2 size={32} />
          </div>

          <h1 className="text-2xl font-black text-slate-900">
            ArtisanFlow AI
          </h1>

          <p className="text-sm text-slate-500 mt-2">
            Crée ton compte professionnel BTP gratuitement.
          </p>
        </div>

        <form onSubmit={handleRegister} className="space-y-5">
          <div>
            <label
              htmlFor="register-name"
              className="block text-sm font-semibold text-slate-700 mb-2"
            >
              Nom complet / Entreprise
            </label>

            <div className="relative">
              <User
                size={18}
                className="absolute left-3 top-3 text-slate-400"
              />

              <input
                id="register-name"
                type="text"
                required
                value={fullName}
                onChange={(event) => setFullName(event.target.value)}
                className="w-full pl-10 pr-4 py-3 border border-slate-200 rounded-xl bg-white text-slate-900 focus:ring-2 focus:ring-blue-500 focus:outline-none"
                placeholder="Jean Dupont (Plomberie)"
              />
            </div>
          </div>

          <div>
            <label
              htmlFor="register-email"
              className="block text-sm font-semibold text-slate-700 mb-2"
            >
              Adresse email
            </label>

            <div className="relative">
              <Mail
                size={18}
                className="absolute left-3 top-3 text-slate-400"
              />

              <input
                id="register-email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                className="w-full pl-10 pr-4 py-3 border border-slate-200 rounded-xl bg-white text-slate-900 focus:ring-2 focus:ring-blue-500 focus:outline-none"
                placeholder="contact@entreprise.fr"
              />
            </div>
          </div>

          <div>
            <label
              htmlFor="register-password"
              className="block text-sm font-semibold text-slate-700 mb-2"
            >
              Mot de passe
            </label>

            <div className="relative">
              <LockKeyhole
                size={18}
                className="absolute left-3 top-3 text-slate-400"
              />

              <input
                id="register-password"
                type="password"
                required
                autoComplete="new-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                className="w-full pl-10 pr-4 py-3 border border-slate-200 rounded-xl bg-white text-slate-900 focus:ring-2 focus:ring-blue-500 focus:outline-none"
                placeholder="Minimum 6 caractères"
              />
            </div>
          </div>

          {error && (
            <div role="alert" className="rounded-xl bg-red-50 border border-red-200 p-3 text-sm text-red-700">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full flex justify-center items-center gap-2 py-3 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white font-bold transition"
          >
            <UserPlus size={18} />
            {loading ? "Création..." : "S'inscrire"}
          </button>
        </form>

        <div className="mt-6 text-center text-sm space-y-2">
          <p className="text-slate-500">
            Déjà un compte ?{" "}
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
