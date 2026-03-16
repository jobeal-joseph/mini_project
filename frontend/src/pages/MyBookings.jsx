import { useState, useEffect } from 'react'
import { QRCodeCanvas as QRCode } from 'qrcode.react'
import { useAuth } from '../context/AuthContext'
import './MyBookings.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000'

export default function MyBookings() {
  const { token, isAuthenticated } = useAuth()
  const [bookings, setBookings] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [qrBooking, setQrBooking] = useState(null)
  const [qrData, setQrData] = useState(null)

  useEffect(() => {
    if (!isAuthenticated || !token) {
      setBookings([])
      setLoading(false)
      return
    }
    let cancelled = false
    
    const fetchBookings = () => {
      fetch(`${API_URL}/api/bookings`, {
        headers: { Authorization: `Bearer ${token}` },
      })
        .then((r) => {
          if (!r.ok) throw new Error('Failed to load bookings')
          return r.json()
        })
        .then((data) => {
          if (!cancelled) {
             setBookings(data.bookings || [])
             setError('')
          }
        })
        .catch((err) => {
          if (!cancelled && bookings.length === 0) {
             setError(err.message || 'Failed to load')
          }
        })
        .finally(() => {
          if (!cancelled) setLoading(false)
        })
    }
    
    setLoading(true)
    fetchBookings()
    
    const interval = setInterval(fetchBookings, 3000)
    
    return () => { 
      cancelled = true
      clearInterval(interval)
    }
  }, [isAuthenticated, token])

  const openQrForBooking = async (bookingId) => {
    try {
      const res = await fetch(`${API_URL}/api/checkin/qr?booking_id=${bookingId}`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!res.ok) {
        const data = await res.json().catch(() => ({}))
        throw new Error(data.error || 'Failed to get QR code')
      }
      const data = await res.json()
      setQrBooking(bookingId)
      setQrData(JSON.stringify(data.qr))
    } catch (err) {
      alert(err.message || 'Failed to load QR code')
    }
  }

  const closeQr = () => {
    setQrBooking(null)
    setQrData(null)
  }

  if (!isAuthenticated) {
    return (
      <div className="my-bookings-page">
        <div className="page-header">
          <h1>Guest Dashboard</h1>
          <p className="subtitle">Please sign in to view your reservations.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="my-bookings-page">
      <div className="page-header">
        <h1>Guest Dashboard</h1>
        <p className="subtitle">Manage your reservations and hotel services.</p>
      </div>

      {error && <div className="bookings-error">{error}</div>}

      <div className="dashboard-grid">
        <div className="dashboard-section main-content">
          <h2>My Reservations</h2>
          {loading ? (
            <p className="muted">Retrieving your bookings…</p>
          ) : bookings.length === 0 ? (
            <p className="muted">You currently have no active reservations. Talk to our AI Concierge below to instantly book a room.</p>
          ) : (
            <ul className="bookings-list">
              {bookings.map((b) => (
                <li key={b.booking_id} className="booking-card">
                  <div className="booking-header">
                    <span className="room-type">{b.room_type}</span>
                    <span className={`status status-${b.status}`}>{b.status}</span>
                  </div>
                  <div className="booking-details">
                    <p><strong>Guest Name</strong> {b.guest_name}</p>
                    <p><strong>Check-in</strong> {b.check_in}</p>
                    <p><strong>Check-out</strong> {b.check_out}</p>
                    {b.created_at && <p className="created"><strong>Booked On</strong> {new Date(b.created_at).toLocaleDateString()}</p>}
                  </div>
                  {(b.status === 'confirmed' || b.status === 'checked_in') && (
                    <button className="btn-secondary" onClick={() => openQrForBooking(b.booking_id)}>
                      Show Check-in QR
                    </button>
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="dashboard-section sidebar-content">
          <h2>Quick Services</h2>
          <p className="muted" style={{marginBottom: '1.5rem', fontSize: '0.9rem'}}>Need something during your stay? Just tap and speak to our Voice Assistant or select an option below.</p>
          <div className="services-placeholder">
            <button className="service-btn" onClick={() => alert("Talk to AI Assistant to order Room Service.")}>
              Order Room Service <span>›</span>
            </button>
            <button className="service-btn" onClick={() => alert("Talk to AI Assistant to request Housekeeping.")}>
              Request Housekeeping <span>›</span>
            </button>
            <button className="service-btn" onClick={() => alert("Talk to AI Assistant for late checkout.")}>
              Late Checkout <span>›</span>
            </button>
            <button className="service-btn" onClick={() => alert("Talk to AI Assistant to report an issue.")}>
              Report Issue <span>›</span>
            </button>
          </div>
        </div>
      </div>

      {qrData && (
        <div className="qr-modal-overlay" onClick={closeQr}>
          <div className="qr-modal" onClick={(e) => e.stopPropagation()}>
            <h2>Your Check-in QR</h2>
            <p className="muted">Present this at the front desk or use it with supported kiosks for faster check-in.</p>
            <div className="qr-wrapper">
              <QRCode value={qrData} size={200} />
            </div>
            <button className="btn-primary" onClick={closeQr} style={{ marginTop: '1rem', width: '100%' }}>
              Close
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
