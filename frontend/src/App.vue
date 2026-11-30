<template>
  <div class="container">
    <header class="app-header">
      <h1>Portal ART Ticketing</h1>
      <div v-if="currentUser">
        <span>Halo, {{ currentUser.fullname }} ({{ currentUser.role }})</span>
        <button @click="logout" class="btn-sm btn-danger ml-2">Logout</button>
      </div>
    </header>

    <!-- HALAMAN LOGIN / REGISTER -->
    <div v-if="currentView === 'login'" class="card auth-card">
      <h2>Login</h2>
      <form @submit.prevent="handleLogin">
        <input v-model="loginForm.username" placeholder="Username" required />
        <input v-model="loginForm.password" type="password" placeholder="Password" required />
        <button type="submit" class="btn-primary">Masuk</button>
        <p class="text-center mt-2">Belum punya akun? <a href="#" @click.prevent="currentView = 'register'">Daftar di sini</a></p>
      </form>
    </div>

    <div v-else-if="currentView === 'register'" class="card auth-card">
      <h2>Daftar Akun Baru</h2>
      <form @submit.prevent="handleRegister">
        <input v-model="registerForm.fullname" placeholder="Nama Lengkap" required />
        <select v-model="registerForm.division" required>
          <option value="" disabled>Pilih Divisi...</option>
          <option value="LPS">LPS</option>
          <option value="Produksi">Produksi</option>
        </select>
        <input v-model="registerForm.username" placeholder="Username" required />
        <input v-model="registerForm.password" type="password" placeholder="Password" required />
        <button type="submit" class="btn-primary mt-2">Daftar</button>
        <p class="text-center mt-2">Sudah punya akun? <a href="#" @click.prevent="currentView = 'login'">Login</a></p>
      </form>
    </div>

    <!-- DASHBOARD -->
    <div v-else-if="currentView === 'dashboard'">
      <!-- Form Buat Tiket (Khusus User) -->
      <div v-if="currentUser.role === 'user'" class="card">
        <h2>Buat Tiket Baru</h2>
        <!-- Informasi Antrean Dinamis -->
        <div class="alert-info mt-1 mb-2">
          💡 <strong>Info Antrean:</strong> Saat ini terdapat <strong>{{ activePagination.total }} tiket aktif</strong>. Jika Anda mengirim tiket sekarang, tiket Anda akan berada di <strong>Urutan Antrean ke-{{ activePagination.total + 1 }}</strong>.
        </div>
        
        <form @submit.prevent="createTicket">
          <input v-model="ticketForm.title" placeholder="Judul Masalah" required />
          <textarea v-model="ticketForm.description" placeholder="Deskripsi Detail" required></textarea>
          <div class="form-group row">
            <div class="col">
              <label>Prioritas:</label>
              <select v-model="ticketForm.priority" required>
                <option value="Normal">Normal</option>
                <option value="Urgent">Urgent</option>
              </select>
            </div>
            <div class="col">
              <label>Lampiran (Opsional):</label>
              <!-- Menambahkan ref agar file bisa direset -->
              <input type="file" ref="fileInputRef" @change="handleFileUpload" accept=".jpg,.jpeg,.png,.mp4,.xlsx,.pdf" />
            </div>
          </div>
          <button type="submit" class="btn-primary mt-2">Kirim Tiket</button>
        </form>
      </div>

      <!-- Tab Navigasi -->
      <div class="tabs mb-2">
        <button :class="['tab-btn', activeTab === 'active' ? 'active' : '']" @click="switchTab('active')">Antrean Aktif</button>
        <button :class="['tab-btn', activeTab === 'history' ? 'active' : '']" @click="switchTab('history')">Riwayat (Selesai)</button>
      </div>

      <!-- TIKET AKTIF (Semua User) -->
      <div v-if="activeTab === 'active'" class="card">
        <h2>Semua Antrean Tiket Aktif</h2>
        <table>
          <thead>
            <tr>
              <th>No. Antrean</th><th>Nama</th><th>Divisi</th><th>Judul</th><th>Prioritas</th><th>Status</th><th>Aksi</th>
            </tr>
          </thead>
          <tbody>
            <!-- Menggunakan v-for dengan (t, index) untuk menghitung baris secara dinamis -->
            <tr v-for="(t, index) in activeTickets" :key="t.id">
              <!-- Rumus perhitungan nomor urut tabel yang dinamis (bukan ID) -->
              <td><strong>{{ (activePagination.page - 1) * activePagination.limit + index + 1 }}</strong></td>
              <td>{{ t.user_fullname }}</td>
              <td>{{ t.user_division }}</td>
              <td>
                <div class="title-main">{{ t.title }}</div>
                <div class="title-date">{{ formatDate(t.created_at) }}</div>
              </td>
              <td><span :class="['badge', t.priority === 'Urgent' ? 'bg-red' : 'bg-blue']">{{ t.priority }}</span></td>
              <td><span :class="['badge', (t.status || 'Open').toLowerCase().replace(' ', '-')]">{{ t.status || 'Open' }}</span></td>
              <td><button @click="openTicketDetail(t)" class="btn-sm btn-info">Buka / Chat</button></td>
            </tr>
          </tbody>
        </table>
        <!-- Pagination -->
        <div class="pagination mt-2">
          <button :disabled="activePagination.page <= 1" @click="changeActivePage(activePagination.page - 1)" class="btn-sm">Prev</button>
          <span class="page-info">Halaman {{ activePagination.page }} dari {{ Math.ceil(activePagination.total / activePagination.limit) || 1 }}</span>
          <button :disabled="activePagination.page >= Math.ceil(activePagination.total / activePagination.limit)" @click="changeActivePage(activePagination.page + 1)" class="btn-sm">Next</button>
        </div>
      </div>

      <!-- RIWAYAT TIKET (CLOSED) -->
      <div v-if="activeTab === 'history'" class="card">
        <div class="history-header">
          <h2>Semua Riwayat Tiket Selesai</h2>
          <!-- Report Filter (Khusus Admin) -->
          <div v-if="currentUser.role === 'admin'" class="report-box">
            <strong>Tarik Laporan CSV:</strong>
            <input type="date" v-model="reportForm.startDate" class="date-input" /> - 
            <input type="date" v-model="reportForm.endDate" class="date-input" />
            <button @click="downloadReport" class="btn-sm btn-success ml-2">Unduh</button>
          </div>
        </div>
        <table>
          <thead>
            <tr>
              <th>No. Urut</th><th>Nama</th><th>Divisi</th><th>Judul</th><th>Prioritas</th><th>Status</th><th>Aksi</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(t, index) in historyTickets" :key="t.id">
              <td><strong>{{ (historyPagination.page - 1) * historyPagination.limit + index + 1 }}</strong></td>
              <td>{{ t.user_fullname }}</td>
              <td>{{ t.user_division }}</td>
              <td>
                <div class="title-main">{{ t.title }}</div>
                <div class="title-date">{{ formatDate(t.created_at) }}</div>
              </td>
              <td><span :class="['badge', t.priority === 'Urgent' ? 'bg-red' : 'bg-blue']">{{ t.priority }}</span></td>
              <td><span class="badge bg-green">{{ t.status }}</span></td>
              <td><button @click="openTicketDetail(t)" class="btn-sm btn-info">Lihat Detail</button></td>
            </tr>
          </tbody>
        </table>
        <!-- Pagination -->
        <div class="pagination mt-2">
          <button :disabled="historyPagination.page <= 1" @click="changeHistoryPage(historyPagination.page - 1)" class="btn-sm">Prev</button>
          <span class="page-info">Halaman {{ historyPagination.page }} dari {{ Math.ceil(historyPagination.total / historyPagination.limit) || 1 }}</span>
          <button :disabled="historyPagination.page >= Math.ceil(historyPagination.total / historyPagination.limit)" @click="changeHistoryPage(historyPagination.page + 1)" class="btn-sm">Next</button>
        </div>
      </div>
    </div>

    <!-- HALAMAN DETAIL TIKET & CHAT -->
    <div v-else-if="currentView === 'ticket_detail' && selectedTicket" class="card">
      <button @click="currentView = 'dashboard'" class="btn-back mb-2">⬅ Kembali ke Daftar Tiket</button>
      
      <div class="ticket-info">
        <!-- Menyembunyikan ID tiket di judul agar tidak membingungkan user -->
        <h2>Judul: {{ selectedTicket.title }}</h2>
        <p><strong>Pembuat:</strong> {{ selectedTicket.user_fullname }} ({{ selectedTicket.user_division }})</p>
        <p><strong>Deskripsi:</strong> {{ selectedTicket.description }}</p>
        
        <div v-if="selectedTicket.attachment_url" class="attachment-section mt-2">
          <strong>Lampiran Tiket:</strong>
          <div class="attachment-box mt-1">
            <span class="file-name">📄 {{ getFileName(selectedTicket.attachment_url) }}</span>
            <a :href="'http://192.168.1.80:8001' + selectedTicket.attachment_url" target="_blank" download class="btn-download">⬇ Download</a>
          </div>
        </div>
        
        <div v-if="currentUser.role === 'admin' && selectedTicket.status !== 'Closed'" class="admin-actions mt-2">
          <label>Ubah Status: </label>
          <select @change="updateStatus(selectedTicket.id, $event.target.value)" :value="selectedTicket.status || 'Open'">
            <option value="Open">Open</option>
            <option value="In Progress">In Progress</option>
            <option value="Closed">Closed</option>
          </select>
        </div>
      </div>

      <hr />
      
      <!-- RUANG CHAT -->
      <div class="chat-room">
        <h3>Ruang Diskusi</h3>
        <div class="chat-messages" id="chatContainer">
          <div v-for="c in comments" :key="c.id" :class="['chat-bubble', c.user_id === currentUser.id ? 'my-chat' : 'other-chat']">
            <div class="chat-header"><strong>{{ c.fullname }}</strong></div>
            
            <div v-if="c.attachment_url" class="chat-attachment-box">
              <img v-if="isImage(c.attachment_url)" :src="'http://192.168.1.80:8001' + c.attachment_url" class="chat-image" />
              <video v-else-if="isVideo(c.attachment_url)" :src="'http://192.168.1.80:8001' + c.attachment_url" controls class="chat-video"></video>
              <a v-else :href="'http://192.168.1.80:8001' + c.attachment_url" target="_blank" class="chat-file-link">
                📄 {{ getFileName(c.attachment_url) }}
              </a>
            </div>

            <p v-if="c.message" class="chat-text">{{ c.message }}</p>
            
            <div class="chat-footer">
              <small class="chat-time">{{ formatTime(c.created_at) }}</small>
              <span v-if="c.user_id === currentUser.id" :class="['read-receipt', c.is_read ? 'read-blue' : 'read-gray']">
                ✓✓
              </span>
            </div>
          </div>
        </div>
        
        <div v-if="selectedTicket.status !== 'Closed'" class="chat-input-wrapper mt-2">
          <div v-if="chatFile" class="file-preview">
            <span>📎 {{ chatFile.name }}</span>
            <button @click="chatFile = null" class="btn-remove-file">✖</button>
          </div>
          <form @submit.prevent="sendComment" class="chat-input">
            <label class="btn-attach" title="Lampirkan File">
              📎
              <input type="file" @change="handleChatFileUpload" accept=".jpg,.jpeg,.png,.mp4,.xlsx,.pdf" style="display:none;" />
            </label>
            <input v-model="newComment" placeholder="Ketik pesan..." :required="!chatFile" />
            <button type="submit" class="btn-primary" style="width: auto;">Kirim</button>
          </form>
        </div>
        <div v-else class="text-center mt-2" style="color:red; font-weight:bold;">
          Tiket ini sudah ditutup. Diskusi diakhiri.
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import axios from 'axios'

