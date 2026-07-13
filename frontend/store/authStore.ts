import { create } from 'zustand'
import { supabase } from '../lib/supabase'

interface AuthState {
  user: any
  session: any
  isAuthenticated: boolean
  isLoading: boolean

  login: (email: string, password: string) => Promise<void>
  register: (email: string, password: string, name: string) => Promise<void>
  logout: () => Promise<void>
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  session: null,
  isAuthenticated: false,
  isLoading: false,

  // 🔥 LOGIN
  login: async (email, password) => {
    try {
      console.log("LOGIN START")
      set({ isLoading: true })

      const { data, error } = await supabase.auth.signInWithPassword({
        email,
        password,
      })

      console.log("LOGIN DATA:", data)
      console.log("LOGIN ERROR:", error)

      if (error) {
        set({ isLoading: false })
        alert(error.message)
        return
      }

      if (data.user) {
        set({
          user: data.user,
          session: data.session,
          isAuthenticated: true,
          isLoading: false
        })
      }

    } catch (err) {
      console.log("LOGIN CRASH:", err)
      set({ isLoading: false })
    }
  },

  // 🔥 REGISTER
  register: async (email, password, name) => {
    try {
      console.log("REGISTER START")
      set({ isLoading: true })

      const { data, error } = await supabase.auth.signUp({
        email,
        password,
        options: {
          data: { name }
        }
      })

      console.log("REGISTER DATA:", data)
      console.log("REGISTER ERROR:", error)

      if (error) {
        set({ isLoading: false })
        alert(error.message)
        return
      }

      if (data.user) {
        set({
          user: data.user,
          session: data.session,
          isAuthenticated: true,
          isLoading: false
        })
      }

    } catch (err) {
      console.log("REGISTER CRASH:", err)
      set({ isLoading: false })
    }
  },

  // 🔥 LOGOUT
  logout: async () => {
    await supabase.auth.signOut()
    set({
      user: null,
      session: null,
      isAuthenticated: false
    })
  }
}))