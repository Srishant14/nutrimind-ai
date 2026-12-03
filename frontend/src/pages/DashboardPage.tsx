import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AreaChart, Area, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer
} from 'recharts'
import { Flame, Dumbbell, Wheat, Droplet, Leaf, Plus, ArrowRight, TrendingUp } from 'lucide-react'
import { dashboardApi } from '../utils/api'
import { useAppStore } from '../store/appStore'
import type { DashboardData } from '../types'
import toast from 'react-hot-toast'

function NutrientCard({ icon: Icon, label, value, target, unit, color }: {
  icon: any, label: string, value: number, target: number, unit: string, color: string
}) {
  const pct = target > 0 ? Math.min((value / target) * 100, 100) : 0
  return (
    <div className="card">
      <div className="flex items-center justify-between mb-3">
        <div className={`w-9 h-9 ${color} rounded-xl flex items-center justify-center`}>
          <Icon size={18} className="text-white" />
        </div>
        <span className="text-xs text-gray-400">{Math.round(pct)}%</span>
      </div>
      <div className="text-2xl font-bold text-gray-900">{Math.round(value)}<span className="text-sm font-normal text-gray-400 ml-1">{unit}</span></div>
      <div className="text-xs text-gray-500 mt-0.5">{label}</div>
      <div className="mt-3 h-1.5 bg-gray-100 rounded-full">
        <div className="h-full rounded-full transition-all duration-500" style={{ width: `${pct}%`, backgroundColor: color.replace('bg-', '').includes('teal') ? '#0d9488' : color.includes('blue') ? '#3b82f6' : color.includes('orange') ? '#f97316' : '#8b5cf6' }} />
      </div>
      <div className="text-xs text-gray-400 mt-1.5">Target: {Math.round(target)} {unit}</div>
    </div>
  )
}

const formatDate = (d: string) => {
  const dt = new Date(d)
  return dt.toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' })
}