const HOST = window.location.hostname; // Otomatis membaca IP/localhost yang sedang dipakai
const API = `http://${HOST}:8001/api`;

// States
const currentView = ref('login')
const activeTab = ref('active')
const currentUser = ref(null)

const activeTickets = ref([])
const activePagination = ref({ page: 1, limit: 10, total: 0 })

const historyTickets = ref([])
const historyPagination = ref({ page: 1, limit: 10, total: 0 })

const selectedTicket = ref(null)
const comments = ref([])

// Forms
const loginForm = ref({ username: '', password: '' })
const registerForm = ref({ fullname: '', division: '', username: '', password: '' })
const ticketForm = ref({ title: '', description: '', priority: 'Normal', file: null })
const reportForm = ref({ startDate: '', endDate: '' })
const newComment = ref('')
const chatFile = ref(null)
const fileInputRef = ref(null) // Digunakan untuk mereset file di form HTML

// --- WEBSOCKETS (REAL-TIME) ---
let ws = null;
const connectWebSocket = () => {
  const WS_URL = `ws://${HOST}:8001/ws`; // URL Websocket otomatis
  ws = new WebSocket(WS_URL);

  ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    if (data.type === 'refresh_tickets') {
      if (currentView.value === 'dashboard') {
        if (activeTab.value === 'active') loadDashboard(activePagination.value.page);
        else if (activeTab.value === 'history') loadHistory(historyPagination.value.page);
      }
    } 
    else if (data.type === 'refresh_comments') {
      if (currentView.value === 'ticket_detail' && selectedTicket.value && selectedTicket.value.id === data.ticket_id) {
        loadComments(data.ticket_id);
        markCommentsAsRead(data.ticket_id);
      }
    }
  };

  ws.onclose = () => setTimeout(connectWebSocket, 3000);
};

