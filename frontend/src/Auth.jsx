
import { useState } from 'react'

const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

function Auth({ onLogin }) {
  const [mode, setMode] = useState('login')
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()

    setError('')
    setMessage('')
    setLoading(true)

    try {
      const isRegistering = mode === 'register'

      const endpoint = isRegistering
        ? '/auth/register'
        : '/auth/login'

      const payload = isRegistering
        ? {
            full_name: fullName,
            email,
            password
          }
        : {
            email,
            password
          }

      const response = await fetch(`${API_URL}${endpoint}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(payload)
      })

      const result = await response.json()

      if (!response.ok) {
        throw new Error(
          typeof result.detail === 'string'
            ? result.detail
            : 'Authentication failed.'
        )
      }

      if (isRegistering) {
        setMessage('Your account has been created. You can now sign in.')
        setMode('login')
        setFullName('')
        setPassword('')
      } else {
        onLogin({
          token: result.access_token,
          user: result.user
        })
      }
    } catch (err) {
      setError(err.message || 'Something went wrong.')
    } finally {
      setLoading(false)
    }
  }

  function switchMode() {
    setMode(mode === 'login' ? 'register' : 'login')
    setError('')
    setMessage('')
  }

  return (
    <div className="auth-page">

      {/* LEFT BRANDING PANEL */}
      <section className="auth-visual">

        <div className="auth-visual-content">

          <div className="auth-logo">
            <div className="auth-logo-icon">
              <span>✳</span>
            </div>

            <span>KNOWFLOW</span>
          </div>

          <div className="auth-visual-message">
            <span className="auth-eyebrow">
              INTELLIGENT KNOWLEDGE MANAGEMENT
            </span>

            <h1>
              Your organisation's knowledge,
              <span> always in flow.</span>
            </h1>

            <p>
              One intelligent workspace for company knowledge,
              document updates and AI-powered answers.
            </p>
          </div>

          <div className="auth-feature-card">
            <div className="auth-feature-icon">✧</div>

            <div>
              <strong>Knowledge that evolves</strong>
              <p>
                Keep your team's information organised,
                updated and accessible.
              </p>
            </div>

            <div className="auth-feature-status">
              <span></span>
              Connected
            </div>
          </div>

        </div>

        <div className="auth-decoration auth-decoration-one"></div>
        <div className="auth-decoration auth-decoration-two"></div>

        <div className="auth-visual-footer">
          <span>KNOWFLOW</span>
          <span>Smarter knowledge. Better decisions.</span>
        </div>

      </section>

      {/* RIGHT LOGIN PANEL */}
      <section className="auth-form-section">

        <div className="auth-form-container">

          <div className="auth-mobile-logo">
            <div className="auth-logo-icon">
              <span>✳</span>
            </div>
            <span>KNOWFLOW</span>
          </div>

          <div className="auth-heading">
            <span className="auth-welcome-label">
              {mode === 'login' ? 'WELCOME BACK' : 'GET STARTED'}
            </span>

            <h2>
              {mode === 'login'
                ? 'Sign in to KNOWFLOW'
                : 'Create your account'}
            </h2>

            <p>
              {mode === 'login'
                ? 'Enter your details to access your workspace.'
                : 'Register as an employee to join your organisation.'}
            </p>
          </div>

          {message && (
            <div className="auth-alert auth-success">
              <span>✓</span>
              {message}
            </div>
          )}

          {error && (
            <div className="auth-alert auth-error">
              <span>!</span>
              {error}
            </div>
          )}

          <form className="auth-form" onSubmit={handleSubmit}>

            {mode === 'register' && (
              <div className="auth-field">
                <label htmlFor="fullName">Full name</label>

                <input
                  id="fullName"
                  type="text"
                  placeholder="e.g. Alex Morgan"
                  value={fullName}
                  onChange={e => setFullName(e.target.value)}
                  autoComplete="name"
                  required
                />
              </div>
            )}

            <div className="auth-field">
              <label htmlFor="email">Work email address</label>

              <input
                id="email"
                type="email"
                placeholder="name@company.com"
                value={email}
                onChange={e => setEmail(e.target.value)}
                autoComplete="email"
                required
              />
            </div>

            <div className="auth-field">
              <label htmlFor="password">Password</label>

              <input
                id="password"
                type="password"
                placeholder="Enter your password"
                value={password}
                onChange={e => setPassword(e.target.value)}
                autoComplete={
                  mode === 'login' ? 'current-password' : 'new-password'
                }
                minLength={8}
                required
              />
            </div>

            <button
              type="submit"
              className="auth-submit"
              disabled={loading}
            >
              {loading
                ? 'Please wait...'
                : mode === 'login'
                  ? 'Sign in to workspace'
                  : 'Create account'}

              {!loading && <span>→</span>}
            </button>

          </form>

          <div className="auth-switch">
            {mode === 'login'
              ? "Don't have an account?"
              : 'Already have an account?'}

            <button type="button" onClick={switchMode}>
              {mode === 'login' ? 'Create account' : 'Sign in'}
            </button>
          </div>

          <div className="auth-security-note">
            <span>🔒</span>
            <p>Your workspace is protected with secure authentication.</p>
          </div>

        </div>

        <div className="auth-bottom-note">
          © {new Date().getFullYear()} KNOWFLOW. All rights reserved.
        </div>

      </section>

    </div>
  )
}

export default Auth
