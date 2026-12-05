import { useEffect, useState } from 'react'

import { OwnerPaymentsPanel, OwnerSettingsPanel } from '../components/OwnerOperationsPanels'
import { messageFromError, ownerLogout, ownerMe, requiresFreshAuthentication } from '../lib/api'
import type { Owner } from '../types/owner'
import { ReauthenticateModal } from './OwnerDashboardPage'

export function OwnerOperationsPage({ section }: { section: 'payments' | 'settings' }) {
  const [owner, setOwner] = useState<Owner | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [pendingAction, setPendingAction] = useState<(() => Promise<void>) | null>(null)
  useEffect(() => { ownerMe().then(setOwner).catch(() => window.location.assign('/owner')).finally(() => setLoading(false)) }, [])
  async function runSensitive(action: () => Promise<void>) { try { await action() } catch (reason) { if (requiresFreshAuthentication(reason)) setPendingAction(() => action); else setError(messageFromError(reason)) } }
  if (loading || !owner) return <main className="grid min-h-screen place-items-center bg-ink text-white"><p className="font-black">Loading securely…</p></main>
  return <main className="min-h-screen bg-[#f3f4f1] text-ink"><header className="border-b border-ink/10 bg-white"><div className="mx-auto flex max-w-[1440px] items-center justify-between px-5 py-4 sm:px-8"><div><span className="font-black">CRAZZY <span className="text-chilli">BITES</span></span><span className="ml-3 rounded-full bg-ink px-3 py-1 text-xs font-black uppercase tracking-wider text-white">Owner</span></div><div className="flex items-center gap-3"><span className="hidden text-sm font-bold text-ink/45 sm:block">{owner.email}</span><button onClick={async () => { await ownerLogout(); window.location.assign('/owner') }} className="rounded-full border border-ink/15 px-4 py-2 text-sm font-black">Sign out</button></div></div><nav className="mx-auto flex max-w-[1440px] gap-2 overflow-x-auto px-5 sm:px-8"><a href="/owner" className="border-b-2 border-transparent px-4 py-3 text-sm font-black text-ink/45">Orders & menu</a><a href="/owner/payments" className={`border-b-2 px-4 py-3 text-sm font-black ${section === 'payments' ? 'border-chilli text-chilli' : 'border-transparent text-ink/45'}`}>Payments</a><a href="/owner/settings" className={`border-b-2 px-4 py-3 text-sm font-black ${section === 'settings' ? 'border-chilli text-chilli' : 'border-transparent text-ink/45'}`}>Settings</a></nav></header><div className="mx-auto max-w-[1440px] px-5 py-8 sm:px-8"><p className="text-sm font-black uppercase tracking-[.18em] text-chilli">Sensitive controls</p><h1 className="mt-2 text-4xl font-black tracking-[-.045em]">{section === 'payments' ? 'Payment review' : 'Restaurant operations'}</h1>{error && <p className="mt-5 rounded-xl bg-chilli/10 p-3 font-bold text-chilli">{error}</p>}{section === 'payments' ? <OwnerPaymentsPanel runSensitive={runSensitive} /> : <OwnerSettingsPanel runSensitive={runSensitive} />}</div>{pendingAction && <ReauthenticateModal action={pendingAction} onClose={() => setPendingAction(null)} onComplete={() => setPendingAction(null)} />}</main>
}
