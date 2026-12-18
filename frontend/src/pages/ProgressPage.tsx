import { useQuery } from '@tanstack/react-query';
import { Link, useNavigate } from 'react-router-dom';
import { Award, Loader2, TrendingUp } from 'lucide-react';
import { MobileShell } from '../components/layout/MobileShell';
import { useStudent } from '../contexts/StudentContext';
import { apiClient } from '../services/apiClient';

export function ProgressPage() {
  const { student } = useStudent();
  const navigate = useNavigate();

  const { data, isLoading, error } = useQuery({
    queryKey: ['progress', student?.student_id],
    queryFn: () => apiClient.getStudentProgress(student!.student_id),
    enabled: Boolean(student?.student_id),
  });

  if (!student) {
    navigate('/');
    return null;
  }

  return (
    <MobileShell title="मेरी प्रगति (Progress)">
      <div className="space-y-4">
        {isLoading && (
          <div className="flex items-center justify-center py-10 text-slate-500 text-sm gap-2">
            <Loader2 className="w-4 h-4 animate-spin" /> प्रगति लोड हो रही है...
          </div>
        )}

        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 rounded-xl p-3 text-xs">
            {error instanceof Error ? error.message : 'त्रुटि'}
          </div>
        )}

        {data && (
          <>
            <div className="bg-white border border-slate-200 rounded-2xl p-4 grid grid-cols-2 gap-3 text-center">
              <div className="bg-indigo-50 rounded-xl p-3">
                <Award className="w-5 h-5 text-indigo-600 mx-auto mb-1" />
                <p className="text-xl font-bold text-indigo-800">{data.average_quiz_score}%</p>
                <p className="text-[11px] text-slate-600">औसत क्विज़ स्कोर</p>
              </div>
              <div className="bg-emerald-50 rounded-xl p-3">
                <TrendingUp className="w-5 h-5 text-emerald-600 mx-auto mb-1" />
                <p className="text-xl font-bold text-emerald-800 capitalize">{data.reading_level}</p>
                <p className="text-[11px] text-slate-600">वर्तमान पठन स्तर</p>
              </div>
            </div>

            <div className="space-y-2">
              <h3 className="text-sm font-bold text-slate-800">
                कमज़ोर विषय (Needs Practice)
              </h3>
              {data.weak_concepts.length === 0 ? (
                <p className="bg-white border border-slate-200 rounded-xl p-4 text-xs text-slate-500">
                  अभी कोई कमज़ोर विषय नहीं है। अभ्यास जारी रखने के लिए कोई क्विज़ लें!
                </p>
              ) : (
                data.weak_concepts.map((wc) => (
                  <Link
                    key={`${wc.chapter_id}-${wc.concept_tag}`}
                    to={`/chapters/${wc.chapter_id}/reteach?concept=${encodeURIComponent(wc.concept_tag)}`}
                    className="flex items-center justify-between bg-amber-50 border border-amber-200 rounded-xl p-3 text-xs"
                  >
                    <div>
                      <p className="font-bold text-amber-950">{wc.concept_tag}</p>
                      <p className="text-[11px] text-amber-800">
                        {wc.chapter_title} • महारत: {wc.mastery_percent}%
                      </p>
                    </div>
                    <span className="font-semibold text-indigo-700">फिर से समझें →</span>
                  </Link>
                ))
              )}
            </div>

            <div className="space-y-2">
              <h3 className="text-sm font-bold text-slate-800">पिछली क्विज़ (Recent Quizzes)</h3>
              {data.recent_attempts.length === 0 ? (
                <p className="bg-white border border-slate-200 rounded-xl p-4 text-xs text-slate-500">
                  अभी तक कोई क्विज़ नहीं दी गई है।
                </p>
              ) : (
                data.recent_attempts.map((att) => (
                  <div
                    key={att.attempt_id}
                    className="bg-white border border-slate-200 rounded-xl p-3 flex items-center justify-between text-xs"
                  >
                    <div>
                      <p className="font-semibold text-slate-900">{att.chapter_title}</p>
                      <p className="text-[11px] text-slate-500">
                        {new Date(att.created_at).toLocaleDateString()}
                      </p>
                    </div>
                    <span className="font-bold text-indigo-700">{att.score_percent}%</span>
                  </div>
                ))
              )}
            </div>
          </>
        )}
      </div>
    </MobileShell>
  );
}
