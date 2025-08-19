// Advanced Contact Management System - Frontend JavaScript

// Global variables
let currentUser = null;
let socket = null;
let localStream = null;
let remoteStream = null;
let peerConnection = null;
let currentRoom = null;
let callTimer = null;
let callStartTime = null;

// API endpoints
const API = {
    auth: '/api/auth',
    contacts: '/api/contacts',
    rooms: '/api/rooms',
    calls: '/api/calls'
};

// WebRTC configuration
const rtcConfig = {
    iceServers: [
        { urls: 'stun:stun.l.google.com:19302' },
        { urls: 'stun:stun1.l.google.com:19302' },
        { urls: 'stun:stun2.l.google.com:19302' }
    ]
};

// Initialize application
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

async function initializeApp() {
    showLoading();
    
    try {
        // Check authentication status
        const authResponse = await fetch(`${API.auth}/check-auth`);
        const authData = await authResponse.json();
        
        if (authData.success && authData.authenticated) {
            currentUser = authData.user;
            showApp();
            await loadDashboardData();
            initializeSocket();
        } else {
            showAuth();
        }
    } catch (error) {
        console.error('Initialization error:', error);
        showAuth();
    } finally {
        hideLoading();
    }
}

// Loading functions
function showLoading() {
    document.getElementById('loading-screen').style.display = 'flex';
}

function hideLoading() {
    document.getElementById('loading-screen').style.display = 'none';
}

// Authentication functions
function showAuth() {
    document.getElementById('auth-container').classList.remove('hidden');
    document.getElementById('app-container').classList.add('hidden');
}

function showApp() {
    document.getElementById('auth-container').classList.add('hidden');
    document.getElementById('app-container').classList.remove('hidden');
    
    if (currentUser) {
        document.getElementById('user-name').textContent = currentUser.full_name;
    }
}

function showLogin() {
    document.getElementById('login-page').classList.add('active');
    document.getElementById('register-page').classList.remove('active');
}

function showRegister() {
    document.getElementById('register-page').classList.add('active');
    document.getElementById('login-page').classList.remove('active');
}

// Password toggle
function togglePassword(inputId) {
    const input = document.getElementById(inputId);
    const button = input.nextElementSibling.nextElementSibling;
    const icon = button.querySelector('i');
    
    if (input.type === 'password') {
        input.type = 'text';
        icon.className = 'fas fa-eye-slash';
    } else {
        input.type = 'password';
        icon.className = 'fas fa-eye';
    }
}

