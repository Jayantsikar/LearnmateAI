import React, { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, ChevronDown, ChevronUp, Loader2, Mic, MicOff, Send, ShieldAlert } from 'lucide-react';
import { MobileShell } from '../components/layout/MobileShell';
import { AudioPlayButton } from '../components/audio/AudioPlayButton';
import { useVoiceRecorder } from '../hooks/useVoiceRecorder';
import { useStudent } from '../contexts/StudentContext';
import { apiClient } from '../services/apiClient';
import type { CitationItem, TutorHistoryItem } from '../types/api';

export function TutorChatPage() {
  const { chapterId } = useParams<{ chapterId: string }>();
  const { student } = useStudent();

  const [messages, setMessages] = useState<TutorHistoryItem[]>([]);
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [expandedCitations, setExpandedCitations] = useState<Record<string, boolean>>({});
  const [error, setError] = useState('');

  useEffect(() => {
    if (!student || !chapterId) return;
    apiClient
      .getTutorHistory(student.student_id, chapterId)
      .then(setMessages)
      .catch(() => {});
  }, [student, chapterId]);

  const toggleCitation = (key: string) => {
    setExpandedCitations((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const handleVoiceRecorded = async (audioBlob: Blob) => {
    if (!student || !chapterId) return;
    setLoading(true);
    setError('');
    try {
      const formData = new FormData();
      formData.append('audio', audioBlob, 'question.webm');
      formData.append('student_id', student.student_id);
      formData.append('chapter_id', chapterId);
      formData.append('reading_level', student.reading_level);
      formData.append('include_tts', 'true');

      const res = await apiClient.askTutorVoice(formData);
      setMessages((prev) => [
        ...prev,
        {
          id: `voice-s-${Date.now()}`,
          role: 'student',
          message_text: res.transcript,
          citations: [],
          answered: true,
          created_at: new Date().toISOString(),
        },
        {
          id: `voice-t-${Date.now()}`,
          role: 'tutor',
          message_text: res.tutor_response.answer_hi,
          citations: res.tutor_response.citations,
          answered: res.tutor_response.answered,
          created_at: new Date().toISOString(),
        },
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'आवाज़ समझने में त्रुटि हुई');
    } finally {
      setLoading(false);
    }
  };

  const { recording, error: micError, start: startMic, stop: stopMic } = useVoiceRecorder(
    handleVoiceRecorded
  );

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim() || !student || !chapterId) return;

    const qText = question.trim();
    setQuestion('');
    setError('');

    const optimisticStudentMsg: TutorHistoryItem = {
      id: `local-${Date.now()}`,
      role: 'student',
      message_text: qText,
      citations: [],
      answered: true,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticStudentMsg]);
    setLoading(true);

    try {
      const res = await apiClient.askTutor({
        student_id: student.student_id,
        chapter_id: chapterId,
        question: qText,
        reading_level: student.reading_level,
      });
      setMessages((prev) => [
        ...prev,
        {
          id: `tutor-${Date.now()}`,
          role: 'tutor',
          message_text: res.answer_hi,
          citations: res.citations,
          answered: res.answered,
          created_at: new Date().toISOString(),
        },
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'उत्तर प्राप्त करने में त्रुटि');
    } finally {
      setLoading(false);
    }
  };

  return (
    <MobileShell title="AI ट्यूटर (अध्याय आधारित)">
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <Link
            to={`/chapters/${chapterId}/read`}
            className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-700"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> पाठ पर वापस जाएँ
          </Link>
          <span className="text-[11px] bg-emerald-50 text-emerald-700 px-2 py-0.5 rounded-full font-medium">
            केवल अध्याय से उत्तर
          </span>
        </div>

        <div className="space-y-3 pb-24">
          {messages.length === 0 && (
            <div className="bg-white border border-slate-200 rounded-2xl p-4 space-y-2 text-center">
              <p className="text-sm font-semibold text-slate-800">
                इस अध्याय से जुड़ा कोई भी प्रश्न पूछें
              </p>
              <p className="text-xs text-slate-500">
                उदाहरण: &quot;प्रकाश संश्लेषण (photosynthesis) क्या है?&quot; या &quot;रंध्र (stomata) का क्या काम है?&quot;
              </p>
            </div>
          )}

          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex ${msg.role === 'student' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-[88%] rounded-2xl p-3.5 text-sm space-y-2 ${
                  msg.role === 'student'
                    ? 'bg-indigo-600 text-white'
                    : msg.answered
                    ? 'bg-white border border-slate-200 text-slate-800'
                    : 'bg-amber-50 border border-amber-200 text-amber-900'
                }`}
              >
                {!msg.answered && msg.role === 'tutor' && (
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-amber-800">
                    <ShieldAlert className="w-4 h-4" />
                    <span>अध्याय में जानकारी नहीं मिली</span>
                  </div>
                )}

                <p className="whitespace-pre-line leading-relaxed">{msg.message_text}</p>

                {msg.role === 'tutor' && (
                  <AudioPlayButton textHi={msg.message_text} label="सुनें" />
                )}

                {msg.citations && msg.citations.length > 0 && (
                  <div className="pt-2 border-t border-slate-100 space-y-1.5">
                    <p className="text-[11px] font-semibold text-slate-500">स्रोत (Citations):</p>
                    {msg.citations.map((cit: CitationItem, idx: number) => {
                      const key = `${msg.id}-${idx}`;
                      const isOpen = !!expandedCitations[key];
                      return (
                        <div key={key} className="bg-slate-50 border border-slate-200 rounded-xl p-2">
                          <button
                            type="button"
                            onClick={() => toggleCitation(key)}
                            className="w-full flex items-center justify-between text-xs font-semibold text-indigo-700"
                          >
                            <span>
                              पृष्ठ {cit.page_number} • {cit.section_heading}
                            </span>
                            {isOpen ? (
                              <ChevronUp className="w-3.5 h-3.5" />
                            ) : (
                              <ChevronDown className="w-3.5 h-3.5" />
                            )}
                          </button>
                          {isOpen && (
                            <p className="mt-1.5 text-xs text-slate-600 italic leading-relaxed">
                              &ldquo;{cit.passage}&rdquo;
                            </p>
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="flex items-center gap-2 text-xs text-slate-500 bg-white border border-slate-200 rounded-2xl p-3 w-fit">
              <Loader2 className="w-4 h-4 animate-spin text-indigo-600" />
              <span>अध्याय में उत्तर खोज रहे हैं...</span>
            </div>
          )}

          {(error || micError) && (
            <div className="bg-red-50 border border-red-200 text-red-700 rounded-xl p-3 text-xs">
              {error || micError}
            </div>
          )}
        </div>

        <form
          onSubmit={handleSend}
          className="fixed bottom-14 left-1/2 -translate-x-1/2 w-full max-w-md bg-white border-t border-slate-200 px-3 py-2.5 flex gap-2 z-10"
        >
          <button
            type="button"
            onClick={recording ? stopMic : startMic}
            disabled={loading}
            title="बोलकर पूछें (Voice)"
            className={`px-3 py-2 rounded-xl font-semibold flex items-center justify-center transition ${
              recording
                ? 'bg-rose-600 text-white animate-pulse'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            }`}
          >
            {recording ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
          </button>
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="अपना प्रश्न हिंदी या अंग्रेज़ी में लिखें..."
            className="flex-1 px-3.5 py-2 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
          <button
            type="submit"
            disabled={loading || !question.trim()}
            className="px-4 py-2 rounded-xl bg-indigo-600 text-white font-semibold disabled:opacity-50 flex items-center justify-center"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </MobileShell>
  );
}
