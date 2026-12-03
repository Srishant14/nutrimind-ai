import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { User, Target, Leaf, AlertCircle, ChevronRight, ChevronLeft, Check } from 'lucide-react'
import { usersApi } from '../utils/api'
import { useAppStore } from '../store/appStore'
import toast from 'react-hot-toast'
import type { UserProfile } from '../types'

const STEPS = ['Basic Info', 'Body Metrics', 'Goals & Diet', 'Health Details']

const activityOptions = [
  { value: 'sedentary', label: 'Sedentary', desc: 'Little or no exercise' },
  { value: 'lightly_active', label: 'Lightly Active', desc: '1–3 days/week' },
  { value: 'moderately_active', label: 'Moderately Active', desc: '3–5 days/week' },
  { value: 'very_active', label: 'Very Active', desc: '6–7 days/week' },
  { value: 'extra_active', label: 'Extra Active', desc: 'Physical job or twice daily training' },
]

const goalOptions = [
  { value: 'weight_loss', label: 'Weight Loss', emoji: '📉' },
  { value: 'weight_gain', label: 'Weight Gain', emoji: '📈' },
  { value: 'muscle_gain', label: 'Muscle Gain', emoji: '💪' },
  { value: 'fat_loss', label: 'Fat Loss', emoji: '🔥' },
  { value: 'maintain', label: 'Maintain Weight', emoji: '⚖️' },
  { value: 'general_health', label: 'General Health', emoji: '🌱' },
]

const dietOptions = [
  { value: 'vegetarian', label: 'Vegetarian', desc: 'No meat or fish' },
  { value: 'vegan', label: 'Vegan', desc: 'No animal products' },
  { value: 'eggetarian', label: 'Eggetarian', desc: 'Vegetarian + eggs' },
  { value: 'non_vegetarian', label: 'Non-Vegetarian', desc: 'All foods' },
]

const commonAllergies = ['Dairy', 'Gluten', 'Nuts', 'Eggs', 'Soy', 'Shellfish', 'Sesame']

