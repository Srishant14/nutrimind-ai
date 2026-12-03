import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { UserProfile } from '../types'

interface AppState {
  userId: string | null
  userProfile: UserProfile | null
  setUser: (profile: UserProfile) => void
  clearUser: () => void
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      userId: null,
      userProfile: null,
      setUser: (profile) => set({ userId: profile.user_id, userProfile: profile }),
      clearUser: () => set({ userId: null, userProfile: null }),
    }),
    { name: 'nutrimind-user' }
  )
)