export default function DashboardPage() {
  const { userId, userProfile } = useAppStore()
  const [data, setData] = useState<DashboardData | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!userId) { setLoading(false); return }
    dashboardApi.get(userId)
      .then(r => setData(r.data))
      .catch(() => toast.error('Failed to load dashboard'))
      .finally(() => setLoading(false))
  }, [userId])

  if (!userId) {
    return (
      <div className="min-h-[60vh] flex flex-col items-center justify-center gap-4 text-center px-4">
        <Leaf size={48} className="text-teal-600 opacity-50" />
        <h2 className="text-xl font-semibold text-gray-700">Create your profile to get started</h2>
        <p className="text-gray-500">Track your meals, monitor nutrition and get personalized insights</p>
        <Link to="/onboarding" className="btn-primary">Create Profile</Link>
      </div>
    )
  }

  if (loading) return <div className="flex items-center justify-center min-h-[60vh] text-gray-400">Loading dashboard…</div>

  const caloriePct = data ? Math.min((data.calorie_consumed / data.calorie_target) * 100, 100) : 0

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">
            {userProfile?.name ? `Good day, ${userProfile.name.split(' ')[0]} 👋` : 'Dashboard'}
          </h1>
          <p className="text-gray-500 text-sm mt-0.5">{new Date().toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'long' })}</p>
        </div>
        <Link to="/log" className="btn-primary flex items-center gap-2 text-sm">
          <Plus size={16} /> Log a Meal
        </Link>
      </div>

      {/* Calorie Ring */}
      <div className="card mb-6">
        <div className="flex flex-col sm:flex-row items-center gap-6">
          <div className="relative w-36 h-36 flex-shrink-0">
            <svg className="w-full h-full -rotate-90" viewBox="0 0 100 100">
              <circle cx="50" cy="50" r="40" fill="none" stroke="#f3f4f6" strokeWidth="10" />
              <circle cx="50" cy="50" r="40" fill="none" stroke="#0d9488" strokeWidth="10"
                strokeDasharray={`${caloriePct * 2.513} 251.3`} strokeLinecap="round" />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-2xl font-bold text-gray-900">{Math.round(data?.calorie_consumed || 0)}</span>
              <span className="text-xs text-gray-400">kcal</span>
            </div>
          </div>
          <div className="flex-1 w-full">
            <div className="text-lg font-semibold text-gray-800 mb-1">Today's Calories</div>
            <div className="text-sm text-gray-500 mb-4">
              {Math.round(data?.calorie_consumed || 0)} of {Math.round(data?.calorie_target || 2000)} kcal consumed
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center text-sm">
              {[
                { label: 'Meals', value: data?.meals_logged || 0, unit: '' },
                { label: 'Remaining', value: Math.max(0, Math.round((data?.calorie_target || 2000) - (data?.calorie_consumed || 0))), unit: 'kcal' },
                { label: 'Protein', value: Math.round(data?.protein_g || 0), unit: 'g' },
                { label: 'Fibre', value: Math.round(data?.fiber_g || 0), unit: 'g' },
              ].map(item => (
                <div key={item.label} className="bg-gray-50 rounded-xl p-3">
                  <div className="font-bold text-gray-900">{item.value}<span className="text-xs font-normal text-gray-400 ml-0.5">{item.unit}</span></div>
                  <div className="text-xs text-gray-500">{item.label}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Macro Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <NutrientCard icon={Dumbbell} label="Protein" value={data?.protein_g || 0} target={userProfile?.daily_protein_target_g || 60} unit="g" color="bg-blue-500" />
        <NutrientCard icon={Wheat} label="Carbohydrates" value={data?.carbs_g || 0} target={userProfile?.daily_carbs_target_g || 250} unit="g" color="bg-orange-500" />
        <NutrientCard icon={Flame} label="Fat" value={data?.fat_g || 0} target={userProfile?.daily_fat_target_g || 65} unit="g" color="bg-red-500" />
        <NutrientCard icon={Leaf} label="Fibre" value={data?.fiber_g || 0} target={30} unit="g" color="bg-teal-600" />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-8">
        <div className="card">
          <h3 className="font-semibold text-gray-800 mb-4">Weekly Calories</h3>
          <ResponsiveContainer width="100%" height={180}>
            <AreaChart data={data?.weekly_calories || []}>
              <defs>
                <linearGradient id="calGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#0d9488" stopOpacity={0.15} />
                  <stop offset="95%" stopColor="#0d9488" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} tickFormatter={d => new Date(d).toLocaleDateString('en-IN', { weekday: 'short' })} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip formatter={(v: number) => [`${Math.round(v)} kcal`, 'Calories']} />
              <Area type="monotone" dataKey="calories" stroke="#0d9488" strokeWidth={2} fill="url(#calGrad)" dot={{ r: 3, fill: '#0d9488' }} />
            </AreaChart>
          </ResponsiveContainer>
        </div>
        <div className="card">
          <h3 className="font-semibold text-gray-800 mb-4">Weekly Protein</h3>
          <ResponsiveContainer width="100%" height={180}>
            <BarChart data={data?.weekly_protein || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} tickFormatter={d => new Date(d).toLocaleDateString('en-IN', { weekday: 'short' })} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip formatter={(v: number) => [`${Math.round(v)}g`, 'Protein']} />
              <Bar dataKey="protein_g" fill="#3b82f6" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Recent Meals */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-semibold text-gray-800">Today's Meals</h3>
          <Link to="/log" className="text-sm text-teal-600 flex items-center gap-1 hover:text-teal-700">
            Log meal <ArrowRight size={14} />
          </Link>
        </div>
        {(!data?.meals_today || data.meals_today.length === 0) ? (
          <div className="text-center py-10 text-gray-400">
            <UtensilsCrossed size={32} className="mx-auto mb-2 opacity-30" />
            <p className="text-sm">No meals logged today</p>
            <Link to="/log" className="inline-block mt-3 text-sm text-teal-600 hover:text-teal-700">Log your first meal →</Link>
          </div>
        ) : (
          <div className="space-y-3">
            {data.meals_today.map(meal => (
              <div key={meal.meal_id} className="flex items-center justify-between p-3 bg-gray-50 rounded-xl">
                <div>
                  <div className="text-sm font-medium text-gray-800 capitalize">{meal.meal_type.replace('_', ' ')}</div>
                  <div className="text-xs text-gray-500">
                    {meal.food_items.map(f => f.name).join(', ')}
                  </div>
                </div>
                <div className="text-right">
                  <div className="text-sm font-semibold text-gray-800">{Math.round(meal.total_nutrition.calories)} kcal</div>
                  <div className="text-xs text-gray-400">{Math.round(meal.total_nutrition.protein_g)}g protein</div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

function UtensilsCrossed({ size, className }: { size: number; className?: string }) {
  return <Leaf size={size} className={className} />
}