// --- HELPER FORMATTING ---
const formatDate = (isoString) => {
  if (!isoString) return '';
  const date = new Date(isoString);
  const d = date.getDate();
  const months = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];
  const m = months[date.getMonth()];
  const y = date.getFullYear();
  const hh = String(date.getHours()).padStart(2, '0');
  const mm = String(date.getMinutes()).padStart(2, '0');
  return `${d} ${m} ${y}, ${hh}.${mm}`;
}

const formatTime = (isoString) => {
  if (!isoString) return '';
  const date = new Date(isoString);
  return `${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`;
}

const getFileName = (url) => {
  if (!url) return '';
  return url.split('/').pop();
}

const isImage = (url) => /\.(jpg|jpeg|png|gif)$/i.test(url)
const isVideo = (url) => /\.(mp4|webm|ogg)$/i.test(url)

const scrollToBottom = () => {
  nextTick(() => {
    const chatContainer = document.getElementById("chatContainer");
    if (chatContainer) chatContainer.scrollTop = chatContainer.scrollHeight;
  });
}

// --- AUTHENTICATION ---
const handleRegister = async () => {
  try {
    await axios.post(`${API}/register`, registerForm.value)
    alert('Registrasi berhasil! Silakan login.')
    currentView.value = 'login'
    registerForm.value = { fullname: '', division: '', username: '', password: '' }
  } catch (e) { alert(e.response?.data?.detail || 'Error registrasi') }
}

