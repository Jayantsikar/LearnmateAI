import { useEffect, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { ArrowLeft, Lightbulb, Loader2, Sparkles } from 'lucide-react';
import { MobileShell } from '../components/layout/MobileShell';
import { AudioPlayButton } from '../components/audio/AudioPlayButton';
import { useStudent } from '../contexts/StudentContext';
import { apiClient } from '../services/apiClient';
import type { ReteachResponse } from '../types/api';

export function ReteachPage() {
  const { chapterId } = useParams<{ chapterId: string }>();
  const [searchParams] = useSearchParams();
  const concept = searchParams.get('concept') || 'Life Processes';
  const { student } = useStudent();

  const [data, setData] = useState<ReteachResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [showAnswer, setShowAnswer] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!student || !chapterId) return;
    setLoading(true);
    setError('');
    setShowAnswer(false);
    apiClient
      .reteachConcept({
        student_id: student.student_id,
        chapter_id: chapterId,
        concept_tag: concept,
        target_level: 'simple',
      })
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : 'लोड करने में त्रुटि'))
      .finally(() => setLoading(false));
  }, [student, chapterId, concept]);

  return (
    <MobileShell title="आसान समझ (Re-teaching)">
      <div className="space-y-4">
        <Link
          to={`/chapters/${chapterId}/quiz`}
          className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-700"
        >
          <ArrowLeft className="w-3.5 h-3.5" /> क्विज़ पर वापस जाएँ
        </Link>

        {loading && (
          <div className="bg-white border border-slate-200 rounded-2xl p-8 flex flex-col items-center gap-2 text-xs text-slate-500">
            <Loader2 className="w-6 h-6 animate-spin text-indigo-600" />
            <span>&ldquo;{concept}&rdquo; के लिए आसान उदाहरण तैयार हो रहा है...</span>
          </div>
        )}

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 rounded-xl p-3 text-xs">
            {error}
          </div>
        )}

        {data && (
          <div className="space-y-4">
            <div className="bg-white border border-slate-200 rounded-2xl p-4 space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="inline-flex items-center gap-1 text-xs font-bold text-indigo-700">
                  <Sparkles className="w-4 h-4" /> {data.concept_tag}
                </span>
                <span className="text-[11px] bg-slate-100 text-slate-600 px-2 py-0.5 rounded">
                  पृष्ठ {data.source_page}
                </span>
              </div>
              <p className="text-[15px] leading-relaxed text-slate-800">
                {data.simple_explanation_hi}
              </p>
              <AudioPlayButton
                textHi={`${data.simple_explanation_hi}। उदाहरण: ${data.local_example_hi}`}
                label="पूरा उदाहरण सुनें"
              />
            </div>

            <div className="bg-amber-50 border border-amber-200 rounded-2xl p-4 space-y-2">
              <h3 className="text-xs font-bold text-amber-900 flex items-center gap-1.5">
                <Lightbulb className="w-4 h-4" />
                हमारे आस-पास का उदाहरण (Local Example)
              </h3>
              <p className="text-sm leading-relaxed text-amber-950">
                {data.local_example_hi}
              </p>
            </div>

            <div className="bg-indigo-50 border border-indigo-200 rounded-2xl p-4 space-y-3">
              <h3 className="text-xs font-bold text-indigo-900">
                छोटी जाँच (Quick Check):
              </h3>
              <p className="text-sm font-medium text-slate-900">
                {data.follow_up_question.question_hi}
              </p>
              {!showAnswer ? (
                <button
                  onClick={() => setShowAnswer(true)}
                  className="px-4 py-2 rounded-xl bg-indigo-600 text-white text-xs font-semibold"
                >
                  उत्तर देखें (Show Answer)
                </button>
              ) : (
                <div className="bg-white border border-indigo-100 rounded-xl p-3 text-xs text-emerald-700 font-semibold">
                  उत्तर: {data.follow_up_question.expected_answer_hi}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </MobileShell>
  );
}
