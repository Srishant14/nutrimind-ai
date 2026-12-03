import { useState } from 'react'
import { dietApi } from '../utils/api'
import { useAppStore } from '../store/appStore'
import type { DayPlan } from '../types'
import { CalendarDays, RefreshCw, Loader2, ChevronDown, ChevronUp } from 'lucide-react'
import toast from 'react-hot-toast'
import { Link } from 'react-router-dom'

function MealCard({ meal, expanded, toggle }: {
  meal: DayPlan['meals'][0],
  expanded: boolean,
  toggle: () => void
}) {
  const mealLabel = meal.meal_type.replace('_', ' ').replace(/\b\w/g, c => c.toUpperCase())
  return (
    <div className="border border-gray-100 rounded-xl overflow-hidden">
      <button onClick={toggle} className="w-full flex items-center justify-between p-4 bg-gray-50 hover:bg-gray-100 transition-colors text-left">
        <div>
          <span className="font-medium text-gray-800">{mealLabel}</span>
          <div className="text-xs text-gray-500 mt-0.5">
            {Math.round(meal.total_nutrition.calories)} kcal • {meal.total_nutrition.protein_g.toFixed(1)}g protein
          </div>
        </div>
        {expanded ? <ChevronUp size={16} className="text-gray-400" /> : <ChevronDown size={16} className="text-gray-400" />}
      </button>
      {expanded && (
        <div className="p-4">
          <div className="space-y-2 mb-3">
            {meal.food_items.map((fi, i) => (
              <div key={i} className="flex items-center justify-between text-sm">
                <span className="text-gray-700 capitalize">{fi.name}</span>
                <span className="text-gray-400">{fi.quantity_g}g · {Math.round(fi.nutrition.calories)} kcal</span>
              </div>
            ))}
          </div>
          <div className="flex flex-wrap gap-2 pt-3 border-t border-gray-100 text-xs">
            <span className="bg-blue-100 text-blue-700 rounded-full px-2 py-0.5">P: {meal.total_nutrition.protein_g.toFixed(1)}g</span>
            <span className="bg-yellow-100 text-yellow-700 rounded-full px-2 py-0.5">C: {meal.total_nutrition.carbs_g.toFixed(1)}g</span>
            <span className="bg-red-100 text-red-700 rounded-full px-2 py-0.5">F: {meal.total_nutrition.fat_g.toFixed(1)}g</span>
            <span className="bg-teal-100 text-teal-700 rounded-full px-2 py-0.5">Fi: {meal.total_nutrition.fiber_g.toFixed(1)}g</span>
          </div>
        </div>
      )}
    </div>
  )
}

export default function DietPlannerPage() {
  const { userId, userProfile } = useAppStore()
  const [plan, setPlan] = useState<{ days: DayPlan[], notes?: string, nutritional_targets?: any } | null>(null)
  const [loading, setLoading] = useState(false)
  const [days, setDays] = useState(1)
  const [instructions, setInstructions] = useState('')
  const [expanded, setExpanded] = useState<Record<string, boolean>>({})

  const generate = async () => {
    if (!userId) { toast.error('Create a profile first'); return }
    setLoading(true)
    try {
      const res = await dietApi.generate(userId, days, instructions)
      setPlan(res.data)
      toast.success('Meal plan generated!')
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to generate plan')
    } finally {
      setLoading(false)
    }
  }

  const toggleMeal = (key: string) => setExpanded(e => ({ ...e, [key]: !e[key] }))

  if (!userId) {
    return (
      <div className="min-h-[60vh] flex flex-col items-center justify-center gap-4 text-center px-4">
        <h2 className="text-xl font-semibold text-gray-700">Create a profile to generate meal plans</h2>
        <Link to="/onboarding" className="btn-primary">Create Profile</Link>
      </div>
    )
  }

  return (
    <div className="max-w-2xl mx-auto px-4 sm:px-6 py-8">
      <h1 className="text-2xl font-bold text-gray-900 mb-1">Diet Planner</h1>
      <p className="text-sm text-gray-500 mb-6">
        AI-generated meal plans based on your profile
        {userProfile && ` · ${userProfile.diet_preference} · ${userProfile.fitness_goal.replace('_', ' ')}`}
      </p>

      {/* Controls */}
      <div className="card mb-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-4">
          <div>
            <label className="label">Plan Duration</label>
            <select className="input" value={days} onChange={e => setDays(Number(e.target.value))}>
              <option value={1}>1 Day</option>
              <option value={3}>3 Days</option>
              <option value={7}>1 Week</option>
            </select>
          </div>
          <div>
            <label className="label">Special Instructions <span className="text-gray-400 font-normal">(optional)</span></label>
            <input className="input" placeholder="e.g. high protein, office-friendly" value={instructions} onChange={e => setInstructions(e.target.value)} />
          </div>
        </div>
        <button onClick={generate} disabled={loading}
          className="btn-primary w-full flex items-center justify-center gap-2">
          {loading
            ? <><Loader2 size={16} className="animate-spin" /> Generating {days}-day plan…</>
            : <><CalendarDays size={16} /> Generate Meal Plan</>
          }
        </button>
      </div>

      {/* Plan */}
      {plan && (
        <div>
          {/* Targets */}
          {plan.nutritional_targets && (
            <div className="bg-teal-50 border border-teal-200 rounded-xl p-4 mb-6">
              <div className="text-sm font-semibold text-teal-800 mb-2">Daily Targets</div>
              <div className="flex flex-wrap gap-2 text-xs">
                <span className="bg-white border border-teal-200 rounded-full px-3 py-1 text-teal-700">🔥 {Math.round(plan.nutritional_targets.calories)} kcal</span>
                <span className="bg-white border border-teal-200 rounded-full px-3 py-1 text-blue-700">💪 {Math.round(plan.nutritional_targets.protein_g)}g protein</span>
                <span className="bg-white border border-teal-200 rounded-full px-3 py-1 text-yellow-700">🌾 {Math.round(plan.nutritional_targets.carbs_g)}g carbs</span>
                <span className="bg-white border border-teal-200 rounded-full px-3 py-1 text-red-700">🫙 {Math.round(plan.nutritional_targets.fat_g)}g fat</span>
              </div>
            </div>
          )}

          {/* Notes */}
          {plan.notes && (
            <div className="card mb-5 bg-blue-50 border-blue-200 text-blue-800 text-sm">
              <p className="leading-relaxed">{plan.notes}</p>
            </div>
          )}

          {/* Day plans */}
          {plan.days.map(dayPlan => (
            <div key={dayPlan.day} className="card mb-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="font-semibold text-gray-800">
                  Day {dayPlan.day} {dayPlan.date && `· ${new Date(dayPlan.date).toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'short' })}`}
                </h2>
                <div className="text-xs text-gray-500">
                  {Math.round(dayPlan.daily_totals.calories)} kcal total
                </div>
              </div>
              <div className="space-y-2">
                {dayPlan.meals.map((meal, i) => (
                  <MealCard
                    key={i}
                    meal={meal}
                    expanded={!!expanded[`${dayPlan.day}-${i}`]}
                    toggle={() => toggleMeal(`${dayPlan.day}-${i}`)}
                  />
                ))}
              </div>
            </div>
          ))}

          <button onClick={generate} className="btn-secondary w-full flex items-center justify-center gap-2">
            <RefreshCw size={15} /> Regenerate Plan
          </button>
        </div>
      )}
    </div>
  )
}
