import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { Toaster } from 'react-hot-toast'
import AppLayout from './components/AppLayout'
import LandingPage from './pages/LandingPage'
import OnboardingPage from './pages/OnboardingPage'
import DashboardPage from './pages/DashboardPage'
import ChatPage from './pages/ChatPage'
import FoodLoggerPage from './pages/FoodLoggerPage'
import DietPlannerPage from './pages/DietPlannerPage'
import HealthInsightsPage from './pages/HealthInsightsPage'

export default function App() {
  return (
    <BrowserRouter>
      <Toaster
        position="top-right"
        toastOptions={{
          className: 'text-sm',
          style: { borderRadius: '12px', boxShadow: '0 4px 12px rgba(0,0,0,0.1)' },
          success: { iconTheme: { primary: '#0d9488', secondary: '#fff' } },
        }}
      />
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/onboarding" element={<OnboardingPage />} />
        <Route element={<AppLayout />}>
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/chat" element={<ChatPage />} />
          <Route path="/log" element={<FoodLoggerPage />} />
          <Route path="/plan" element={<DietPlannerPage />} />
          <Route path="/insights" element={<HealthInsightsPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
