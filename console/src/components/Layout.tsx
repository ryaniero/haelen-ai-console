import { AnimatePresence, motion } from 'framer-motion'
import {
  Activity, BarChart3, Bell, Building2, CheckSquare, FlaskConical, LayoutDashboard,
  Menu, Plug, Search, Settings, Sparkles, Wallet, X,
} from 'lucide-react'
import { useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { approvals } from '../data/mock'

const groups = [
  { label: 'Operate', items: [
    { to: '/', label: 'Overview', icon: LayoutDashboard },
    { to: '/approvals', label: 'Approvals', icon: CheckSquare, badge: approvals.length },
    { to: '/traces', label: 'Traces', icon: Activity },
  ] },
  { label: 'Quality', items: [
    { to: '/evals', label: 'Evals', icon: FlaskConical },
    { to: '/reports', label: 'Reports', icon: BarChart3 },
  ] },
  { label: 'Business', items: [
    { to: '/clients', label: 'Clients', icon: Building2 },
    { to: '/billing', label: 'Billing', icon: Wallet },
  ] },
  { label: 'System', items: [
    { to: '/integrations', label: 'Integrations', icon: Plug },
    { to: '/settings', label: 'Settings', icon: Settings },
  ] },
]

function Sidebar({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <aside className="glass-card flex h-full w-60 flex-col p-4">
      <div className="mb-6 flex items-center gap-3 px-1">
        <div className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-brand to-alert">
          <Sparkles size={18} />
        </div>
        <div>
          <p className="text-sm font-semibold leading-tight">Haelen AI Console</p>
          <p className="text-[11px] text-white/50">Agent operations</p>
        </div>
      </div>
      <nav className="flex-1 space-y-5 overflow-y-auto">
        {groups.map((g) => (
          <div key={g.label}>
            <p className="mb-1.5 px-2 text-[10px] font-semibold uppercase tracking-widest text-white/40">{g.label}</p>
            {g.items.map(({ to, label, icon: Icon, badge }) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                onClick={onNavigate}
                className={({ isActive }) =>
                  `mb-0.5 flex items-center gap-2.5 rounded-xl px-2.5 py-2 text-sm transition ${
                    isActive ? 'bg-white/15 text-white shadow-inner' : 'text-white/65 hover:bg-white/8 hover:text-white'
                  }`}
              >
                <Icon size={16} />
                <span className="flex-1">{label}</span>
                {badge ? <span className="pill bg-alert/80 text-white">{badge}</span> : null}
              </NavLink>
            ))}
          </div>
        ))}
      </nav>
      <div className="mt-4 rounded-xl bg-white/5 p-3">
        <div className="mb-1.5 flex justify-between text-[11px] text-white/60">
          <span>Monthly LLM budget</span><span>$2,465 / $4,000</span>
        </div>
        <div className="h-1.5 rounded-full bg-white/10"><div className="h-full w-[62%] rounded-full bg-gradient-to-r from-brand to-accent" /></div>
      </div>
    </aside>
  )
}

export default function Layout() {
  const [open, setOpen] = useState(false)
  const loc = useLocation()
  return (
    <div className="flex h-full gap-4 p-3 md:p-4">
      <div className="hidden lg:block"><Sidebar /></div>

      <AnimatePresence>
        {open && (
          <motion.div className="fixed inset-0 z-50 flex bg-black/50 p-3 lg:hidden" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} onClick={() => setOpen(false)}>
            <motion.div initial={{ x: -280 }} animate={{ x: 0 }} exit={{ x: -280 }} onClick={(e) => e.stopPropagation()}>
              <Sidebar onNavigate={() => setOpen(false)} />
            </motion.div>
            <button className="btn-ghost ml-3 h-10" onClick={() => setOpen(false)}><X size={16} /></button>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="flex min-w-0 flex-1 flex-col gap-4">
        <header className="glass-card flex items-center gap-3 px-4 py-2.5">
          <button className="lg:hidden" onClick={() => setOpen(true)} aria-label="Open menu"><Menu size={20} /></button>
          <div className="flex min-w-0 flex-1 items-center gap-2 rounded-xl bg-white/5 px-3 py-2 text-sm text-white/45">
            <Search size={15} />
            <span className="truncate">Search runs, clients, workflows…</span>
            <kbd className="ml-auto hidden rounded bg-white/10 px-1.5 text-[10px] sm:block">⌘K</kbd>
          </div>
          <button className="relative rounded-xl p-2 hover:bg-white/10" aria-label="Alerts">
            <Bell size={18} />
            <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-alert" />
          </button>
          <div className="flex shrink-0 items-center gap-2">
            <div className="grid h-8 w-8 place-items-center rounded-full bg-gradient-to-br from-teal-400 to-brand text-xs font-bold">RY</div>
            <div className="hidden text-xs sm:block">
              <p className="font-medium">Ryan</p>
              <p className="text-white/50">Principal AI Architect</p>
            </div>
          </div>
        </header>

        <main className="min-h-0 flex-1 overflow-y-auto pb-6">
          <AnimatePresence mode="wait">
            <motion.div key={loc.pathname} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -8 }} transition={{ duration: 0.2 }}>
              <Outlet />
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
    </div>
  )
}