export default function OnboardingPage() {
  const navigate = useNavigate()
  const setUser = useAppStore(s => s.setUser)
  const [step, setStep] = useState(0)
  const [loading, setLoading] = useState(false)

  const [form, setForm] = useState({
    name: '',
    age: '',
    sex: 'female',
    height_cm: '',
    weight_kg: '',
    activity_level: 'moderately_active',
    fitness_goal: 'general_health',
    diet_preference: 'vegetarian',
    meals_per_day: '3',
    allergies: [] as string[],
    dislikes: '',
    health_conditions: '',
  })

  const set = (k: string, v: string | string[]) => setForm(f => ({ ...f, [k]: v }))

  const toggleAllergy = (a: string) => {
    set('allergies', form.allergies.includes(a)
      ? form.allergies.filter(x => x !== a)
      : [...form.allergies, a]
    )
  }

  const handleSubmit = async () => {
    setLoading(true)
    try {
      const payload = {
        name: form.name,
        age: parseInt(form.age),
        sex: form.sex,
        height_cm: parseFloat(form.height_cm),
        weight_kg: parseFloat(form.weight_kg),
        activity_level: form.activity_level,
        fitness_goal: form.fitness_goal,
        diet_preference: form.diet_preference,
        meals_per_day: parseInt(form.meals_per_day),
        allergies: form.allergies,
        dislikes: form.dislikes ? form.dislikes.split(',').map(s => s.trim()) : [],
        health_conditions: form.health_conditions ? form.health_conditions.split(',').map(s => s.trim()) : [],
      }
      const res = await usersApi.create(payload)
      setUser(res.data as UserProfile)
      toast.success('Profile created! Welcome to NutriMind AI 🌱')
      navigate('/dashboard')
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to create profile')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center px-4 py-12">
      <div className="w-full max-w-lg">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center gap-2 mb-4">
            <div className="w-9 h-9 bg-teal-600 rounded-xl flex items-center justify-center">
              <Leaf className="text-white" size={18} />
            </div>
            <span className="font-semibold text-lg">NutriMind AI</span>
          </div>
          <h1 className="text-2xl font-bold text-gray-900">Create your profile</h1>
          <p className="text-gray-500 mt-1">Help us personalize your nutrition experience</p>
        </div>

        {/* Progress */}
        <div className="flex gap-2 mb-8">
          {STEPS.map((s, i) => (
            <div key={s} className="flex-1">
              <div className={`h-1.5 rounded-full transition-colors ${i <= step ? 'bg-teal-600' : 'bg-gray-200'}`} />
              <div className={`text-xs mt-1.5 text-center hidden sm:block ${i === step ? 'text-teal-600 font-medium' : 'text-gray-400'}`}>{s}</div>
            </div>
          ))}
        </div>

        <div className="card">
          {/* Step 0: Basic Info */}
          {step === 0 && (
            <div className="space-y-5">
              <h2 className="font-semibold text-lg flex items-center gap-2"><User size={18} className="text-teal-600" /> Basic Information</h2>
              <div>
                <label className="label">Your Name</label>
                <input className="input" placeholder="e.g. Priya Sharma" value={form.name} onChange={e => set('name', e.target.value)} />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="label">Age</label>
                  <input className="input" type="number" placeholder="25" min={5} max={120} value={form.age} onChange={e => set('age', e.target.value)} />
                </div>
                <div>
                  <label className="label">Sex</label>
                  <select className="input" value={form.sex} onChange={e => set('sex', e.target.value)}>
                    <option value="female">Female</option>
                    <option value="male">Male</option>
                    <option value="other">Other / Prefer not to say</option>
                  </select>
                </div>
              </div>
            </div>
          )}

          {/* Step 1: Body Metrics */}
          {step === 1 && (
            <div className="space-y-5">
              <h2 className="font-semibold text-lg flex items-center gap-2"><Target size={18} className="text-teal-600" /> Body Metrics</h2>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="label">Height (cm)</label>
                  <input className="input" type="number" placeholder="165" min={50} max={300} value={form.height_cm} onChange={e => set('height_cm', e.target.value)} />
                </div>
                <div>
                  <label className="label">Weight (kg)</label>
                  <input className="input" type="number" placeholder="60" min={10} max={500} value={form.weight_kg} onChange={e => set('weight_kg', e.target.value)} />
                </div>
              </div>
              <div>
                <label className="label">Activity Level</label>
                <div className="space-y-2">
                  {activityOptions.map(o => (
                    <label key={o.value} className={`flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition-colors ${form.activity_level === o.value ? 'border-teal-500 bg-teal-50' : 'border-gray-200 hover:border-gray-300'}`}>
                      <input type="radio" name="activity" value={o.value} checked={form.activity_level === o.value} onChange={e => set('activity_level', e.target.value)} className="sr-only" />
                      <div className={`w-4 h-4 rounded-full border-2 flex-shrink-0 flex items-center justify-center ${form.activity_level === o.value ? 'border-teal-600' : 'border-gray-300'}`}>
                        {form.activity_level === o.value && <div className="w-2 h-2 bg-teal-600 rounded-full" />}
                      </div>
                      <div>
                        <div className="text-sm font-medium text-gray-800">{o.label}</div>
                        <div className="text-xs text-gray-500">{o.desc}</div>
                      </div>
                    </label>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* Step 2: Goals & Diet */}
          {step === 2 && (
            <div className="space-y-5">
              <h2 className="font-semibold text-lg flex items-center gap-2"><Target size={18} className="text-teal-600" /> Goals & Diet Preference</h2>
              <div>
                <label className="label">Fitness Goal</label>
                <div className="grid grid-cols-2 gap-2">
                  {goalOptions.map(o => (
                    <button key={o.value} type="button" onClick={() => set('fitness_goal', o.value)}
                      className={`p-3 rounded-xl border text-left transition-colors ${form.fitness_goal === o.value ? 'border-teal-500 bg-teal-50' : 'border-gray-200 hover:border-gray-300'}`}>
                      <span className="text-lg">{o.emoji}</span>
                      <div className="text-sm font-medium mt-0.5 text-gray-800">{o.label}</div>
                    </button>
                  ))}
                </div>
              </div>
              <div>
                <label className="label">Diet Preference</label>
                <div className="grid grid-cols-2 gap-2">
                  {dietOptions.map(o => (
                    <label key={o.value} className={`flex items-start gap-3 p-3 rounded-xl border cursor-pointer transition-colors ${form.diet_preference === o.value ? 'border-teal-500 bg-teal-50' : 'border-gray-200 hover:border-gray-300'}`}>
                      <input type="radio" name="diet" value={o.value} checked={form.diet_preference === o.value} onChange={e => set('diet_preference', e.target.value)} className="sr-only" />
                      <div>
                        <div className="text-sm font-medium text-gray-800">{o.label}</div>
                        <div className="text-xs text-gray-500">{o.desc}</div>
                      </div>
                    </label>
                  ))}
                </div>
              </div>
              <div>
                <label className="label">Meals per Day</label>
                <select className="input" value={form.meals_per_day} onChange={e => set('meals_per_day', e.target.value)}>
                  {[2, 3, 4, 5, 6].map(n => <option key={n} value={n}>{n} meals/day</option>)}
                </select>
              </div>
            </div>
          )}

          {/* Step 3: Health Details */}
          {step === 3 && (
            <div className="space-y-5">
              <h2 className="font-semibold text-lg flex items-center gap-2"><AlertCircle size={18} className="text-teal-600" /> Health Details</h2>
              <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 text-sm text-amber-800">
                All health information is optional and stored only on your device.
              </div>
              <div>
                <label className="label">Food Allergies</label>
                <div className="flex flex-wrap gap-2">
                  {commonAllergies.map(a => (
                    <button key={a} type="button" onClick={() => toggleAllergy(a)}
                      className={`px-3 py-1.5 rounded-full text-sm border transition-colors ${form.allergies.includes(a) ? 'bg-red-100 border-red-300 text-red-700' : 'bg-white border-gray-200 text-gray-600 hover:border-gray-300'}`}>
                      {form.allergies.includes(a) && <span className="mr-1">✕</span>}{a}
                    </button>
                  ))}
                </div>
              </div>
              <div>
                <label className="label">Foods You Dislike <span className="text-gray-400 font-normal">(optional, comma-separated)</span></label>
                <input className="input" placeholder="e.g. bitter gourd, capsicum" value={form.dislikes} onChange={e => set('dislikes', e.target.value)} />
              </div>
              <div>
                <label className="label">Health Conditions <span className="text-gray-400 font-normal">(optional, e.g. diabetes)</span></label>
                <input className="input" placeholder="For general dietary context only" value={form.health_conditions} onChange={e => set('health_conditions', e.target.value)} />
                <p className="text-xs text-gray-400 mt-1.5">This helps personalize general dietary guidance. We never provide medical diagnosis.</p>
              </div>
            </div>
          )}

          {/* Navigation */}
          <div className="flex justify-between mt-8 pt-6 border-t border-gray-100">
            <button onClick={() => setStep(s => Math.max(0, s - 1))} disabled={step === 0}
              className="btn-secondary flex items-center gap-2 disabled:opacity-0">
              <ChevronLeft size={16} /> Back
            </button>
            {step < 3 ? (
              <button onClick={() => setStep(s => s + 1)} className="btn-primary flex items-center gap-2">
                Next <ChevronRight size={16} />
              </button>
            ) : (
              <button onClick={handleSubmit} disabled={loading} className="btn-primary flex items-center gap-2">
                {loading ? 'Creating profile…' : <><Check size={16} /> Create Profile</>}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
