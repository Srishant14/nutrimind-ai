// Shared TypeScript types for NutriMind AI frontend

export interface NutritionInfo {
  calories: number
  protein_g: number
  carbs_g: number
  fat_g: number
  fiber_g: number
  sugar_g?: number
  sodium_mg?: number
  calcium_mg?: number
  iron_mg?: number
  vitamin_c_mg?: number
  source: string
  is_estimated: boolean
}

export interface FoodItem {
  food_id?: string
  name: string
  quantity_g: number
  serving_description?: string
  nutrition: NutritionInfo
}

export type ActivityLevel =
  | 'sedentary'
  | 'lightly_active'
  | 'moderately_active'
  | 'very_active'
  | 'extra_active'

export type FitnessGoal =
  | 'weight_loss'
  | 'weight_gain'
  | 'muscle_gain'
  | 'fat_loss'
  | 'maintain'
  | 'general_health'

export type DietPreference = 'vegetarian' | 'vegan' | 'eggetarian' | 'non_vegetarian'

export type MealType =
  | 'breakfast'
  | 'morning_snack'
  | 'lunch'
  | 'afternoon_snack'
  | 'dinner'
  | 'evening_snack'

export interface UserProfile {
  user_id: string
  name: string
  age: number
  sex: string
  height_cm: number
  weight_kg: number
  activity_level: ActivityLevel
  fitness_goal: FitnessGoal
  diet_preference: DietPreference
  meals_per_day: number
  allergies: string[]
  dislikes: string[]
  health_conditions: string[]
  created_at: string
  daily_calorie_target?: number
  daily_protein_target_g?: number
  daily_carbs_target_g?: number
  daily_fat_target_g?: number
}

export interface MealLog {
  meal_id: string
  user_id: string
  meal_type: MealType
  food_items: FoodItem[]
  total_nutrition: NutritionInfo
  logged_at: string
  notes?: string
}

export interface DashboardData {
  user_id: string
  date: string
  calorie_consumed: number
  calorie_target: number
  protein_g: number
  carbs_g: number
  fat_g: number
  fiber_g: number
  meals_logged: number
  meals_today: MealLog[]
  weekly_calories: { date: string; calories: number }[]
  weekly_protein: { date: string; protein_g: number }[]
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  timestamp?: string
  sources?: string[]
  agent_used?: string
}

export interface MealPlanItem {
  meal_type: MealType
  food_items: FoodItem[]
  total_nutrition: NutritionInfo
  prep_notes?: string
}

export interface DayPlan {
  day: number
  date?: string
  meals: MealPlanItem[]
  daily_totals: NutritionInfo
}

export interface NutrientGap {
  nutrient: string
  consumed: number
  target: number
  unit: string
  gap_percent: number
  recommendation: string
}

export interface HealthInsights {
  user_id: string
  period_days: number
  nutrient_gaps: NutrientGap[]
  dietary_patterns: string[]
  recommendations: string[]
  disclaimer: string
}