const handleLogin = async () => {
  try {
    const res = await axios.post(`${API}/login`, loginForm.value)
    currentUser.value = res.data
    localStorage.setItem('user', JSON.stringify(res.data))
    loginForm.value = { username: '', password: '' }
    loadDashboard(1)
  } catch (e) { alert('Username atau Password salah') }
}

const logout = () => {
  currentUser.value = null
  localStorage.removeItem('user')
  currentView.value = 'login'
}

// --- DASHBOARD & TICKETS ---
const switchTab = (tab) => {
  activeTab.value = tab
  if (tab === 'active') loadDashboard(1)
  else if (tab === 'history') loadHistory(1)
}

const loadDashboard = async (page = 1) => {
  currentView.value = 'dashboard'
  activeTab.value = 'active'
  try {
    const url = `${API}/tickets?page=${page}&limit=10`
    const res = await axios.get(url)
    activeTickets.value = res.data.data
    // Update data pagination dan total untuk keperluan alert box
    activePagination.value = { page: res.data.page, limit: res.data.limit, total: res.data.total }
  } catch (e) { console.error(e) }
}

const loadHistory = async (page = 1) => {
  try {
    const url = `${API}/tickets/history?page=${page}&limit=10`
    const res = await axios.get(url)
    historyTickets.value = res.data.data
    historyPagination.value = { page: res.data.page, limit: res.data.limit, total: res.data.total }
  } catch (e) { console.error(e) }
}

const changeActivePage = (newPage) => {
  const maxPage = Math.ceil(activePagination.value.total / activePagination.value.limit)
  if (newPage > 0 && newPage <= maxPage) loadDashboard(newPage)
}

const changeHistoryPage = (newPage) => {
  const maxPage = Math.ceil(historyPagination.value.total / historyPagination.value.limit)
  if (newPage > 0 && newPage <= maxPage) loadHistory(newPage)
}