// Form handlers
document.getElementById('login-form').addEventListener('submit', async function(e) {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const data = Object.fromEntries(formData);
    
    try {
        const response = await fetch(`${API.auth}/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            currentUser = result.user;
            showNotification('Login successful!', 'success');
            showApp();
            await loadDashboardData();
            initializeSocket();
        } else {
            showNotification(result.message, 'error');
        }
    } catch (error) {
        showNotification('Login failed. Please try again.', 'error');
    }
});

document.getElementById('register-form').addEventListener('submit', async function(e) {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const data = Object.fromEntries(formData);
    
    // Validate password confirmation
    if (data.password !== data.confirm_password) {
        showNotification('Passwords do not match', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${API.auth}/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            currentUser = result.user;
            showNotification('Registration successful!', 'success');
            showApp();
            await loadDashboardData();
            initializeSocket();
        } else {
            showNotification(result.message, 'error');
        }
    } catch (error) {
        showNotification('Registration failed. Please try again.', 'error');
    }
});

// Logout function
async function logout() {
    try {
        await fetch(`${API.auth}/logout`, { method: 'POST' });
        currentUser = null;
        if (socket) {
            socket.disconnect();
            socket = null;
        }
        showAuth();
        showNotification('Logged out successfully', 'success');
    } catch (error) {
        showNotification('Logout failed', 'error');
    }
}

// Navigation
function navigateToPage(pageName) {
    // Update nav links
    document.querySelectorAll('.nav-link').forEach(link => {
        link.classList.remove('active');
        if (link.dataset.page === pageName) {
            link.classList.add('active');
        }
    });
    
    // Update pages
    document.querySelectorAll('.page').forEach(page => {
        page.classList.remove('active');
    });
    document.getElementById(`${pageName}-page`).classList.add('active');
    
    // Load page data
    switch (pageName) {
        case 'contacts':
            loadContacts();
            break;
        case 'rooms':
            loadRooms();
            break;
        case 'calls':
            loadCallHistory();
            break;
    }
}

// Add event listeners for navigation
document.querySelectorAll('.nav-link').forEach(link => {
    link.addEventListener('click', function(e) {
        e.preventDefault();
        navigateToPage(this.dataset.page);
    });
});

// Dashboard functions
async function loadDashboardData() {
    try {
        // Load contact stats
        const contactStatsResponse = await fetch(`${API.contacts}/stats`);
        const contactStats = await contactStatsResponse.json();
        
        if (contactStats.success) {
            document.getElementById('total-contacts').textContent = contactStats.stats.total_contacts;
            document.getElementById('favorite-contacts').textContent = contactStats.stats.favorites_count;
        }
        
        // Load call stats
        const callStatsResponse = await fetch(`${API.calls}/statistics`);
        const callStats = await callStatsResponse.json();
        
        if (callStats.success) {
            document.getElementById('total-calls').textContent = callStats.statistics.total_calls;
        }
        
        // Load room stats
        const roomsResponse = await fetch(`${API.rooms}/my-rooms`);
        const rooms = await roomsResponse.json();
        
        if (rooms.success) {
            document.getElementById('active-rooms').textContent = rooms.count;
        }
        
        // Load recent calls
        await loadRecentCalls();
        
    } catch (error) {
        console.error('Error loading dashboard data:', error);
    }
}

async function loadRecentCalls() {
    try {
        const response = await fetch(`${API.calls}/history?limit=5`);
        const data = await response.json();
        
        if (data.success) {
            const container = document.getElementById('recent-calls');
            
            if (data.calls.length === 0) {
                container.innerHTML = '<p>No recent calls</p>';
                return;
            }
            
            container.innerHTML = data.calls.map(call => `
                <div class="call-item">
                    <div class="call-icon">
                        <i class="fas fa-${call.is_video_call ? 'video' : 'phone'}"></i>
                    </div>
                    <div class="call-details">
                        <div class="call-title">${call.call_type.replace('_', ' ').toUpperCase()}</div>
                        <div class="call-meta">
                            ${new Date(call.started_at).toLocaleDateString()} • 
                            <span class="call-duration">${call.duration_formatted}</span>
                        </div>
                    </div>
                </div>
            `).join('');
        }
    } catch (error) {
        console.error('Error loading recent calls:', error);
    }
}

// Contact management
async function loadContacts(filter = 'all', search = '') {
    try {
        let url = `${API.contacts}/?`;
        if (filter === 'favorites') url += 'favorites_only=true&';
        if (search) url += `search=${encodeURIComponent(search)}&`;
        
        const response = await fetch(url);
        const data = await response.json();
        
        if (data.success) {
            displayContacts(data.contacts);
        }
    } catch (error) {
        console.error('Error loading contacts:', error);
    }
}

function displayContacts(contacts) {
    const container = document.getElementById('contacts-grid');
    const emptyState = document.getElementById('contacts-empty');
    
    if (contacts.length === 0) {
        container.style.display = 'none';
        emptyState.classList.remove('hidden');
        return;
    }
    
    container.style.display = 'grid';
    emptyState.classList.add('hidden');
    
    container.innerHTML = contacts.map(contact => `
        <div class="contact-card">
            <div class="contact-header">
                <div>
                    <div class="contact-name">${contact.full_name}</div>
                    <div class="contact-info">${contact.display_info}</div>
                </div>
                <button class="contact-favorite" onclick="toggleContactFavorite(${contact.id})">
                    <i class="fas fa-star${contact.is_favorite ? '' : '-o'}"></i>
                </button>
            </div>
            <div class="contact-actions">
                ${contact.can_call ? `<button class="btn btn-outline" onclick="startCall(${contact.id}, 'voice')">
                    <i class="fas fa-phone"></i> Call
                </button>` : ''}
                ${contact.can_video_call ? `<button class="btn btn-primary" onclick="startCall(${contact.id}, 'video')">
                    <i class="fas fa-video"></i> Video
                </button>` : ''}
                <button class="btn btn-outline" onclick="editContact(${contact.id})">
                    <i class="fas fa-edit"></i> Edit
                </button>
                <button class="btn btn-danger" onclick="deleteContact(${contact.id})">
                    <i class="fas fa-trash"></i>
                </button>
            </div>
        </div>
    `).join('');
}

// Contact search
document.getElementById('contact-search').addEventListener('input', function(e) {
    const searchTerm = e.target.value;
    loadContacts('all', searchTerm);
});

// Contact filters
document.querySelectorAll('.filter-btn').forEach(btn => {
    btn.addEventListener('click', function() {
        document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
        this.classList.add('active');
        loadContacts(this.dataset.filter);
    });
});

// Contact modal functions
function showAddContact() {
    document.getElementById('contact-modal-title').textContent = 'Add Contact';
    document.getElementById('contact-form').reset();
    document.getElementById('contact-id').value = '';
    showModal('contact-modal');
}

async function editContact(contactId) {
    try {
        const response = await fetch(`${API.contacts}/${contactId}`);
        const data = await response.json();
        
        if (data.success) {
            const contact = data.contact;
            document.getElementById('contact-modal-title').textContent = 'Edit Contact';
            document.getElementById('contact-id').value = contact.id;
            document.getElementById('contact-first-name').value = contact.first_name;
            document.getElementById('contact-last-name').value = contact.last_name;
            document.getElementById('contact-email').value = contact.email || '';
            document.getElementById('contact-phone').value = contact.phone || '';
            document.getElementById('contact-company').value = contact.company || '';
            document.getElementById('contact-job-title').value = contact.job_title || '';
            document.getElementById('contact-address').value = contact.address || '';
            document.getElementById('contact-notes').value = contact.notes || '';
            document.getElementById('contact-favorite').checked = contact.is_favorite;
            
            showModal('contact-modal');
        }
    } catch (error) {
        showNotification('Error loading contact', 'error');
    }
}

// Contact form handler
document.getElementById('contact-form').addEventListener('submit', async function(e) {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const data = Object.fromEntries(formData);
    const contactId = data.id;
    
    try {
        const url = contactId ? `${API.contacts}/${contactId}` : API.contacts;
        const method = contactId ? 'PUT' : 'POST';
        
        const response = await fetch(url, {
            method,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            showNotification(contactId ? 'Contact updated!' : 'Contact added!', 'success');
            closeModal('contact-modal');
            loadContacts();
            loadDashboardData();
        } else {
            showNotification(result.message, 'error');
        }
    } catch (error) {
        showNotification('Error saving contact', 'error');
    }
});

async function toggleContactFavorite(contactId) {
    try {
        const response = await fetch(`${API.contacts}/${contactId}/favorite`, {
            method: 'POST'
        });
        
        const result = await response.json();
        
        if (result.success) {
            loadContacts();
            loadDashboardData();
        }
    } catch (error) {
        showNotification('Error updating favorite', 'error');
    }
}

async function deleteContact(contactId) {
    if (!confirm('Are you sure you want to delete this contact?')) {
        return;
    }
    
    try {
        const response = await fetch(`${API.contacts}/${contactId}`, {
            method: 'DELETE'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showNotification('Contact deleted', 'success');
            loadContacts();
            loadDashboardData();
        } else {
            showNotification(result.message, 'error');
        }
    } catch (error) {
        showNotification('Error deleting contact', 'error');
    }
}

// Room management
async function loadRooms() {
    try {
        const response = await fetch(`${API.rooms}/my-rooms`);
        const data = await response.json();
        
        if (data.success) {
            displayRooms(data.rooms);
        }
    } catch (error) {
        console.error('Error loading rooms:', error);
    }
}

function displayRooms(rooms) {
    const container = document.getElementById('rooms-grid');
    const emptyState = document.getElementById('rooms-empty');
    
    if (rooms.length === 0) {
        container.style.display = 'none';
        emptyState.classList.remove('hidden');
        return;
    }
    
    container.style.display = 'grid';
    emptyState.classList.add('hidden');
    
    container.innerHTML = rooms.map(room => `
        <div class="room-card">
            <div class="room-header">
                <div>
                    <div class="room-name">${room.room_name}</div>
                    <div class="room-type">
                        <i class="fas fa-${room.room_type === 'video' ? 'video' : 'microphone'}"></i>
                        ${room.room_type.toUpperCase()}
                    </div>
                </div>
            </div>
            <div class="room-info">
                <p><strong>Code:</strong> ${room.room_code}</p>
                <p><strong>Participants:</strong> ${room.current_participants}/${room.max_participants}</p>
                <p><strong>Status:</strong> ${room.is_active ? 'Active' : 'Inactive'}</p>
            </div>
            <div class="room-actions">
                <button class="btn btn-primary" onclick="joinRoom('${room.room_code}')">
                    <i class="fas fa-sign-in-alt"></i> Join
                </button>
                <button class="btn btn-outline" onclick="copyRoomLink('${room.room_code}')">
                    <i class="fas fa-copy"></i> Copy Link
                </button>
                <button class="btn btn-danger" onclick="deactivateRoom('${room.room_code}')">
                    <i class="fas fa-times"></i> Close
                </button>
            </div>
        </div>
    `).join('');
}

function showCreateRoom() {
    document.getElementById('room-form').reset();
    showModal('room-modal');
}

function showJoinRoom() {
    document.getElementById('join-room-form').reset();
    showModal('join-room-modal');
}

// Room form handlers
document.getElementById('room-form').addEventListener('submit', async function(e) {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const data = Object.fromEntries(formData);
    
    try {
        const response = await fetch(API.rooms, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        const result = await response.json();
        
        if (result.success) {
            showNotification('Room created successfully!', 'success');
            closeModal('room-modal');
            loadRooms();
            loadDashboardData();
        } else {
            showNotification(result.message, 'error');
        }
    } catch (error) {
        showNotification('Error creating room', 'error');
    }
});

document.getElementById('join-room-form').addEventListener('submit', async function(e) {
    e.preventDefault();
    
    const formData = new FormData(e.target);
    const data = Object.fromEntries(formData);
    
    await joinRoom(data.room_code, data.password);
    closeModal('join-room-modal');
});

// Room private checkbox handler
document.getElementById('room-private').addEventListener('change', function() {
    const passwordGroup = document.getElementById('room-password-group');
    passwordGroup.style.display = this.checked ? 'block' : 'none';
});

async function joinRoom(roomCode, password = '') {
    try {
        const response = await fetch(`${API.rooms}/${roomCode}/join`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ password })
        });
        
        const result = await response.json();
        
        if (result.success) {
            currentRoom = result.room;
            await initializeCall();
            showNotification('Joined room successfully!', 'success');
        } else {
            showNotification(result.message, 'error');
        }
    } catch (error) {
        showNotification('Error joining room', 'error');
    }
}

async function copyRoomLink(roomCode) {
    try {
        const link = `${window.location.origin}/join/${roomCode}`;
        await navigator.clipboard.writeText(link);
        showNotification('Room link copied to clipboard!', 'success');
    } catch (error) {
        showNotification('Error copying link', 'error');
    }
}

async function deactivateRoom(roomCode) {
    if (!confirm('Are you sure you want to close this room?')) {
        return;
    }
    
    try {
        const response = await fetch(`${API.rooms}/${roomCode}/deactivate`, {
            method: 'POST'
        });
        
        const result = await response.json();
        
        if (result.success) {
            showNotification('Room closed', 'success');
            loadRooms();
            loadDashboardData();
        } else {
            showNotification(result.message, 'error');
        }
    } catch (error) {
        showNotification('Error closing room', 'error');
    }
}

// Call History
async function loadCallHistory() {
    try {
        const response = await fetch(`${API.calls}/history`);
        const data = await response.json();
        
        if (data.success) {
            displayCallHistory(data.calls);
        }
    } catch (error) {
        console.error('Error loading call history:', error);
    }
}

function displayCallHistory(calls) {
    const container = document.getElementById('calls-list');
    const emptyState = document.getElementById('calls-empty');
    
    if (calls.length === 0) {
        container.style.display = 'none';
        emptyState.classList.remove('hidden');
        return;
    }
    
    container.style.display = 'block';
    emptyState.classList.add('hidden');
    
    container.innerHTML = calls.map(call => `
        <div class="call-item">
            <div class="call-icon">
                <i class="fas fa-${call.is_video_call ? 'video' : 'phone'}"></i>
            </div>
            <div class="call-details">
                <div class="call-title">${call.call_type.replace('_', ' ').toUpperCase()}</div>
                <div class="call-meta">
                    ${new Date(call.started_at).toLocaleDateString()} • 
                    ${new Date(call.started_at).toLocaleTimeString()} • 
                    <span class="call-duration">${call.duration_formatted}</span>
                </div>
            </div>
        </div>
    `).join('');
}

// WebRTC and Socket.IO functions
function initializeSocket() {
    socket = io();
    
    socket.on('connect', () => {
        console.log('Connected to server');
    });
    
    socket.on('disconnect', () => {
        console.log('Disconnected from server');
    });
    
    socket.on('user_joined', (data) => {
        showNotification(`${data.user_name} joined the room`, 'success');
        updateParticipantCount(data.participants_count);
    });
    
    socket.on('user_left', (data) => {
        showNotification('A user left the room', 'warning');
        updateParticipantCount(data.participants_count);
    });
    
    socket.on('offer', async (data) => {
        await handleOffer(data.offer, data.sender_id);
    });
    
    socket.on('answer', async (data) => {
        await handleAnswer(data.answer);
    });
    
    socket.on('ice_candidate', async (data) => {
        await handleIceCandidate(data.candidate);
    });
    
    socket.on('new_message', (data) => {
        displayChatMessage(data);
    });
    
    socket.on('call_started', (data) => {
        showNotification('Call started', 'success');
    });
    
    socket.on('call_ended', (data) => {
        showNotification(`Call ended (${data.duration})`, 'warning');
        endCall();
    });
}

async function initializeCall() {
    try {
        // Get user media
        const constraints = {
            video: currentRoom.room_type === 'video',
            audio: true
        };
        
        localStream = await navigator.mediaDevices.getUserMedia(constraints);
        
        // Show call interface
        document.getElementById('call-interface').classList.remove('hidden');
        document.getElementById('call-room-name').textContent = currentRoom.room_name;
        
        // Set local video
        if (constraints.video) {
            document.getElementById('local-video').srcObject = localStream;
        }
        
        // Initialize peer connection
        peerConnection = new RTCPeerConnection(rtcConfig);
        
        // Add local stream to peer connection
        localStream.getTracks().forEach(track => {
            peerConnection.addTrack(track, localStream);
        });
        
        // Handle remote stream
        peerConnection.ontrack = (event) => {
            remoteStream = event.streams[0];
            document.getElementById('remote-video').srcObject = remoteStream;
        };
        
        // Handle ICE candidates
        peerConnection.onicecandidate = (event) => {
            if (event.candidate) {
                socket.emit('ice_candidate', {
                    candidate: event.candidate,
                    room_code: currentRoom.room_code,
                    target_id: 'room'
                });
            }
        };
        
        // Join room via socket
        socket.emit('join_room', {
            room_code: currentRoom.room_code,
            user_id: currentUser.id
        });
        
        // Start call timer
        startCallTimer();
        
    } catch (error) {
        console.error('Error initializing call:', error);
        showNotification('Error accessing camera/microphone', 'error');
    }
}

async function handleOffer(offer, senderId) {
    try {
        await peerConnection.setRemoteDescription(offer);
        const answer = await peerConnection.createAnswer();
        await peerConnection.setLocalDescription(answer);
        
        socket.emit('answer', {
            answer: answer,
            target_id: senderId,
            room_code: currentRoom.room_code
        });
    } catch (error) {
        console.error('Error handling offer:', error);
    }
}

async function handleAnswer(answer) {
    try {
        await peerConnection.setRemoteDescription(answer);
    } catch (error) {
        console.error('Error handling answer:', error);
    }
}

async function handleIceCandidate(candidate) {
    try {
        await peerConnection.addIceCandidate(candidate);
    } catch (error) {
        console.error('Error handling ICE candidate:', error);
    }
}

// Call controls
function toggleMute() {
    const audioTrack = localStream.getAudioTracks()[0];
    if (audioTrack) {
        audioTrack.enabled = !audioTrack.enabled;
        const btn = document.getElementById('mute-btn');
        const icon = btn.querySelector('i');
        
        if (audioTrack.enabled) {
            icon.className = 'fas fa-microphone';
            btn.classList.remove('active');
        } else {
            icon.className = 'fas fa-microphone-slash';
            btn.classList.add('active');
        }
        
        socket.emit('toggle_mute', {
            room_code: currentRoom.room_code,
            user_id: currentUser.id,
            is_muted: !audioTrack.enabled
        });
    }
}

function toggleVideo() {
    const videoTrack = localStream.getVideoTracks()[0];
    if (videoTrack) {
        videoTrack.enabled = !videoTrack.enabled;
        const btn = document.getElementById('video-btn');
        const icon = btn.querySelector('i');
        
        if (videoTrack.enabled) {
            icon.className = 'fas fa-video';
            btn.classList.remove('active');
        } else {
            icon.className = 'fas fa-video-slash';
            btn.classList.add('active');
        }
        
        socket.emit('toggle_video', {
            room_code: currentRoom.room_code,
            user_id: currentUser.id,
            is_video_enabled: videoTrack.enabled
        });
    }
}

function toggleChat() {
    const chatPanel = document.getElementById('chat-panel');
    chatPanel.classList.toggle('hidden');
}

function endCall() {
    // Stop local stream
    if (localStream) {
        localStream.getTracks().forEach(track => track.stop());
        localStream = null;
    }
    
    // Close peer connection
    if (peerConnection) {
        peerConnection.close();
        peerConnection = null;
    }
    
    // Leave room
    if (socket && currentRoom) {
        socket.emit('leave_room', {
            room_code: currentRoom.room_code,
            user_id: currentUser.id
        });
    }
    
    // Stop call timer
    if (callTimer) {
        clearInterval(callTimer);
        callTimer = null;
    }
    
    // Hide call interface
    document.getElementById('call-interface').classList.add('hidden');
    
    currentRoom = null;
    showNotification('Call ended', 'warning');
}

function startCallTimer() {
    callStartTime = Date.now();
    callTimer = setInterval(() => {
        const elapsed = Date.now() - callStartTime;
        const minutes = Math.floor(elapsed / 60000);
        const seconds = Math.floor((elapsed % 60000) / 1000);
        document.getElementById('call-duration').textContent = 
            `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
    }, 1000);
}

function updateParticipantCount(count) {
    document.getElementById('call-participants').textContent = `${count} participants`;
}

// Chat functions
function sendMessage() {
    const input = document.getElementById('chat-input');
    const message = input.value.trim();
    
    if (message && socket && currentRoom) {
        socket.emit('send_message', {
            room_code: currentRoom.room_code,
            message: message,
            user_id: currentUser.id
        });
        input.value = '';
    }
}

function displayChatMessage(data) {
    const messagesContainer = document.getElementById('chat-messages');
    const messageElement = document.createElement('div');
    messageElement.className = 'chat-message';
    messageElement.innerHTML = `
        <div class="message-sender">${data.user_name}</div>
        <div class="message-text">${data.message}</div>
        <div class="message-time">${new Date(data.timestamp).toLocaleTimeString()}</div>
    `;
    messagesContainer.appendChild(messageElement);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

// Chat input handler
document.getElementById('chat-input').addEventListener('keypress', function(e) {
    if (e.key === 'Enter') {
        sendMessage();
    }
});

// Modal functions
function showModal(modalId) {
    document.getElementById(modalId).classList.add('show');
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.remove('show');
}

// User menu functions
function toggleUserMenu() {
    const menu = document.getElementById('user-menu');
    menu.classList.toggle('show');
}

function showProfile() {
    // TODO: Implement profile modal
    showNotification('Profile feature coming soon', 'info');
}

function showSettings() {
    // TODO: Implement settings modal
    showNotification('Settings feature coming soon', 'info');
}

// Notification system
function showNotification(message, type = 'info') {
    const container = document.getElementById('notification-container');
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.innerHTML = `
        <div>${message}</div>
        <button onclick="this.parentElement.remove()" style="float: right; background: none; border: none; font-size: 1.2rem; cursor: pointer;">&times;</button>
    `;
    
    container.appendChild(notification);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        if (notification.parentElement) {
            notification.remove();
        }
    }, 5000);
}

// Close modals when clicking outside
document.addEventListener('click', function(e) {
    if (e.target.classList.contains('modal')) {
        e.target.classList.remove('show');
    }
    
    // Close user menu when clicking outside
    if (!e.target.closest('.user-dropdown')) {
        document.getElementById('user-menu').classList.remove('show');
    }
});

// Handle URL routing for direct room joins
window.addEventListener('load', function() {
    const path = window.location.pathname;
    const joinMatch = path.match(/^\/join\/([A-Z0-9]{8})$/);
    
    if (joinMatch) {
        const roomCode = joinMatch[1];
        // Wait for authentication, then join room
        setTimeout(() => {
            if (currentUser) {
                joinRoom(roomCode);
            } else {
                // Store room code for after login
                sessionStorage.setItem('pendingRoomJoin', roomCode);
            }
        }, 1000);
    }
    
    // Check for pending room join after login
    const pendingRoomJoin = sessionStorage.getItem('pendingRoomJoin');
    if (pendingRoomJoin && currentUser) {
        sessionStorage.removeItem('pendingRoomJoin');
        joinRoom(pendingRoomJoin);
    }
});

