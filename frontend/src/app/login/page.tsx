"use client";
import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { Building2, LockKeyhole, Mail, LogIn } from "lucide-react";
import { createClient } from "@/lib/supabase/client";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleLogin = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const supabase = createClient();
      const { error: authError } = await supabase.auth.signInWithPassword({
        email: email.trim(),
        password,
      });
      if (authError) {
        throw authError;
      }
      router.replace("/workspace");
      router.refresh();
    } catch (err: any) {
      console.error("Erreur de connexion:", err);
      const msg = err?.message || "";
      if (msg.includes("Invalid login credentials")) {
        setError("Email ou mot de passe incorrect.");
      } else if (msg.includes("Email not confirmed")) {
        setError("Ton email n'est pas encore confirmé. Vérifie ta boîte de réception ou clique sur créer un compte.");
      } else {
        setError(msg || "Connexion impossible. Vérifie tes identifiants.");
      }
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
            Connecte-toi à ton espace professionnel.
          </p>
        </div>
        <form onSubmit={handleLogin} className="space-y-5">
          <div>
            <label
              htmlFor="login-email"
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
                id="login-email"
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
              htmlFor="login-password"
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
                id="login-password"
                type="password"
                required
                autoComplete="current-password"
                value={password}
                onChange={(event) =>
            <div className="flex justify-end mt-1 mb-2">
              <Link
                href="/forgot-password"
                className="text-xs font-semibold text-blue-600 hover:text-blue-700 transition"
              >
                Mot de passe oublié ?
              </Link>
            </div>
 setPassword(event.target.value)}
                className="w-full pl-10 pr-4 py-3 border border-slate-200 rounded-xl bg-white text-slate-900 focus:ring-2 focus:ring-blue-500 focus:outline-none"
                placeholder="Ton mot de passe"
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
            <LogIn size={18} />
            {loading ? "Connexion..." : "Se connecter"}
          </button>
        </form>
        <div className="mt-6 text-center text-sm space-y-2">
          <p className="text-slate-500">
            Pas encore de compte ?{" "}
            <Link href="/register" className="text-blue-600 font-bold hover:underline">
              Créer un compte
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