const downloadReport = () => {
  if (!reportForm.value.startDate || !reportForm.value.endDate) return alert("Pilih tanggal awal dan akhir.")
  window.open(`${API}/reports/tickets?start_date=${reportForm.value.startDate}&end_date=${reportForm.value.endDate}`, '_blank')
}

const handleFileUpload = (e) => { ticketForm.value.file = e.target.files[0] }
const handleChatFileUpload = (e) => { chatFile.value = e.target.files[0] }

const createTicket = async () => {
  const formData = new FormData()
  formData.append('title', ticketForm.value.title)
  formData.append('description', ticketForm.value.description)
  formData.append('priority', ticketForm.value.priority)
  formData.append('user_id', currentUser.value.id)
  if (ticketForm.value.file) formData.append('file', ticketForm.value.file)

  try {
    await axios.post(`${API}/tickets`, formData, { headers: { 'Content-Type': 'multipart/form-data' }})
    alert('Tiket berhasil dibuat')
    
    ticketForm.value = { title: '', description: '', priority: 'Normal', file: null }
    if (fileInputRef.value) fileInputRef.value.value = '' // Reset tulisan nama file di HTML
    
    loadDashboard(1)
  } catch (e) { console.error(e) }
}

const updateStatus = async (id, status) => {
  const formData = new FormData()
  formData.append('status', status)
  try {
    await axios.put(`${API}/tickets/${id}/status`, formData)
    selectedTicket.value.status = status
    if (status === 'Closed') {
      alert("Tiket telah ditutup.")
      loadDashboard(activePagination.value.page)
    }
  } catch (e) { console.error(e) }
}

// --- CHAT DISKUSI ---
const markCommentsAsRead = async (ticketId) => {
  const formData = new FormData()
  formData.append('user_id', currentUser.value.id)
  try {
    await axios.put(`${API}/tickets/${ticketId}/comments/read`, formData)
  } catch (e) { console.error(e) }
}

const openTicketDetail = async (ticket) => {
  selectedTicket.value = ticket
  currentView.value = 'ticket_detail'
  await loadComments(ticket.id)
  await markCommentsAsRead(ticket.id)
}

const loadComments = async (ticketId) => {
  try {
    const res = await axios.get(`${API}/tickets/${ticketId}/comments`)
    comments.value = res.data
    scrollToBottom()
  } catch (e) { console.error(e) }
}

const sendComment = async () => {
  const formData = new FormData()
  formData.append('user_id', currentUser.value.id)
  formData.append('message', newComment.value)
  if (chatFile.value) formData.append('file', chatFile.value)

  try {
    await axios.post(`${API}/tickets/${selectedTicket.value.id}/comments`, formData, { headers: { 'Content-Type': 'multipart/form-data' }})
    newComment.value = ''
    chatFile.value = null
    loadComments(selectedTicket.value.id)
  } catch (e) { console.error(e) }
}

onMounted(() => {
  const savedUser = localStorage.getItem('user')
  if (savedUser) {
    currentUser.value = JSON.parse(savedUser)
    loadDashboard(1)
  }
  connectWebSocket()
})
</script>

