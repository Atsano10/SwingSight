import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { Analytics } from '@vercel/analytics/react'
import App from './app.jsx'
import { AuthProvider } from './context/AuthContext.jsx'
import './styles.css'

createRoot(document.getElementById('root')).render(
  <StrictMode>
      <AuthProvider>
        <App/>
      </AuthProvider>
      <Analytics />
  </StrictMode>,
)
