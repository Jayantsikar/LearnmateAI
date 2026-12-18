import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, Loader2, Sparkles, XCircle } from 'lucide-react';
import { MobileShell } from '../components/layout/MobileShell';
import { useStudent } from '../contexts/StudentContext';
import { apiClient } from '../services/apiClient';
import type { QuizGenerateResponse, QuizSubmitResponse } from '../types/api';

export function QuizPage() {
  const { chapterId } = useParams<{ chapterId: string }>();
  const { student, updateReadingLevel } = useStudent();
  const navigate = useNavigate();

  const [quiz, setQuiz] = useState<QuizGenerateResponse | null>(null);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [result, setResult] = useState<QuizSubmitResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleGenerate = async () => {
    if (!chapterId || !student) return;
    setLoading(true);
    setError('');
    setResult(null);
    setAnswers({});
    try {
      const q = await apiClient.generateQuiz({
        chapter_id: chapterId,
        student_id: student.student_id,
        num_questions: 5,
      });
      setQuiz(q);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'क्विज़ बनाने में त्रुटि');
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async () => {
    if (!quiz || !student) return;
    setLoading(true);
    setError('');
    try {
      const payloadAnswers = quiz.questions.map((q) => ({
        question_id: q.question_id,
        selected_index: answers[q.question_id] ?? 0,
      }));
      const res = await apiClient.submitQuiz({
        quiz_id: quiz.quiz_id,
        student_id: student.student_id,
        answers: payloadAnswers,
      });
      setResult(res);
      updateReadingLevel(res.recommended_reading_level);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'क्विज़ जमा करने में त्रुटि');
    } finally {
      setLoading(false);
    }
  };

  return (
    <MobileShell title="अभ्यास क्विज़ (Quiz)">
      <div className="space-y-4">
        <Link
          to={`/chapters/${chapterId}/read`}
          className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-700"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> पाठ पर वापस जाएँ
        </Link>

        {!quiz && (
          <div className="bg-white border border-slate-200 rounded-2xl p-6 text-center space-y-4">
            <h2 className="text-base font-bold text-slate-900">5 प्रश्नों की अभ्यास क्विज़</h2>
            <p className="text-xs text-slate-600">
              यह क्विज़ आपके अपलोड किए गए अध्याय से बनाई जाएगी। गलत उत्तर होने पर LearnMate इसे सरल उदाहरण से दोबारा समझाएगा।
            </p>
            <button
              onClick={handleGenerate}
              disabled={loading}
              className="w-full py-3 rounded-xl bg-emerald-600 text-white font-semibold hover:bg-emerald-700 disabled:opacity-60 flex items-center justify-center gap-2"
            >
              {loading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" /> प्रश्न तैयार हो रहे हैं...
                </>
              ) : (
                'क्विज़ शुरू करें (Start Quiz)'
              )}
            </button>
          </div>
        )}

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 rounded-xl p-3 text-xs">
            {error}
          </div>
        )}

        {quiz && !result && (
          <div className="space-y-4">
            {quiz.questions.map((q, idx) => (
              <div key={q.question_id} className="bg-white border border-slate-200 rounded-2xl p-4 space-y-3">
                <div className="flex justify-between items-center text-[11px] text-slate-500">
                  <span className="font-semibold text-indigo-700">प्रश्न {idx + 1}</span>
                  <span>
                    {q.concept_tag} • पृष्ठ {q.page_number}
                  </span>
                </div>
                <p className="text-sm font-semibold text-slate-900">{q.question_hi}</p>
                <div className="space-y-2">
                  {q.options_hi.map((opt, optIdx) => {
                    const selected = answers[q.question_id] === optIdx;
                    return (
                      <button
                        type="button"
                        key={optIdx}
                        onClick={() =>
                          setAnswers((prev) => ({ ...prev, [q.question_id]: optIdx }))
                        }
                        className={`w-full text-left px-3.5 py-2.5 rounded-xl border text-xs font-medium transition ${
                          selected
                            ? 'bg-indigo-600 text-white border-indigo-600'
                            : 'bg-slate-50 text-slate-800 border-slate-200 hover:bg-slate-100'
                        }`}
                      >
                        {opt}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}

            <button
              onClick={handleSubmit}
              disabled={loading || Object.keys(answers).length < quiz.questions.length}
              className="w-full py-3 rounded-xl bg-indigo-600 text-white font-semibold disabled:opacity-50"
            >
              {loading ? 'जाँच हो रही है...' : 'उत्तर जमा करें (Submit Quiz)'}
            </button>
          </div>
        )}

        {result && quiz && (
          <div className="space-y-4">
            <div className="bg-white border border-slate-200 rounded-2xl p-5 text-center space-y-2">
              <p className="text-xs font-semibold text-slate-500">आपका स्कोर</p>
              <h2 className="text-3xl font-bold text-indigo-700">{result.score_percent}%</h2>
              <p className="text-sm text-slate-700">
                {result.correct_count} / {result.total_count} सही उत्तर
              </p>
              <p className="text-xs text-slate-500">
                नया पठन स्तर: <span className="font-semibold">{result.recommended_reading_level}</span>
              </p>
            </div>

            {result.weak_concepts.length > 0 && (
              <div className="bg-amber-50 border border-amber-200 rounded-2xl p-4 space-y-3">
                <div className="flex items-center gap-2 text-amber-900 font-bold text-sm">
                  <Sparkles className="w-4 h-4" />
                  <span>आइए इन्हें आसान भाषा में समझें:</span>
                </div>
                <div className="space-y-2">
                  {result.weak_concepts.map((concept) => (
                    <button
                      key={concept}
                      onClick={() =>
                        navigate(
                          `/chapters/${chapterId}/reteach?concept=${encodeURIComponent(concept)}`
                        )
                      }
                      className="w-full flex items-center justify-between bg-white border border-amber-200 rounded-xl px-3.5 py-2.5 text-xs font-semibold text-amber-900 hover:bg-amber-100/50"
                    >
                      <span>{concept}</span>
                      <span className="text-indigo-700">फिर से समझें →</span>
                    </button>
                  ))}
                </div>
              </div>
            )}

            <div className="space-y-2">
              {result.results.map((r, i) => {
                const q = quiz.questions.find((item) => item.question_id === r.question_id);
                return (
                  <div
                    key={r.question_id}
                    className="bg-white border border-slate-200 rounded-xl p-3 text-xs space-y-1"
                  >
                    <div className="flex items-center gap-1.5 font-semibold">
                      {r.is_correct ? (
                        <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                      ) : (
                        <XCircle className="w-4 h-4 text-red-600" />
                      )}
                      <span>
                        प्रश्न {i + 1}: {r.concept_tag}
                      </span>
                    </div>
                    {!r.is_correct && q && (
                      <p className="text-emerald-700">
                        सही उत्तर: {q.options_hi[r.correct_option_index]}
                      </p>
                    )}
                  </div>
                );
              })}
            </div>

            <button
              onClick={handleGenerate}
              className="w-full py-2.5 rounded-xl border border-indigo-600 text-indigo-700 text-xs font-semibold"
            >
              नई क्विज़ लें
            </button>
          </div>
        )}
      </div>
    </MobileShell>
  );
}
