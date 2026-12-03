import { NavLink, Outlet } from 'react-router-dom'
import { LayoutDashboard, MessageSquare, UtensilsCrossed, CalendarDays, TrendingUp, Leaf } from 'lucide-react'
import { useAppStore } from '../store/appStore'

const navItems = [
  { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/chat', icon: MessageSquare, label: 'AI Chat' },
  { to: '/log', icon: UtensilsCrossed, label: 'Log Food' },
  { to: '/plan', icon: CalendarDays, label: 'Diet Plan' },
  { to: '/insights', icon: TrendingUp, label: 'Insights' },
]

export default function AppLayout() {
  const { userProfile } = useAppStore()

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Top nav */}
      <header className="bg-white border-b border-gray-100 sticky top-0 z-40">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 h-14 flex items-center justify-between">
          <NavLink to="/" className="flex items-center gap-2">
            <div className="w-7 h-7 bg-teal-600 rounded-lg flex items-center justify-center">
              <Leaf size={15} className="text-white" />
            </div>
            <span className="font-semibold text-gray-900 text-sm">NutriMind AI</span>
          </NavLink>

          {/* Desktop nav */}
          <nav className="hidden md:flex items-center gap-1">
            {navItems.map(({ to, icon: Icon, label }) => (
              <NavLink key={to} to={to}
                className={({ isActive }) =>
                  `flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-teal-50 text-teal-700'
                      : 'text-gray-500 hover:text-gray-700 hover:bg-gray-100'
                  }`
                }>
                <Icon size={15} />
                {label}
              </NavLink>
            ))}
          </nav>

          <div className="hidden md:flex items-center">
            {userProfile ? (
              <div className="text-sm text-gray-600 font-medium">
                👋 {userProfile.name.split(' ')[0]}
              </div>
            ) : (
              <NavLink to="/onboarding" className="btn-primary text-sm py-1.5 px-4">
                Get Started
              </NavLink>
            )}
          </div>
        </div>
      </header>

      {/* Page content */}
      <main>
        <Outlet />
      </main>

      {/* Mobile bottom nav */}
      <nav className="md:hidden fixed bottom-0 left-0 right-0 bg-white border-t border-gray-100 z-40">
        <div className="flex">
          {navItems.map(({ to, icon: Icon, label }) => (
            <NavLink key={to} to={to}
              className={({ isActive }) =>
                `flex-1 flex flex-col items-center gap-0.5 py-2.5 text-xs transition-colors ${
                  isActive ? 'text-teal-600' : 'text-gray-400'
                }`
              }>
              <Icon size={20} />
              <span>{label.split(' ')[0]}</span>
            </NavLink>
          ))}
        </div>
      </nav>
      <div className="h-16 md:h-0" />
    </div>
  )
}
