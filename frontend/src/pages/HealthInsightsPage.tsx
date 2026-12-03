import { useEffect, useState } from 'react'
import { healthApi } from '../utils/api'
import { useAppStore } from '../store/appStore'
import type { HealthInsights } from '../types'
import { TrendingUp, AlertTriangle, CheckCircle2, Info, Loader2 } from 'lucide-react'
import toast from 'react-hot-toast'
import { Link } from 'react-router-dom'

function GapBar({ consumed, target, unit, nutrient, recommendation }: {
  consumed: number; target: number; unit: string; nutrient: string; recommendation: string
}) {
  const pct = target > 0 ? Math.min((consumed / target) * 100, 110) : 0
  const isLow = consumed < target * 0.8
  const isHigh = consumed > target * 1.2

  return (
    <div className="card">
      <div className="flex items-start justify-between mb-2">
        <div>
          <span className="font-medium text-gray-800">{nutrient}</span>
          <span className={`ml-2 text-xs rounded-full px-2 py-0.5 ${isLow ? 'bg-red-100 text-red-700' : isHigh ? 'bg-orange-100 text-orange-700' : 'bg-green-100 text-green-700'}`}>
            {isLow ? 'Low' : isHigh ? 'High' : 'On track'}
          </span>
        </div>
        <span className="text-sm text-gray-500">{Math.round(consumed)} / {Math.round(target)} {unit}</span>
      </div>
      <div className="h-2 bg-gray-100 rounded-full overflow-hidden mb-3">
        <div className={`h-full rounded-full transition-all duration-700 ${isLow ? 'bg-red-400' : isHigh ? 'bg-orange-400' : 'bg-teal-500'}`}
          style={{ width: `${Math.min(pct, 100)}%` }} />
      </div>
      <p className="text-xs text-gray-500 leading-relaxed">{recommendation}</p>
    </div>
  )
}

export default function HealthInsightsPage() {
  const { userId } = useAppStore()
  const [insights, setInsights] = useState<HealthInsights | null>(null)
  const [loading, setLoading] = useState(false)
  const [days, setDays] = useState(7)

  const load = async () => {
    if (!userId) return
    setLoading(true)
    try {
      const res = await healthApi.insights(userId, days)
      setInsights(res.data)
    } catch {
      toast.error('Failed to load insights')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { if (userId) load() }, [userId, days])

  if (!userId) {
    return (
      <div className="min-h-[60vh] flex flex-col items-center justify-center gap-4 text-center px-4">
        <TrendingUp size={48} className="text-teal-600 opacity-50" />
        <h2 className="text-xl font-semibold text-gray-700">Create a profile to view health insights</h2>
        <Link to="/onboarding" className="btn-primary">Create Profile</Link>
      </div>
    )
  }

  return (
    <div className="max-w-2xl mx-auto px-4 sm:px-6 py-8">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Health Insights</h1>
          <p className="text-sm text-gray-500 mt-0.5">Based on your logged meals</p>
        </div>
        <select className="input w-28 text-sm" value={days} onChange={e => setDays(Number(e.target.value))}>
          <option value={3}>3 days</option>
          <option value={7}>7 days</option>
          <option value={14}>14 days</option>
          <option value={30}>30 days</option>
        </select>
      </div>

      {/* Disclaimer */}
      <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 flex gap-3 mb-6 text-sm text-amber-800">
        <Info size={16} className="mt-0.5 flex-shrink-0" />
        <span>These insights are for general educational purposes only. They are not medical advice or a diagnosis. Consult a healthcare professional for personalized guidance.</span>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-20">
          <Loader2 size={32} className="animate-spin text-teal-600" />
        </div>
      ) : insights ? (
        <div className="space-y-6">
          {/* Nutrient gaps */}
          {insights.nutrient_gaps.length > 0 && (
            <section>
              <h2 className="font-semibold text-gray-800 mb-3 flex items-center gap-2">
                <AlertTriangle size={16} className="text-orange-500" />
                Nutrient Analysis
              </h2>
              <div className="space-y-4">
                {insights.nutrient_gaps.map(gap => (
                  <GapBar key={gap.nutrient}
                    nutrient={gap.nutrient}
                    consumed={gap.consumed}
                    target={gap.target}
                    unit={gap.unit}
                    recommendation={gap.recommendation}
                  />
                ))}
              </div>
            </section>
          )}

          {/* Dietary patterns */}
          <section>
            <h2 className="font-semibold text-gray-800 mb-3 flex items-center gap-2">
              <TrendingUp size={16} className="text-teal-600" />
              Dietary Patterns
            </h2>
            <div className="card space-y-3">
              {insights.dietary_patterns.map((p, i) => (
                <div key={i} className="flex gap-3 text-sm text-gray-700">
                  <div className="w-1.5 h-1.5 bg-teal-500 rounded-full mt-2 flex-shrink-0" />
                  <span>{p}</span>
                </div>
              ))}
            </div>
          </section>

          {/* Recommendations */}
          <section>
            <h2 className="font-semibold text-gray-800 mb-3 flex items-center gap-2">
              <CheckCircle2 size={16} className="text-green-500" />
              Recommendations
            </h2>
            <div className="card space-y-3">
              {insights.recommendations.map((r, i) => (
                <div key={i} className="flex gap-3 text-sm text-gray-700">
                  <span className="text-teal-500 font-bold flex-shrink-0">{i + 1}.</span>
                  <span>{r}</span>
                </div>
              ))}
            </div>
          </section>

          {/* Period summary */}
          <div className="text-xs text-gray-400 text-center">
            Analysis based on {insights.period_days} days of meal logs
          </div>
        </div>
      ) : (
        <div className="text-center py-20 text-gray-400">
          <TrendingUp size={40} className="mx-auto mb-3 opacity-30" />
          <p>Log some meals to see your nutritional insights</p>
          <Link to="/log" className="inline-block mt-3 text-sm text-teal-600 hover:text-teal-700">Log a meal →</Link>
        </div>
      )}
    </div>
  )
}
