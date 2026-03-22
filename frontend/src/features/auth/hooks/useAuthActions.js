import { useState } from 'react'
import { loginUser, registerUser } from '@/features/auth/services/authService'

export function useAuthActions() {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const login = async (username, password) => {
    setLoading(true)
    setError('')
    try {
      return await loginUser(username, password)
    } catch (err) {
      setError(err.message)
      throw err
    } finally {
      setLoading(false)
    }
  }

  const register = async (username, password) => {
    setLoading(true)
    setError('')
    try {
      return await registerUser(username, password)
    } catch (err) {
      setError(err.message)
      throw err
    } finally {
      setLoading(false)
    }
  }

  return { loading, error, setError, login, register }
}
