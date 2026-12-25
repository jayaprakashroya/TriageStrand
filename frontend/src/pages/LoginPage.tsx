import type { FormEvent } from 'react'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { authApi } from '../api/auth'
import { organizationsApi } from '../api/organizations'
import { useAuthStore } from '../store/authStore'
import { getAPIError, isStrongPassword, isValidEmail } from '../utils/validation'

export function LoginPage() {
  const navigate = useNavigate()
  const setSession = useAuthStore((state) => state.setSession)
  const setActiveOrganization = useAuthStore((state) => state.setActiveOrganization)
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    const form = new FormData(event.currentTarget)
    const email = String(form.get('email') || '')
    const password = String(form.get('password') || '')
    if (!isValidEmail(email)) return setError('Enter a valid email address.')
    if (!isStrongPassword(password)) return setError('Password must contain at least 8 characters.')
    setLoading(true)
    try {
      if (mode === 'register') {
        await authApi.register({
          name: String(form.get('name') || ''),
          organization_name: String(form.get('organization') || ''),
          email,
          password,
        })
      }
      const session = await authApi.login(email, password)
      setSession(session.access, session.refresh)
      try {
        const organizations = await organizationsApi.list()
        if (organizations.length) setActiveOrganization(organizations[0].id)
      } catch {
        // The access token is valid; organization lookup can recover on the dashboard.
      }
      window.dispatchEvent(new Event('incident-sense-auth-changed'))
      navigate('/dashboard')
    } catch (requestError) {
      setError(getAPIError(requestError, 'Unable to authenticate.'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen bg-[#FAFAFA] text-[#111827] grid lg:grid-cols-[1.1fr_.9fr]">
      <section className="hidden lg:flex flex-col justify-between p-12 border-r border-[#E4E4E7] bg-white">
        <div className="text-xl font-semibold flex items-center gap-3"><span className="grid size-9 place-items-center rounded-xl bg-[#1D4ED8] text-white font-black">T</span>TriageStrand</div>
        <div className="max-w-xl"><div className="mb-4 inline-flex rounded-full border border-[#2A2E37] bg-[#181A20] px-3 py-1 text-sm font-medium text-[#D4D4D8]">AI-native incident management</div><h1 className="text-6xl font-semibold leading-[1.05] tracking-tight text-[#111827]">Understand incidents. Predict risk. Resolve faster.</h1></div>
        <div className="text-sm text-[#4B5563]">Tenant-isolated · Evidence-based · Human-approved</div>
      </section>
      <section className="grid place-items-center p-6">
        <form onSubmit={submit} className="w-full max-w-md rounded-2xl border border-[#E4E4E7] bg-white p-8 shadow-[0_12px_40px_rgba(17,24,39,0.08)]">
          <h2 className="text-3xl font-semibold">{mode === 'login' ? 'Welcome back' : 'Create your workspace'}</h2>
          {mode === 'register' && <><label className="block mt-6 text-sm font-medium text-[#111827]">Full name<input name="name" required className="mt-2 w-full rounded-xl border border-[#E4E4E7] bg-white px-4 py-3 text-[#111827] outline-none focus:border-[#4F46E5]" /></label><label className="block mt-4 text-sm font-medium text-[#111827]">Organization<input name="organization" required className="mt-2 w-full rounded-xl border border-[#E4E4E7] bg-white px-4 py-3 text-[#111827] outline-none focus:border-[#4F46E5]" /></label></>}
          <label className="block mt-6 text-sm font-medium text-[#111827]">Work email<input name="email" type="email" required className="mt-2 w-full rounded-xl border border-[#E4E4E7] bg-white px-4 py-3 text-[#111827] outline-none focus:border-[#4F46E5]" /></label>
          <label className="block mt-4 text-sm font-medium text-[#111827]">Password<input name="password" type="password" required className="mt-2 w-full rounded-xl border border-[#E4E4E7] bg-white px-4 py-3 text-[#111827] outline-none focus:border-[#4F46E5]" /></label>
          {error && <div className="mt-4 rounded-xl border border-rose-400/20 bg-rose-400/10 px-4 py-3 text-sm text-rose-300">{error}</div>}
          <button disabled={loading} className="mt-6 w-full rounded-xl bg-[#1D4ED8] px-4 py-3 font-semibold text-white disabled:opacity-60">{loading ? 'Please wait...' : mode === 'login' ? 'Sign in' : 'Create workspace'}</button>
          <button type="button" onClick={() => setMode(mode === 'login' ? 'register' : 'login')} className="mt-4 w-full text-sm text-[#4B5563]">{mode === 'login' ? 'New to TriageStrand? Create an organization' : 'Already have an account? Sign in'}</button>
        </form>
      </section>
    </main>
  )
}
