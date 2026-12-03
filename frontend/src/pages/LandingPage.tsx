import { Link } from 'react-router-dom'
import { Brain, Leaf, BarChart3, MessageSquare, UtensilsCrossed, TrendingUp, ArrowRight, CheckCircle2 } from 'lucide-react'

const features = [
  { icon: Brain, title: 'IBM Granite AI', desc: 'Powered by IBM Granite LLM through watsonx.ai for accurate, evidence-based nutrition guidance.' },
  { icon: Leaf, title: 'Indian Food Focus', desc: 'Comprehensive database of 100+ Indian foods — idli, dal, ragi, paneer, and regional specialities.' },
  { icon: BarChart3, title: 'Smart Dashboard', desc: 'Real-time tracking of calories, protein, carbs, fats, and fibre with beautiful visual analytics.' },
  { icon: MessageSquare, title: 'AI Chat', desc: 'Ask anything about nutrition, recipes, or your dietary goals. Get instant, personalized answers.' },
  { icon: UtensilsCrossed, title: 'Smart Food Logging', desc: 'Log meals by text, photo or voice. AI identifies food items and calculates nutrition automatically.' },
  { icon: TrendingUp, title: 'Personalized Plans', desc: 'AI-generated weekly meal plans based on your goals, preferences, allergies, and body metrics.' },
]