<style>
body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f0f2f5; margin: 0; padding: 20px; }
.container { max-width: 1000px; margin: auto; }
.app-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.card { background: white; padding: 20px; margin-bottom: 20px; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
.auth-card { max-width: 400px; margin: 50px auto; }
.form-group { display: flex; gap: 15px; }
.col { flex: 1; }
input, textarea, select { width: 100%; padding: 10px; margin: 8px 0; border: 1px solid #ccc; border-radius: 5px; box-sizing: border-box; }
.date-input { width: auto; display: inline-block; }
button { padding: 10px 15px; border: none; border-radius: 5px; cursor: pointer; font-weight: bold; }
button:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-primary { background: #0866ff; color: white; width: 100%; }
.btn-danger { background: #dc3545; color: white; }
.btn-info { background: #17a2b8; color: white; }
.btn-success { background: #28a745; color: white; }
.btn-sm { padding: 6px 12px; font-size: 14px; width: auto; }
.mt-2 { margin-top: 15px; }
.mb-2 { margin-bottom: 15px; }
.ml-2 { margin-left: 10px; }
.text-center { text-align: center; }

.alert-info { background: #e7f3fe; border-left: 4px solid #0866ff; padding: 10px 15px; border-radius: 4px; font-size: 13.5px; color: #004085; }

.tabs { display: flex; gap: 10px; }
.tab-btn { background: #e4e6eb; color: black; border-radius: 20px; padding: 8px 20px; }
.tab-btn.active { background: #0866ff; color: white; }

.history-header { display: flex; justify-content: space-between; align-items: center; }
.report-box { background: #f8f9fa; padding: 10px; border-radius: 5px; border: 1px solid #ddd; }

table { width: 100%; border-collapse: collapse; margin-top: 15px; }
th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
.title-main { font-weight: 400; font-size: 15px; color: #212529; }
.title-date { font-size: 13px; color: #6c757d; margin-top: 4px; }
.badge { padding: 5px 10px; border-radius: 12px; color: white; font-size: 12px; font-weight: bold; display: inline-block; }
.open { background: #dc3545; }
.in-progress { background: #ffc107; color: black; }
.bg-red { background: #dc3545; }
.bg-blue { background: #007bff; }
.bg-green { background: #28a745; }

.pagination { display: flex; justify-content: center; align-items: center; gap: 15px; }
.page-info { font-weight: bold; }

.ticket-info { background: #f8f9fa; padding: 15px; border-left: 4px solid #0866ff; border-radius: 4px; }

/* UI UX Detail Tiket & Chat */
.btn-back { background: #f8f9fa; color: #333; border: 1px solid #ccc; font-size: 14px; display: inline-flex; align-items: center; gap: 5px; transition: 0.2s; }
.btn-back:hover { background: #e2e6ea; }

.attachment-box { display: inline-flex; align-items: center; gap: 15px; background: #fff; border: 1px solid #ced4da; padding: 10px 15px; border-radius: 8px; }
.file-name { font-family: monospace; color: #495057; font-size: 14px; }
.btn-download { background: #17a2b8; color: white; padding: 6px 15px; text-decoration: none; border-radius: 4px; font-size: 13px; font-weight: bold; }

.chat-room { background: #e5ddd5; border: 1px solid #ddd; border-radius: 8px; padding: 15px; }
.chat-messages { max-height: 400px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px; margin-bottom: 15px; padding-right: 5px; }
.chat-bubble { max-width: 70%; padding: 8px 12px; border-radius: 8px; position: relative; box-shadow: 0 1px 1px rgba(0,0,0,0.1); }
.my-chat { background: #dcf8c6; align-self: flex-end; border-top-right-radius: 0; }
.other-chat { background: #ffffff; align-self: flex-start; border-top-left-radius: 0; }
.chat-header { font-size: 12px; color: #075e54; margin-bottom: 4px; }
.chat-text { margin: 5px 0 0 0; font-size: 14px; word-wrap: break-word; }

/* Lampiran Chat */
.chat-attachment-box { margin-top: 5px; margin-bottom: 5px; }
.chat-image { max-width: 100%; border-radius: 6px; cursor: pointer; }
.chat-video { max-width: 100%; border-radius: 6px; }
.chat-file-link { display: inline-block; background: rgba(0,0,0,0.05); padding: 8px; border-radius: 5px; text-decoration: none; color: #0056b3; font-size: 13px; font-weight: bold; }

/* Centang WhatsApp */
.chat-footer { display: flex; justify-content: flex-end; align-items: center; gap: 5px; margin-top: 4px; }
.chat-time { font-size: 11px; color: #999; }
.read-receipt { font-size: 14px; letter-spacing: -3px; margin-right: 3px; font-weight: bold; }
.read-gray { color: #999; }
.read-blue { color: #34b7f1; }

/* Input Chat dengan File */
.chat-input-wrapper { background: white; padding: 10px; border-radius: 8px; }
.file-preview { background: #f1f0f0; padding: 8px 12px; border-radius: 6px; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; font-size: 13px; font-weight: bold; }
.btn-remove-file { background: #dc3545; color: white; padding: 4px 8px; border-radius: 4px; border: none; cursor: pointer; }
.chat-input { display: flex; gap: 10px; align-items: center; }
.chat-input input { margin: 0; flex: 1; border-radius: 20px; padding: 10px 15px; }
.btn-attach { font-size: 20px; cursor: pointer; padding: 5px 10px; border-radius: 50%; background: #f0f2f5; transition: 0.2s; }
.btn-attach:hover { background: #e4e6eb; }
</style>