import { Link, Outlet } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import VoiceWidget from './VoiceWidget'
import './Layout.css'

export default function Layout() {
  const { user, isAuthenticated, logout } = useAuth()

  // For this demo, let's treat any user with 'admin' in email as an owner, else simple user
  // Or we just show all if logged in based on existing logic
  const isAdmin = user?.email?.toLowerCase().includes('admin')

  return (
    <div className="layout">
      <header className="header">
        <Link to="/" className="logo">
          <span className="highlight">DEW</span>
        </Link>
        <nav className="nav">
          {!isAuthenticated ? (
             <>
               <Link to="/">Home</Link>
               <a href="/#rooms">Rooms</a>
               <Link to="/login">Login</Link>
               <Link to="/signup" className="signup-link">Sign up</Link>
             </>
          ) : isAdmin ? (
             /* Admin Navigation */
             <>
               <Link to="/dashboard">Dashboard</Link>
               <Link to="/dashboard">Bookings</Link>
               <Link to="/dashboard">Requests</Link>
               <a href="/#rooms">Rooms</a>
               <Link to="/dashboard">Analytics</Link>
             </>
          ) : (
             /* User Navigation */
             <>
               <Link to="/">Home</Link>
               <a href="/#rooms">Rooms</a>
               <Link to="/my-bookings">Bookings</Link>
               <Link to="/my-bookings">Services</Link>
             </>
          )}

          {isAuthenticated && (
            <span className="user-nav">
              <span className="user-name">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>
                {user?.name || user?.email}
              </span>
              <button type="button" className="logout-btn" onClick={logout}>Logout</button>
            </span>
          )}
        </nav>
      </header>
      <main className="main">
        <Outlet />
      </main>
      <VoiceWidget />
    </div>
  )
}
