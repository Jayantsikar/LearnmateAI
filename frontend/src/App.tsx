import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { StudentProvider } from './contexts/StudentContext';
import { LandingPage } from './pages/LandingPage';
import { DashboardPage } from './pages/DashboardPage';
import { UploadChapterPage } from './pages/UploadChapterPage';
import { ProcessingPage } from './pages/ProcessingPage';
import { SimplifiedReaderPage } from './pages/SimplifiedReaderPage';
import { TutorChatPage } from './pages/TutorChatPage';
import { QuizPage } from './pages/QuizPage';
import { ReteachPage } from './pages/ReteachPage';
import { ProgressPage } from './pages/ProgressPage';

const queryClient = new QueryClient();

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <StudentProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<LandingPage />} />
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/upload" element={<UploadChapterPage />} />
            <Route path="/chapters/:chapterId/processing" element={<ProcessingPage />} />
            <Route path="/chapters/:chapterId/read" element={<SimplifiedReaderPage />} />
            <Route path="/chapters/:chapterId/tutor" element={<TutorChatPage />} />
            <Route path="/chapters/:chapterId/quiz" element={<QuizPage />} />
            <Route path="/chapters/:chapterId/reteach" element={<ReteachPage />} />
            <Route path="/progress" element={<ProgressPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </BrowserRouter>
      </StudentProvider>
    </QueryClientProvider>
  );
}

export default App;
