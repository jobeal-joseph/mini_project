import { useAuth } from '../context/AuthContext'
import { Link } from 'react-router-dom'
import './Home.css'

export default function Home() {
  const { isAuthenticated } = useAuth()

  const rooms = [
    {
      id: 'standard',
      name: 'Deluxe King Room',
      image: 'https://images.unsplash.com/photo-1611892440504-42a792e24d32?q=80&w=1000&auto=format&fit=crop',
      description: 'A cozy and modern retreat perfect for solo travelers or couples.',
      price: '$250',
      amenities: ['King Bed', 'City View', 'Free WiFi']
    },
    {
      id: 'deluxe',
      name: 'Premium Ocean View',
      image: 'https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?q=80&w=1000&auto=format&fit=crop',
      description: 'Spacious luxury with panoramic sea views and premium amenities.',
      price: '$450',
      amenities: ['Ocean View', 'Balcony', 'Minibar']
    },
    {
      id: 'suite',
      name: 'Presidential Suite',
      image: 'https://images.unsplash.com/photo-1631049307264-da0ec9d70304?q=80&w=1000&auto=format&fit=crop',
      description: 'The ultimate premium experience with a private living area.',
      price: '$950',
      amenities: ['2 Bedrooms', 'Private Lounge', 'Butler Service']
    }
  ]

  return (
    <div className="home-page">
      <section className="hero-section">
        <div className="hero-bg">
          <img src="https://www.tripadvisor.in/Hotel_Review-g304554-d7621418-Reviews-JW_Marriott_Mumbai_Sahar-Mumbai_Maharashtra.html" alt="Hotel Exterior" />
          <div className="hero-overlay"></div>
        </div>
        
        <div className="hero-content">
          <span className="hero-subtitle">Welcome to</span>
          <h1 className="hero-title">DEW HOTEL & SPA</h1>
          <p className="hero-desc">Experience unparalleled luxury and seamless hospitality powered by our AI Voice Concierge.</p>
          
          <div className="hero-actions">
            <a href="#rooms" className="btn-primary">Explore Rooms</a>
            {!isAuthenticated && (
              <span className="auth-hint">Sign in to talk to our AI Assistant</span>
            )}
          </div>
        </div>
      </section>

      <section id="rooms" className="rooms-section">
        <div className="section-header">
          <span className="section-subtitle">Accommodations</span>
          <h2>Our Signature Rooms</h2>
          <p>Discover our meticulously designed spaces for your ultimate comfort and relaxation.</p>
        </div>
        
        <div className="rooms-grid">
          {rooms.map(room => (
            <div key={room.id} className="room-card glass-panel">
              <div className="room-image">
                <img src={room.image} alt={room.name} />
                <div className="room-price-badge"><span>{room.price}</span> / night</div>
              </div>
              <div className="room-content">
                <h3>{room.name}</h3>
                <p>{room.description}</p>
                <div className="room-amenities">
                  {room.amenities.map(a => <span key={a}>{a}</span>)}
                </div>
                <button className="btn-outline w-100 mt-4">Book via AI</button>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="features-section">
        <div className="feature-grid">
          <div className="feature-text">
            <span className="section-subtitle">Innovation</span>
            <h2>Meet Your AI Concierge</h2>
            <p>Our state-of-the-art Voice Assistant is available 24/7. Simply tap the floating microphone and speak naturally to book a room, order room service, or ask questions about the hotel.</p>
            <ul className="feature-list">
              <li>Instant Room Bookings</li>
              <li>Live Room Service Requests</li>
              <li>Local Recommendations</li>
            </ul>
          </div>
          <div className="feature-image glass-panel">
            <img src="https://images.unsplash.com/photo-1566073771259-6a8506099945?q=80&w=1000&auto=format&fit=crop" alt="Hotel Lounge" />
          </div>
        </div>
      </section>
    </div>
  )
}
