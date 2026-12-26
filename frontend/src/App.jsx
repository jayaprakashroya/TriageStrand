import { Navigate, Route, Routes } from 'react-router-dom'
import './App.css'
import { AppShell } from './components/AppShell'
import { ProtectedRoute } from './components/ProtectedRoute'
import {
    AIPage,
    AnalyticsPage,
    ConversationalTicketPage,
    CSATPage,
    DashboardPage,
    HomePage,
    IncidentsPage,
    KnowledgePage,
    KnowledgeUploadPage,
    LoginPage,
    MajorIncidentsPage,
    PostMortemPage,
    SettingsPage,
    TicketDetailsPage,
    TicketsPage,
    VoiceTicketPage,
} from './pages'

function ShellRoutes() {
  return (
    <AppShell>
      <Routes>
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="tickets" element={<TicketsPage />} />
        <Route path="tickets/:id" element={<TicketDetailsPage />} />
        <Route path="knowledge" element={<KnowledgePage />} />
        <Route path="knowledge/upload" element={<KnowledgeUploadPage />} />
        <Route path="ai" element={<AIPage />} />
        <Route path="ai/conversation" element={<ConversationalTicketPage />} />
        <Route path="ai/voice" element={<VoiceTicketPage />} />
        <Route path="incident-intelligence" element={<IncidentsPage />} />
        <Route path="major-incidents" element={<MajorIncidentsPage />} />
        <Route path="analytics" element={<AnalyticsPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="post-mortem" element={<PostMortemPage />} />
        <Route path="csat" element={<CSATPage />} />
        <Route path="*" element={<Navigate to="dashboard" replace />} />
      </Routes>
    </AppShell>
  )
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/*"
        element={
          <ProtectedRoute>
            <ShellRoutes />
          </ProtectedRoute>
        }
      />
    </Routes>
  )
}