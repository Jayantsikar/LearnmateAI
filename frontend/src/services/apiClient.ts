import type {
  ChapterStatusResponse,
  ChapterSummaryItem,
  ChapterUploadResponse,
  QuizGenerateResponse,
  QuizSubmitResponse,
  ReadingLevel,
  ReteachResponse,
  SimplifiedContentResponse,
  StudentProgressResponse,
  StudentSession,
  TutorAskResponse,
  TutorHistoryItem,
} from '../types/api';

export const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) message = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail);
    } catch {
      // ignore json parse error
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

export const apiClient = {
  async createStudentSession(payload: {
    display_name: string;
    grade: 9 | 10;
    reading_level: ReadingLevel;
  }): Promise<StudentSession> {
    const res = await fetch(`${API_BASE}/api/students/session`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return handleResponse<StudentSession>(res);
  },

  async updatePreferences(studentId: string, readingLevel: ReadingLevel): Promise<StudentSession> {
    const res = await fetch(`${API_BASE}/api/students/${studentId}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ reading_level: readingLevel }),
    });
    return handleResponse<StudentSession>(res);
  },

  async listChapters(): Promise<ChapterSummaryItem[]> {
    const res = await fetch(`${API_BASE}/api/chapters`);
    return handleResponse<ChapterSummaryItem[]>(res);
  },

  async uploadChapter(formData: FormData): Promise<ChapterUploadResponse> {
    const res = await fetch(`${API_BASE}/api/chapters/upload`, {
      method: 'POST',
      body: formData,
    });
    return handleResponse<ChapterUploadResponse>(res);
  },

  async getProcessingStatus(chapterId: string): Promise<ChapterStatusResponse> {
    const res = await fetch(`${API_BASE}/api/chapters/${chapterId}/processing-status`);
    return handleResponse<ChapterStatusResponse>(res);
  },

  async getSimplifiedContent(chapterId: string, level: ReadingLevel): Promise<SimplifiedContentResponse> {
    const res = await fetch(`${API_BASE}/api/chapters/${chapterId}/simplified-content?level=${level}`);
    return handleResponse<SimplifiedContentResponse>(res);
  },

  async askTutor(payload: {
    student_id: string;
    chapter_id: string;
    question: string;
    reading_level: ReadingLevel;
  }): Promise<TutorAskResponse> {
    const res = await fetch(`${API_BASE}/api/tutor/ask`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return handleResponse<TutorAskResponse>(res);
  },

  async getTutorHistory(studentId: string, chapterId: string): Promise<TutorHistoryItem[]> {
    const res = await fetch(`${API_BASE}/api/tutor/history/${studentId}/${chapterId}`);
    return handleResponse<TutorHistoryItem[]>(res);
  },

  async generateQuiz(payload: {
    chapter_id: string;
    student_id: string;
    num_questions?: number;
  }): Promise<QuizGenerateResponse> {
    const res = await fetch(`${API_BASE}/api/quiz/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ num_questions: 5, ...payload }),
    });
    return handleResponse<QuizGenerateResponse>(res);
  },

  async submitQuiz(payload: {
    quiz_id: string;
    student_id: string;
    answers: { question_id: string; selected_index: number }[];
  }): Promise<QuizSubmitResponse> {
    const res = await fetch(`${API_BASE}/api/quiz/submit`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    return handleResponse<QuizSubmitResponse>(res);
  },

  async reteachConcept(payload: {
    student_id: string;
    chapter_id: string;
    concept_tag: string;
    target_level?: ReadingLevel;
  }): Promise<ReteachResponse> {
    const res = await fetch(`${API_BASE}/api/learning/reteach`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ target_level: 'simple', ...payload }),
    });
    return handleResponse<ReteachResponse>(res);
  },

  async getStudentProgress(studentId: string): Promise<StudentProgressResponse> {
    const res = await fetch(`${API_BASE}/api/progress/${studentId}`);
    return handleResponse<StudentProgressResponse>(res);
  },

  async generateAudio(textHi: string): Promise<{ audio_url: string; cached: boolean; provider: string }> {
    const res = await fetch(`${API_BASE}/api/audio/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text_hi: textHi }),
    });
    return handleResponse(res);
  },

  async askTutorVoice(formData: FormData): Promise<{
    transcript: string;
    tutor_response: TutorAskResponse;
    audio_url: string | null;
  }> {
    const res = await fetch(`${API_BASE}/api/tutor/voice`, {
      method: 'POST',
      body: formData,
    });
    return handleResponse(res);
  },

  async getOfflineBundle(
    chapterId: string,
    level: ReadingLevel
  ): Promise<SimplifiedContentResponse & { audio_urls: Record<string, string> }> {
    const res = await fetch(`${API_BASE}/api/chapters/${chapterId}/offline-bundle?level=${level}`);
    return handleResponse(res);
  },
};
