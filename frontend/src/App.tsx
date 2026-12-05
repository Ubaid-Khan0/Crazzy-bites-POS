import { StorefrontPage } from './pages/StorefrontPage'
import { OwnerDashboardPage } from './pages/OwnerDashboardPage'
import { OwnerOperationsPage } from './pages/OwnerOperationsPage'

export default function App() {
  if (window.location.pathname === '/owner/payments') return <OwnerOperationsPage section="payments" />
  if (window.location.pathname === '/owner/settings') return <OwnerOperationsPage section="settings" />
  if (window.location.pathname.startsWith('/owner')) return <><OwnerDashboardPage /><div className="fixed bottom-5 right-5 z-40 flex gap-2 rounded-full border border-ink/10 bg-white p-2 shadow-xl"><a href="/owner/payments" className="rounded-full px-4 py-2 text-sm font-black hover:bg-cream">Payments</a><a href="/owner/settings" className="rounded-full px-4 py-2 text-sm font-black hover:bg-cream">Settings</a></div></>
  return <StorefrontPage />
}

