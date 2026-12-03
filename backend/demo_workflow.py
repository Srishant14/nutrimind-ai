"""End-to-end demonstration workflow for NutriMind AI."""
import httpx, json

BASE = 'http://localhost:8001/api'  # change to 8000 when that port is free

print("=" * 60)
print("NutriMind AI — End-to-End Demonstration")
print("=" * 60)

# Step 1: Create user profile
user_data = {
    'name': 'Priya Sharma',
    'age': 28,
    'sex': 'female',
    'height_cm': 160,
    'weight_kg': 58,
    'activity_level': 'moderately_active',
    'fitness_goal': 'muscle_gain',
    'diet_preference': 'vegetarian',
    'meals_per_day': 4,
    'allergies': [],
    'dislikes': [],
    'health_conditions': []
}
r = httpx.post(f'{BASE}/users', json=user_data)
user = r.json()
uid = user['user_id']
print(f"\n[Step 1] Created user: {uid}")
print(f"  Calorie target: {user['daily_calorie_target']} kcal")
print(f"  Protein target: {user['daily_protein_target_g']}g")

# Step 2 & 3: Generate personalized Indian vegetarian meal plan
r = httpx.post(f'{BASE}/diet/generate?user_id={uid}&days=1')
plan = r.json()
day1 = plan['days'][0]
print(f"\n[Step 2-5] Generated meal plan ({len(plan['days'])} day):")
print(f"  Day 1 total: {day1['daily_totals']['calories']:.0f} kcal, {day1['daily_totals']['protein_g']:.1f}g protein")
for meal in day1['meals']:
    foods = ', '.join(fi['name'] for fi in meal['food_items'])
    print(f"  {meal['meal_type']}: {foods}")

# Step 6: Food log - analyze "2 idlis, sambar and banana"
r = httpx.post(f'{BASE}/food/analyze', json={
    'text': '2 idlis, one bowl of sambar and one banana',
    'user_id': uid
})
analysis = r.json()
print(f"\n[Step 6] Food analysis — found {len(analysis['identified_items'])} items:")
for item in analysis['identified_items']:
    print(f"  - {item['name']}: {item['quantity_g']}g, {item['nutrition']['calories']:.0f} kcal")
print(f"  Total: {analysis['total_nutrition']['calories']:.0f} kcal, {analysis['total_nutrition']['protein_g']:.1f}g protein")

# Log the meal
meal_body = {
    'user_id': uid,
    'meal_type': 'breakfast',
    'food_items': analysis['identified_items']
}
r = httpx.post(f'{BASE}/meals', json=meal_body)
meal = r.json()
print(f"\n[Step 7] Meal logged: {meal['meal_id'][:8]}...")

# Step 8: Dashboard update
r = httpx.get(f'{BASE}/dashboard?user_id={uid}')
dash = r.json()
print(f"\n[Step 8] Dashboard updated:")
print(f"  Calories: {dash['calorie_consumed']:.0f} / {dash['calorie_target']:.0f} kcal")
print(f"  Protein: {dash['protein_g']:.1f}g | Carbs: {dash['carbs_g']:.1f}g | Fat: {dash['fat_g']:.1f}g | Fibre: {dash['fiber_g']:.1f}g")
print(f"  Meals logged today: {dash['meals_logged']}")

# Steps 9-10: Chat question
r = httpx.post(f'{BASE}/chat', json={
    'user_id': uid,
    'message': 'How can I improve my protein intake?'
}, timeout=30)
chat = r.json()
print(f"\n[Step 9-10] Chat (agent: {chat['agent_used']}, demo_mode: {chat['is_demo']}):")
print(f"  Sources: {chat.get('sources', [])}")
response_preview = chat['message'][:400]
print(f"  Response: {response_preview}...")

print("\n" + "=" * 60)
print("End-to-end demonstration workflow COMPLETE!")
print("=" * 60)