const agents = [
  { name: 'Nutrition Knowledge', desc: 'Retrieves food composition data from ICMR-NIN, USDA, and RAG knowledge base', color: 'bg-teal-50 border-teal-200 text-teal-700' },
  { name: 'Diet Recommendation', desc: 'Generates personalized meal plans respecting your goals, allergies, and preferences', color: 'bg-blue-50 border-blue-200 text-blue-700' },
  { name: 'Health Advisory', desc: 'Provides preventive nutrition education with safety guardrails', color: 'bg-purple-50 border-purple-200 text-purple-700' },
  { name: 'Food Log & Feedback', desc: 'Parses meal descriptions, identifies foods, calculates and stores nutrition', color: 'bg-orange-50 border-orange-200 text-orange-700' },
]

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-white">
      {/* Nav */}
      <nav className="border-b border-gray-100 sticky top-0 bg-white/95 backdrop-blur-sm z-50">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 bg-teal-600 rounded-lg flex items-center justify-center">
              <Leaf className="w-4.5 h-4.5 text-white" size={18} />
            </div>
            <span className="font-semibold text-lg text-gray-900">NutriMind AI</span>
          </div>
          <div className="flex items-center gap-3">
            <Link to="/onboarding" className="btn-primary text-sm py-2 px-5">
              Get Started
            </Link>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <section className="pt-20 pb-24 px-4 sm:px-6 lg:px-8 max-w-6xl mx-auto text-center">
        <div className="inline-flex items-center gap-2 bg-teal-50 border border-teal-200 rounded-full px-4 py-1.5 text-sm text-teal-700 font-medium mb-8">
          <Brain size={14} />
          Powered by IBM Granite via watsonx.ai
        </div>
        <h1 className="text-5xl sm:text-6xl font-bold text-gray-900 leading-tight mb-6 max-w-3xl mx-auto">
          Understand Your Food.
          <span className="text-teal-600"> Improve Your Health.</span>
        </h1>
        <p className="text-xl text-gray-500 max-w-2xl mx-auto mb-10 leading-relaxed">
          An AI-powered nutrition agent that understands Indian foods, tracks your meals, 
          and builds personalized diet plans based on your real nutritional data.
        </p>
        <div className="flex flex-col sm:flex-row gap-4 justify-center">
          <Link to="/onboarding" className="btn-primary flex items-center justify-center gap-2 text-base py-3 px-8">
            Start Your Journey <ArrowRight size={18} />
          </Link>
          <Link to="/dashboard" className="btn-secondary flex items-center justify-center gap-2 text-base py-3 px-8">
            View Dashboard
          </Link>
        </div>

        {/* Stats */}
        <div className="mt-20 grid grid-cols-2 sm:grid-cols-4 gap-8">
          {[
            { value: '100+', label: 'Indian Foods' },
            { value: '4', label: 'AI Agents' },
            { value: 'RAG', label: 'Powered Knowledge' },
            { value: 'IBM', label: 'Granite LLM' },
          ].map(stat => (
            <div key={stat.label}>
              <div className="text-3xl font-bold text-teal-600">{stat.value}</div>
              <div className="text-sm text-gray-500 mt-1">{stat.label}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Features */}
      <section className="py-20 bg-gray-50 px-4 sm:px-6 lg:px-8">
        <div className="max-w-6xl mx-auto">
          <h2 className="text-3xl font-bold text-center text-gray-900 mb-4">Everything you need</h2>
          <p className="text-center text-gray-500 mb-12">From tracking to planning — built on real nutritional data</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {features.map(f => (
              <div key={f.title} className="card hover:shadow-md transition-shadow">
                <div className="w-10 h-10 bg-teal-50 rounded-xl flex items-center justify-center mb-4">
                  <f.icon className="text-teal-600" size={20} />
                </div>
                <h3 className="font-semibold text-gray-900 mb-2">{f.title}</h3>
                <p className="text-sm text-gray-500 leading-relaxed">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Multi-agent Architecture */}
      <section className="py-20 px-4 sm:px-6 lg:px-8 max-w-6xl mx-auto">
        <div className="text-center mb-12">
          <h2 className="text-3xl font-bold text-gray-900 mb-4">Multi-Agent Architecture</h2>
          <p className="text-gray-500">Four specialized AI agents coordinated by a LangGraph orchestrator</p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-5 mb-10">
          {agents.map(a => (
            <div key={a.name} className={`border rounded-xl p-5 ${a.color}`}>
              <div className="font-semibold mb-1.5">{a.name} Agent</div>
              <div className="text-sm opacity-80">{a.desc}</div>
            </div>
          ))}
        </div>

        <div className="bg-gray-50 rounded-2xl p-6 text-sm text-gray-600">
          <div className="font-medium text-gray-800 mb-3">How routing works:</div>
          <div className="space-y-2">
            {[
              ['Food question', 'Nutrition Knowledge Agent'],
              ['Meal plan request', 'Diet Recommendation + Nutrition Knowledge'],
              ['Food logging', 'Food Log Agent + Nutrition Knowledge'],
              ['Health education', 'Health Advisory + Nutrition Knowledge + Diet'],
            ].map(([trigger, route]) => (
              <div key={trigger} className="flex items-center gap-3">
                <span className="bg-white border border-gray-200 rounded-lg px-3 py-1 text-xs font-medium min-w-[140px]">{trigger}</span>
                <ArrowRight size={14} className="text-gray-400 flex-shrink-0" />
                <span className="text-gray-700">{route}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20 bg-teal-600 px-4 text-center">
        <h2 className="text-3xl font-bold text-white mb-4">Ready to understand your nutrition?</h2>
        <p className="text-teal-100 mb-8">Create your profile in under 2 minutes. No medical information required.</p>
        <Link to="/onboarding" className="inline-flex items-center gap-2 bg-white text-teal-700 font-semibold px-8 py-3 rounded-xl hover:bg-teal-50 transition-colors">
          Get Started Free <ArrowRight size={18} />
        </Link>
      </section>

      {/* Footer */}
      <footer className="py-10 border-t border-gray-100 text-center text-sm text-gray-400">
        <div className="mb-2">
          <span className="font-medium text-gray-600">NutriMind AI</span> — Built with IBM Granite, watsonx.ai, LangGraph and React
        </div>
        <div>⚕️ For educational purposes only. Not medical advice. Consult a healthcare professional for medical guidance.</div>
      </footer>
    </div>
  )
}
