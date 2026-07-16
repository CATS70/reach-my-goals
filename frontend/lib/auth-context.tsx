"use client"

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react"
import { useRouter } from "next/navigation"
import { apiFetch } from "./api"
import type { TokenResponse, User } from "./types"

interface AuthContextValue {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  logout: () => Promise<void>
  fetcher: <T>(path: string, options?: Omit<Parameters<typeof apiFetch>[1], "token">) => Promise<T>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: Readonly<{ children: React.ReactNode }>) {
  const router = useRouter()
  const [token, setToken] = useState<string | null>(null)
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  const fetcher = useCallback(
    async <T,>(path: string, options: Omit<Parameters<typeof apiFetch>[1], "token"> = {}): Promise<T> => {
      try {
        return await apiFetch<T>(path, { ...options, token })
      } catch (error) {
        if (error instanceof Error && "status" in error && (error as { status: number }).status === 401) {
          setToken(null)
          setUser(null)
          router.push("/login")
        }
        throw error
      }
    },
    [token, router],
  )

  const login = useCallback(
    async (email: string, password: string) => {
      const tokenResponse = await apiFetch<TokenResponse>("/auth/login", {
        method: "POST",
        body: { email, password },
      })
      setToken(tokenResponse.access_token)
      const me = await apiFetch<User>("/auth/me", { token: tokenResponse.access_token })
      setUser(me)
      router.push("/")
    },
    [router],
  )

  const logout = useCallback(async () => {
    if (token) {
      await apiFetch("/auth/logout", { method: "POST", token }).catch(() => undefined)
    }
    setToken(null)
    setUser(null)
    router.push("/login")
  }, [token, router])

  useEffect(() => {
    // Tente de restaurer la session depuis le refresh token httpOnly après un rechargement de page.
    let active = true
    apiFetch<TokenResponse>("/auth/refresh", { method: "POST" })
      .then(async (tokenResponse) => {
        if (!active) return
        setToken(tokenResponse.access_token)
        const me = await apiFetch<User>("/auth/me", { token: tokenResponse.access_token })
        if (active) setUser(me)
      })
      .catch(() => undefined)
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const value = useMemo(
    () => ({ user, loading, login, logout, fetcher }),
    [user, loading, login, logout, fetcher],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider")
  return ctx
}
