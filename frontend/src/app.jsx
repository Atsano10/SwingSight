import { useState } from 'react'
import { BrowserRouter, Routes, Route, NavLink, Outlet, Navigate } from 'react-router-dom'
import Analysis from './pages/backTesting.jsx'
import LiveAnalysis from './pages/liveAnalysis.jsx'
import LogIn from './pages/Login.jsx'
import SignUp from './pages/Signup.jsx'
import { ProtectedRoute } from './components/ProtectedRoute.jsx'
import { useAuth } from './context/AuthContext.jsx'
import { DataProvider } from './context/dataContext.jsx'

function RootRedirect() {
    const { user, loading } = useAuth()
    if (loading) return null
    return <Navigate to={user ? '/signals' : '/login'} />
}

// Login/signup pages: logged-in users get sent to the app instead.
function GuestRoute({ children }) {
    const { user, loading } = useAuth()
    if (loading) return null
    return user ? <Navigate to='/signals' /> : children
}

function AppLayout() {
    const [isOpen, setIsOpen] = useState(false)
    const { logOut } = useAuth()
    return (
        <DataProvider>
            <header className='navbar'>
                <h1 className='title'>SwingSight</h1>
                <nav className='navButtons'>
                    <NavLink className='link' to="/signals">Signals</NavLink>
                    <NavLink className='link' to="/backtesting">Analysis</NavLink>
                    <button className='navOptions' onClick={() => setIsOpen(!isOpen)}>&#9776;</button>
                </nav>
            </header>
            <div className={`sidePanel ${isOpen ? 'open' : ''}`}>
                <div className="sideTop">
                    <div className='sideTitle'>SwingSight</div>
                    <button className='sideClose' onClick={() => setIsOpen(false)}>X</button>
                </div>
                <NavLink className='sideLink' to="/signals" onClick={() => setIsOpen(false)}>Signals</NavLink>
                <NavLink className='sideLink' to="/backtesting" onClick={() => setIsOpen(false)}>Analysis</NavLink>
                <button className='logOut' onClick={logOut}>Log Out</button>
            </div>
            <Outlet />
        </DataProvider>
    )
}

export default function App() {
    return (
        <BrowserRouter>
            <Routes>
                <Route path="/" element={<RootRedirect />} />
                <Route path="/login" element={<GuestRoute><LogIn /></GuestRoute>} />
                <Route path="/signup" element={<GuestRoute><SignUp /></GuestRoute>} />
                {/* The whole layout is protected, so data isn't fetched before login */}
                <Route element={<ProtectedRoute><AppLayout /></ProtectedRoute>}>
                    <Route path="/signals" element={<LiveAnalysis />} />
                    <Route path="/backtesting" element={<Analysis />} />
                </Route>
            </Routes>
        </BrowserRouter>
    )
}
