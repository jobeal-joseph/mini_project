import { useState, useEffect, useCallback } from 'react'
import { Line } from 'react-chartjs-2'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Tooltip,
  Legend,
} from 'chart.js'
import { useAuth } from '../context/AuthContext'
import './OwnerDashboard.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000'

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend)

export default function OwnerDashboard() {
  const { token, isAuthenticated } = useAuth()
  const [activeTab, setActiveTab] = useState('overview')
  
  const [metrics, setMetrics] = useState(null)
  const [bookings, setBookings] = useState([])
  const [rooms, setRooms] = useState([])
  const [requests, setRequests] = useState([])
  const [roomTypes, setRoomTypes] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const fetchData = useCallback(async () => {
    if (!token) return
    try {
      const headers = { Authorization: `Bearer ${token}` }
      
      const [dashRes, bookRes, reqRes, roomsRes, typesRes] = await Promise.all([
        fetch(`${API_URL}/api/admin/dashboard`, { headers }),
        fetch(`${API_URL}/api/admin/bookings`, { headers }),
        fetch(`${API_URL}/api/admin/requests`, { headers }),
        fetch(`${API_URL}/api/admin/rooms`, { headers }),
        fetch(`${API_URL}/api/admin/room-types`, { headers }),
      ])

      const dData = await dashRes.json()
      const bData = await bookRes.json()
      const rData = await reqRes.json()
      const rmData = await roomsRes.json()
      const tData = await typesRes.json()

      setMetrics(dData)
      setBookings(bData.bookings || [])
      setRequests(rData.requests || [])
      setRooms(rmData.rooms || [])
      setRoomTypes(tData.room_types || [])
      setError('')
    } catch (err) {
      setError('Failed to load panel data. Backend might be restarting.')
    } finally {
      setLoading(false)
    }
  }, [token])

  useEffect(() => {
    if (!isAuthenticated || !token) {
      setLoading(false)
      return
    }
    setLoading(true)
    fetchData()
    const interval = setInterval(fetchData, 5000)
    return () => clearInterval(interval)
  }, [isAuthenticated, token, fetchData])

  const resolveRequest = async (id) => {
    try {
      await fetch(`${API_URL}/api/admin/requests/${id}/status`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ status: 'completed' })
      })
      fetchData()
    } catch (err) {
      alert("Failed to resolve request.")
    }
  }

  const updateBookingStatus = async (id, status) => {
    try {
      await fetch(`${API_URL}/api/admin/bookings/${id}/status`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ status })
      })
      fetchData()
    } catch (err) {
      alert("Failed to update booking.")
    }
  }

  const addRoom = async (e) => {
    e.preventDefault()
    const fd = new FormData(e.target)
    const data = Object.fromEntries(fd.entries())
    try {
      await fetch(`${API_URL}/api/admin/rooms`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify(data)
      })
      e.target.reset()
      fetchData()
    } catch (err) {
      alert("Failed to add room.")
    }
  }
  
  const updateRoomStatus = async (id, status) => {
    try {
      await fetch(`${API_URL}/api/admin/rooms/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ room_status: status })
      })
      fetchData()
    } catch (err) {
      alert("Failed to update room status.")
    }
  }

  if (!isAuthenticated) return null

  const revenueChartData = metrics?.revenue_series
    ? {
        labels: metrics.revenue_series.map((p) => p.date),
        datasets: [
          {
            label: 'Revenue',
            data: metrics.revenue_series.map((p) => p.revenue),
            borderColor: 'rgba(99, 102, 241, 1)',
            backgroundColor: 'rgba(129, 140, 248, 0.2)',
            tension: 0.3,
          },
        ],
      }
    : null

  return (
    <div className="admin-dashboard">
      <div className="dashboard-header-modern">
        <div>
          <h1>Admin Portal</h1>
          <p>Professional Hotel Management System</p>
        </div>
      </div>
      
      {error && <div className="dashboard-error">{error}</div>}
      
      <div className="admin-tabs">
        <button className={activeTab === 'overview' ? 'active' : ''} onClick={() => setActiveTab('overview')}>Overview</button>
        <button className={activeTab === 'bookings' ? 'active' : ''} onClick={() => setActiveTab('bookings')}>Bookings</button>
        <button className={activeTab === 'calendar' ? 'active' : ''} onClick={() => setActiveTab('calendar')}>Calendar</button>
        <button className={activeTab === 'rooms' ? 'active' : ''} onClick={() => setActiveTab('rooms')}>Rooms</button>
        <button className={activeTab === 'requests' ? 'active' : ''} onClick={() => setActiveTab('requests')}>Requests</button>
      </div>

      <div className="admin-content">
        {loading && !metrics ? <p className="loading-text">Loading management system...</p> : (
          <>
            {activeTab === 'overview' && metrics && (
              <div className="overview-tab">
                <div className="analytics-summary">
                  <div className="stat-card">
                    <span className="stat-value">{metrics.total_bookings}</span>
                    <span className="stat-label">Total Bookings</span>
                  </div>
                  <div className="stat-card">
                    <span className="stat-value">{metrics.active_guests}</span>
                    <span className="stat-label">Active Guests</span>
                  </div>
                  <div className="stat-card">
                    <span className="stat-value">{metrics.available_rooms}</span>
                    <span className="stat-label">Available Rooms</span>
                  </div>
                  <div className="stat-card highlight">
                    <span className="stat-value">{metrics.open_requests}</span>
                    <span className="stat-label">Open Requests</span>
                  </div>
                </div>
                {revenueChartData && (
                  <div className="analytics-chart-card">
                    <h2>Revenue Over Time</h2>
                    <Line data={revenueChartData} options={{ responsive: true, plugins: { legend: { display: false } } }} />
                  </div>
                )}
              </div>
            )}

            {activeTab === 'bookings' && (
              <div className="admin-panel">
                <h2>Bookings Management</h2>
                <div className="modern-table-wrapper">
                  <table className="modern-table">
                    <thead>
                      <tr>
                        <th>Guest</th>
                        <th>Room</th>
                        <th>Check-in</th>
                        <th>Check-out</th>
                        <th>Status</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {bookings.map(b => (
                        <tr key={b.booking_id}>
                          <td>{b.guest_name}</td>
                          <td><strong>{b.room_number}</strong> <span style={{fontSize:'0.8em', color:'var(--muted)'}}>({b.room_type})</span></td>
                          <td>{b.check_in}</td>
                          <td>{b.check_out}</td>
                          <td><span className={`status-badge ${b.status}`}>{b.status}</span></td>
                          <td>
                            <select 
                                value={b.status} 
                                onChange={(e) => updateBookingStatus(b.booking_id, e.target.value)}
                                className="status-select"
                            >
                                <option value="confirmed">Confirmed</option>
                                <option value="checked_in">Checked In</option>
                                <option value="completed">Completed</option>
                                <option value="cancelled">Cancelled</option>
                            </select>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {activeTab === 'calendar' && (
              <div className="admin-panel relative-panel">
                <h2>Bookings Calendar</h2>
                <p className="muted">Visual overview of upcoming reservations.</p>
                <div className="calendar-placeholder">
                   <div className="calendar-grid">
                      {bookings.map(b => (
                          <div key={b.booking_id} className="calendar-event">
                              <span className="event-date"><strong>{b.check_in}</strong> to <strong>{b.check_out}</strong></span>
                              <span className="event-details">{b.guest_name} - Room {b.room_number}</span>
                              <span className={`status-badge ${b.status}`}>{b.status}</span>
                          </div>
                      ))}
                   </div>
                </div>
              </div>
            )}

            {activeTab === 'rooms' && (
              <div className="rooms-management-tab">
                <div className="admin-grid">
                  <div className="admin-panel mt-2">
                    <h2>Rooms Inventory</h2>
                    <div className="modern-table-wrapper">
                        <table className="modern-table">
                            <thead>
                                <tr>
                                    <th>Room</th>
                                    <th>Type</th>
                                    <th>Price</th>
                                    <th>Status</th>
                                    <th>Update Status</th>
                                </tr>
                            </thead>
                            <tbody>
                                {rooms.map(r => (
                                    <tr key={r.room_id}>
                                        <td><strong>{r.room_number || `ID ${r.room_id}`}</strong> (Flr {r.floor_number})</td>
                                        <td>{r.room_type}</td>
                                        <td>${r.price_per_night}</td>
                                        <td><span className={`status-badge ${r.room_status}`}>{r.room_status}</span></td>
                                        <td>
                                            <select 
                                              value={r.room_status} 
                                              onChange={(e) => updateRoomStatus(r.room_id, e.target.value)}
                                              className="status-select"
                                            >
                                                <option value="available">Available</option>
                                                <option value="booked">Booked</option>
                                                <option value="occupied">Occupied</option>
                                                <option value="maintenance">Maintenance</option>
                                            </select>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                  </div>

                  <div className="admin-panel rooms-form-panel">
                    <h2>Add New Room</h2>
                    <form onSubmit={addRoom} className="add-room-form">
                      <div className="form-group-flex">
                        <input name="room_number" placeholder="Room Number (e.g. 101)" required className="base-input" />
                        <select name="room_type" required className="base-input" defaultValue="">
                          <option value="" disabled>Select Room Type</option>
                          {(roomTypes.length ? roomTypes : [
                            { name: 'Standard' },
                            { name: 'Deluxe' },
                            { name: 'Suite' },
                            { name: 'Family' },
                          ]).map((t) => (
                            <option key={t.name} value={t.name}>{t.name}</option>
                          ))}
                        </select>
                      </div>
                      <div className="form-group-flex">
                        <input name="floor_number" type="number" placeholder="Floor" defaultValue="1" required className="base-input" />
                        <input name="price_per_night" type="number" placeholder="Price per night ($)" required className="base-input" />
                      </div>
                      <div className="form-group-flex">
                        <input name="capacity" type="number" placeholder="Capacity (e.g. 2)" defaultValue="2" required className="base-input" />
                        <input name="bed_type" placeholder="Bed Type (e.g. Queen, King)" required className="base-input" />
                      </div>
                      <input name="amenities" placeholder="Amenities (comma separated)" className="base-input full-width" style={{marginTop: '1rem'}} />
                      <input name="room_image_urls" placeholder="Image URL (optional)" className="base-input full-width" style={{marginTop: '1rem'}} />
                      <textarea name="description" placeholder="Room Description" rows="3" className="base-input full-width" style={{marginTop: '1rem'}}></textarea>
                      <button type="submit" className="btn-primary" style={{marginTop:'1rem', width: '100%'}}>Add Room</button>
                    </form>
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'requests' && (
              <div className="admin-panel requests-panel">
                <div className="panel-header-flex">
                  <h2>Live Service Requests</h2>
                  <span className="live-indicator"><span className="dot"></span> Live Hub</span>
                </div>
                {requests.length === 0 ? (
                  <div className="empty-state-card">
                    <p>No active requests.</p>
                  </div>
                ) : (
                  <div className="issues-list-scroll">
                    {requests.map(r => (
                      <div key={r.request_id} className={`issue-card modern ${r.status}`}>
                        <div className="issue-top">
                          <div className="issue-room-badge">
                            Room {r.room_number || 'General'}
                            <span style={{opacity:0.6, fontSize:'0.8em', marginLeft: '10px'}}>{r.request_type}</span>
                          </div>
                          <span className={`status-text ${r.status}`}>{r.status}</span>
                        </div>
                        <div className="issue-content">
                          <p><strong>{r.guest_name}</strong> requested:</p>
                          <p className="issue-message">"{r.request_message}"</p>
                          <p style={{fontSize: '0.8rem', opacity: 0.5}}>{r.created_at}</p>
                        </div>
                        {r.status === 'pending' && (
                          <button onClick={() => resolveRequest(r.request_id)} className="btn-resolve">
                            Mark Completed
                          </button>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}
