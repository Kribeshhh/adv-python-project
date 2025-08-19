# Advanced Contact Management System

A comprehensive contact management system with real-time voice and video calling capabilities, built with Flask, Socket.IO, WebRTC, and modern web technologies.

## 🚀 Features

### Core Contact Management
- **User Authentication**: Secure registration and login system
- **Contact CRUD**: Add, edit, delete, and search contacts
- **Contact Details**: Store comprehensive contact information (name, email, phone, company, job title, address, notes)
- **Favorites**: Mark contacts as favorites for quick access
- **Search & Filter**: Real-time contact search and filtering

### Real-time Communication
- **Video Calls**: One-to-one and group video calling with WebRTC
- **Voice Calls**: Audio-only calling for bandwidth-conscious users
- **Room Management**: Create and join rooms with unique codes/links
- **Real-time Chat**: Text messaging during calls
- **Call Controls**: Mute/unmute microphone, camera on/off, end call

### Advanced Features
- **Room Types**: Support for both video and voice-only rooms
- **Private Rooms**: Password-protected rooms for secure communication
- **Call History**: Track all voice and video calls
- **Responsive Design**: Mobile-friendly interface
- **Real-time Updates**: Live notifications and status updates

## 🏗️ Architecture

### Backend (Flask + Socket.IO)
- **Flask 3.x**: Modern Python web framework
- **Flask-SocketIO**: Real-time bidirectional communication
- **SQLAlchemy**: Database ORM with SQLite
- **Eventlet**: Asynchronous networking library
- **Asyncio**: Concurrent programming support
- **Object-Oriented Design**: Modular class structure

### Frontend (HTML5 + JavaScript)
- **WebRTC**: Peer-to-peer video/audio communication
- **Socket.IO Client**: Real-time communication with backend
- **Responsive CSS**: Mobile-first design approach
- **Modern JavaScript**: ES6+ features and async/await

### Database Schema
- **Users**: Authentication and profile information
- **Contacts**: Contact details and relationships
- **Rooms**: Video/voice call room management
- **Calls**: Call history and statistics

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.8+
- pip (Python package manager)
- Modern web browser with WebRTC support

### Local Development

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd contact-management-system
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application**
   ```bash
   python src/main.py
   ```

5. **Access the application**
   - Open your browser and navigate to `http://localhost:5000`
   - Register a new account or login with existing credentials

## 🚀 Railway Deployment

### Automatic Deployment

1. **Connect to Railway**
   - Push your code to GitHub
   - Connect your GitHub repository to Railway
   - Railway will automatically detect the Python app

2. **Environment Variables**
   - No additional environment variables required
   - Railway automatically provides the `PORT` variable

3. **Deployment Configuration**
   - `Procfile`: Configured for gunicorn with eventlet workers
   - `requirements.txt`: All dependencies listed
   - Auto-scaling: Supports Railway's auto-scaling features

### Manual Deployment

1. **Install Railway CLI**
   ```bash
   npm install -g @railway/cli
   ```

2. **Login and deploy**
   ```bash
   railway login
   railway init
   railway up
   ```

## 📱 Usage Guide

### Getting Started
1. **Register**: Create a new account with your details
2. **Add Contacts**: Use the "Add Contact" button to add your contacts
3. **Create Rooms**: Set up video or voice call rooms
4. **Invite Others**: Share room codes or links with contacts
5. **Start Calling**: Join rooms and start communicating

### Contact Management
- **Add Contact**: Fill in contact details and save
- **Edit Contact**: Click the edit button on any contact card
- **Delete Contact**: Use the delete button to remove contacts
- **Search**: Use the search bar to find specific contacts
- **Favorites**: Mark important contacts as favorites

### Video/Voice Calling
- **Create Room**: Choose video or voice call type
- **Set Participants**: Define maximum number of participants
- **Private Rooms**: Enable password protection if needed
- **Join Room**: Enter room code or use shared link
- **Call Controls**: Use mute, camera, and end call buttons

## 🔧 Technical Details

### WebRTC Configuration
- **STUN Servers**: Google STUN servers for NAT traversal
- **Peer Connections**: Direct browser-to-browser communication
- **Media Streams**: Camera and microphone access
- **Cross-network**: Works across different networks and WiFi

### Socket.IO Events
- `connect/disconnect`: Connection management
- `join_room/leave_room`: Room management
- `offer/answer/ice_candidate`: WebRTC signaling
- `send_message`: Real-time chat
- `user_joined/user_left`: Participant updates

### Security Features
- **Password Hashing**: Bcrypt for secure password storage
- **Session Management**: Secure user sessions
- **CORS**: Configured for cross-origin requests
- **Input Validation**: Server-side validation for all inputs

## 🐛 Troubleshooting

### Common Issues

1. **Camera/Microphone Not Working**
   - Ensure browser permissions are granted
   - Check if other applications are using the devices
   - Try refreshing the page

2. **Connection Issues**
   - Check internet connectivity
   - Verify firewall settings
   - Try different browsers

3. **Room Creation Fails**
   - Check server logs for errors
   - Verify database connectivity
   - Ensure all required fields are filled

### Browser Compatibility
- **Chrome**: Full support (recommended)
- **Firefox**: Full support
- **Safari**: WebRTC support with limitations
- **Edge**: Full support

## 📊 Performance

### Scalability
- **Concurrent Users**: Supports multiple simultaneous users
- **Room Capacity**: Configurable participant limits
- **Database**: SQLite for development, PostgreSQL recommended for production
- **Real-time**: Optimized Socket.IO configuration

### Optimization
- **Eventlet Workers**: Asynchronous request handling
- **WebRTC**: Direct peer-to-peer communication reduces server load
- **Responsive Design**: Optimized for mobile and desktop
- **Caching**: Static file caching for improved performance

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Check the troubleshooting section
- Review the technical documentation
- Contact the development team

## 🔮 Future Enhancements

- **Screen Sharing**: Share screen during video calls
- **File Sharing**: Send files during conversations
- **Group Management**: Create contact groups
- **Calendar Integration**: Schedule calls and meetings
- **Mobile App**: Native mobile applications
- **Advanced Analytics**: Call statistics and reporting

