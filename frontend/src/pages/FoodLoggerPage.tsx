import { useState } from 'react'
import { Type, Image, Mic, Loader2, Check, Plus, Trash2, AlertCircle } from 'lucide-react'
import { foodApi, mealsApi } from '../utils/api'
import { useAppStore } from '../store/appStore'
import type { FoodItem, MealType } from '../types'
import toast from 'react-hot-toast'
import { Link } from 'react-router-dom'

const MEAL_TYPES: { value: MealType; label: string }[] = [
  { value: 'breakfast', label: 'Breakfast' },
  { value: 'morning_snack', label: 'Morning Snack' },
  { value: 'lunch', label: 'Lunch' },
  { value: 'afternoon_snack', label: 'Afternoon Snack' },
  { value: 'dinner', label: 'Dinner' },
  { value: 'evening_snack', label: 'Evening Snack' },
]

function NutrientBadge({ label, value, unit, color }: { label: string; value: number; unit: string; color: string }) {
  return (
    <div className={`nutrient-pill ${color}`}>
      <span className="font-semibold">{Math.round(value)}{unit}</span>
      <span className="opacity-70">{label}</span>
    </div>
  )
}

export default function FoodLoggerPage() {
  const { userId, userProfile } = useAppStore()
  const [mode, setMode] = useState<'text' | 'image'>('text')
  const [text, setText] = useState('')
  const [mealType, setMealType] = useState<MealType>('breakfast')
  const [analyzing, setAnalyzing] = useState(false)
  const [logging, setLogging] = useState(false)
  const [result, setResult] = useState<{ identified_items: FoodItem[]; total_nutrition: any } | null>(null)
  const [items, setItems] = useState<FoodItem[]>([])
  const [imageFile, setImageFile] = useState<File | null>(null)

  const analyze = async () => {
    if (!text.trim() && !imageFile) return
    setAnalyzing(true)
    setResult(null)
    try {
      let res
      if (mode === 'text') {
        res = await foodApi.analyze({ text, user_id: userId })
      } else if (imageFile) {
        const formData = new FormData()
        formData.append('file', imageFile)
        if (userId) formData.append('user_id', userId)
        res = await foodApi.analyzeUpload(formData)
      }
      if (res) {
        setResult(res.data)
        setItems(res.data.identified_items)
      }
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to analyze food')
    } finally {
      setAnalyzing(false)
    }
  }

  const updateQty = (idx: number, qty: number) => {
    setItems(prev => prev.map((item, i) => {
      if (i !== idx) return item
      // Re-scale nutrition proportionally
      const factor = qty / (item.quantity_g || 100)
      return {
        ...item,
        quantity_g: qty,
        nutrition: {
          ...item.nutrition,
          calories: Math.round(item.nutrition.calories * factor * 10) / 10,
          protein_g: Math.round(item.nutrition.protein_g * factor * 10) / 10,
          carbs_g: Math.round(item.nutrition.carbs_g * factor * 10) / 10,
          fat_g: Math.round(item.nutrition.fat_g * factor * 10) / 10,
          fiber_g: Math.round(item.nutrition.fiber_g * factor * 10) / 10,
        }
      }
    }))
  }

  const removeItem = (idx: number) => setItems(prev => prev.filter((_, i) => i !== idx))

  const totals = items.reduce((acc, item) => ({
    calories: acc.calories + item.nutrition.calories,
    protein_g: acc.protein_g + item.nutrition.protein_g,
    carbs_g: acc.carbs_g + item.nutrition.carbs_g,
    fat_g: acc.fat_g + item.nutrition.fat_g,
    fiber_g: acc.fiber_g + item.nutrition.fiber_g,
  }), { calories: 0, protein_g: 0, carbs_g: 0, fat_g: 0, fiber_g: 0 })

  const logMeal = async () => {
    if (!userId) { toast.error('Please create a profile first'); return }
    if (items.length === 0) { toast.error('No food items to log'); return }
    setLogging(true)
    try {
      await mealsApi.log({
        user_id: userId,
        meal_type: mealType,
        food_items: items,
      })
      toast.success('Meal logged successfully! Dashboard updated.')
      setText('')
      setResult(null)
      setItems([])
      setImageFile(null)
    } catch (err: any) {
      toast.error(err.response?.data?.detail || 'Failed to log meal')
    } finally {
      setLogging(false)
    }
  }

  if (!userId) {
    return (
      <div className="min-h-[60vh] flex flex-col items-center justify-center gap-4 text-center px-4">
        <h2 className="text-xl font-semibold text-gray-700">Create a profile to log meals</h2>
        <Link to="/onboarding" className="btn-primary">Create Profile</Link>
      </div>
    )
  }

  return (
    <div className="max-w-2xl mx-auto px-4 sm:px-6 py-8">
      <h1 className="text-2xl font-bold text-gray-900 mb-1">Food Logger</h1>
      <p className="text-sm text-gray-500 mb-6">Describe your meal and let AI identify the nutrition</p>

      {/* Mode selector */}
      <div className="flex gap-2 mb-6">
        {[
          { key: 'text', label: 'Text', icon: Type },
          { key: 'image', label: 'Image', icon: Image },
        ].map(({ key, label, icon: Icon }) => (
          <button key={key} onClick={() => setMode(key as 'text' | 'image')}
            className={`flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-medium border transition-colors ${mode === key ? 'bg-teal-600 text-white border-teal-600' : 'bg-white text-gray-600 border-gray-200 hover:border-gray-300'}`}>
            <Icon size={15} /> {label}
          </button>
        ))}
      </div>

      {/* Meal type */}
      <div className="mb-5">
        <label className="label">Meal Type</label>
        <select className="input" value={mealType} onChange={e => setMealType(e.target.value as MealType)}>
          {MEAL_TYPES.map(t => <option key={t.value} value={t.value}>{t.label}</option>)}
        </select>
      </div>

      {/* Text input */}
      {mode === 'text' && (
        <div className="mb-5">
          <label className="label">Describe your meal</label>
          <textarea
            className="input min-h-[100px] resize-none"
            placeholder="e.g. 2 idlis, one bowl of sambar and a banana"
            value={text}
            onChange={e => setText(e.target.value)}
          />
          <button onClick={analyze} disabled={!text.trim() || analyzing}
            className="btn-primary w-full mt-3 flex items-center justify-center gap-2">
            {analyzing ? <><Loader2 size={16} className="animate-spin" /> Analyzing…</> : '🔍 Analyze Meal'}
          </button>
        </div>
      )}

      {/* Image input */}
      {mode === 'image' && (
        <div className="mb-5">
          <label className="label">Upload meal image</label>
          <div className="border-2 border-dashed border-gray-200 rounded-xl p-8 text-center hover:border-teal-400 transition-colors">
            {imageFile ? (
              <div>
                <img src={URL.createObjectURL(imageFile)} alt="meal" className="max-h-40 mx-auto rounded-xl mb-3 object-cover" />
                <div className="text-sm text-gray-600 font-medium">{imageFile.name}</div>
                <button onClick={() => setImageFile(null)} className="text-xs text-red-500 mt-1">Remove</button>
              </div>
            ) : (
              <label className="cursor-pointer">
                <Image size={32} className="mx-auto mb-3 text-gray-300" />
                <div className="text-sm text-gray-500">Click to upload a photo of your meal</div>
                <div className="text-xs text-gray-400 mt-1">JPEG, PNG, WebP • Max 5MB</div>
                <input type="file" className="hidden" accept="image/jpeg,image/png,image/webp"
                  onChange={e => setImageFile(e.target.files?.[0] || null)} />
              </label>
            )}
          </div>
          <div className="bg-amber-50 border border-amber-200 rounded-xl p-3 mt-3 flex gap-2 text-xs text-amber-700">
            <AlertCircle size={12} className="mt-0.5 flex-shrink-0" />
            Image analysis is experimental. Please verify identified items and adjust portions as needed.
          </div>
          <button onClick={analyze} disabled={!imageFile || analyzing}
            className="btn-primary w-full mt-3 flex items-center justify-center gap-2">
            {analyzing ? <><Loader2 size={16} className="animate-spin" /> Analyzing…</> : '🔍 Identify Foods'}
          </button>
        </div>
      )}

      {/* Results */}
      {result && items.length > 0 && (
        <div className="mt-6">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-semibold text-gray-800">Identified Foods</h2>
            <span className="text-xs bg-amber-100 text-amber-700 rounded-full px-2 py-0.5">Confirm & adjust portions</span>
          </div>

          <div className="space-y-3 mb-4">
            {items.map((item, idx) => (
              <div key={idx} className="card py-4 flex items-center gap-4">
                <div className="flex-1 min-w-0">
                  <div className="font-medium text-gray-800 capitalize truncate">{item.name}</div>
                  <div className="flex flex-wrap gap-1.5 mt-1.5">
                    <span className="nutrient-pill bg-orange-100 text-orange-700">{Math.round(item.nutrition.calories)} kcal</span>
                    <span className="nutrient-pill bg-blue-100 text-blue-700">{item.nutrition.protein_g.toFixed(1)}g protein</span>
                    <span className="nutrient-pill bg-yellow-100 text-yellow-700">{item.nutrition.carbs_g.toFixed(1)}g carbs</span>
                  </div>
                </div>
                <div className="flex items-center gap-2 flex-shrink-0">
                  <input
                    type="number"
                    value={item.quantity_g}
                    min={1}
                    max={2000}
                    onChange={e => updateQty(idx, parseFloat(e.target.value) || 0)}
                    className="w-16 text-sm text-center border border-gray-200 rounded-lg py-1 px-2 focus:outline-none focus:ring-2 focus:ring-teal-500"
                  />
                  <span className="text-xs text-gray-400">g</span>
                  <button onClick={() => removeItem(idx)} className="p-1 text-gray-300 hover:text-red-500 transition-colors">
                    <Trash2 size={15} />
                  </button>
                </div>
              </div>
            ))}
          </div>

          {/* Total */}
          <div className="bg-teal-50 border border-teal-200 rounded-xl p-4 mb-5">
            <div className="text-sm font-semibold text-teal-800 mb-2">Meal Total</div>
            <div className="flex flex-wrap gap-2">
              <NutrientBadge label="kcal" value={totals.calories} unit="" color="bg-orange-100 text-orange-700" />
              <NutrientBadge label="protein" value={totals.protein_g} unit="g" color="bg-blue-100 text-blue-700" />
              <NutrientBadge label="carbs" value={totals.carbs_g} unit="g" color="bg-yellow-100 text-yellow-700" />
              <NutrientBadge label="fat" value={totals.fat_g} unit="g" color="bg-red-100 text-red-700" />
              <NutrientBadge label="fibre" value={totals.fiber_g} unit="g" color="bg-teal-100 text-teal-700" />
            </div>
          </div>

          <button onClick={logMeal} disabled={logging}
            className="btn-primary w-full flex items-center justify-center gap-2">
            {logging ? <><Loader2 size={16} className="animate-spin" /> Saving…</> : <><Check size={16} /> Log This Meal</>}
          </button>
        </div>
      )}
    </div>
  )
}
