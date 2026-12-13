import { Sparkles } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { supabase } from '../data/source'

export default function Login() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!supabase) return
    setBusy(true)
    setError('')
    const { error } = await supabase.auth.signInWithPassword({ email, password })
    if (error) setError(error.message)
    setBusy(false)
  }

  return (
    <div className="grid min-h-full place-items-center p-4">
      <form onSubmit={submit} className="glass-card w-full max-w-sm space-y-4 p-7">
        <div className="flex items-center gap-3">
          <div className="grid h-10 w-10 place-items-center rounded-xl bg-gradient-to-br from-brand to-alert"><Sparkles size={18} /></div>
          <div>
            <h1 className="font-semibold">Haelen AI Console</h1>
            <p className="text-xs text-white/50">Sign in to see your workspace</p>
          </div>
        </div>
        <label className="block text-sm">
          <span className="text-white/60">Email</span>
          <input type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)}
            className="mt-1 w-full rounded-xl border border-white/15 bg-white/5 px-3 py-2.5 outline-none focus:border-brand" />
        </label>
        <label className="block text-sm">
          <span className="text-white/60">Password</span>
          <input type="password" required autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)}
            className="mt-1 w-full rounded-xl border border-white/15 bg-white/5 px-3 py-2.5 outline-none focus:border-brand" />
        </label>
        {error && <p className="rounded-lg bg-alert/10 px-3 py-2 text-xs text-alert">{error}</p>}
        <button disabled={busy} className="btn-primary w-full justify-center disabled:opacity-60">{busy ? 'Signing in…' : 'Sign in'}</button>
        <p className="text-[11px] text-white/40">What you see is limited by row-level security to the client on your account.</p>
      </form>
    </div>
  )
}
