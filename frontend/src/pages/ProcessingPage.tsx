import { useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { AlertCircle, CheckCircle2, Loader2 } from 'lucide-react';
import { MobileShell } from '../components/layout/MobileShell';
import { apiClient } from '../services/apiClient';

const STAGES = [
  { key: 'EXTRACTING', label: 'किताब से पाठ निकाला जा रहा है (PDF / OCR)' },
  { key: 'CHUNKING', label: 'पृष्ठ और अनुभाग व्यवस्थित हो रहे हैं' },
  { key: 'SIMPLIFYING', label: 'सरल हिंदी और अंग्रेज़ी शब्द तैयार हो रहे हैं' },
  { key: 'READY', label: 'पढ़ने के लिए तैयार!' },
];

export function ProcessingPage() {
  const { chapterId } = useParams<{ chapterId: string }>();
  const navigate = useNavigate();

  const { data, error } = useQuery({
    queryKey: ['chapter-status', chapterId],
    queryFn: () => apiClient.getProcessingStatus(chapterId!),
    enabled: Boolean(chapterId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === 'READY' || status === 'FAILED' ? false : 2000;
    },
  });

  useEffect(() => {
    if (data?.status === 'READY') {
      const timer = setTimeout(() => {
        navigate(`/chapters/${chapterId}/read`, { replace: true });
      }, 800);
      return () => clearTimeout(timer);
    }
  }, [data?.status, chapterId, navigate]);

  return (
    <MobileShell title="अध्याय तैयार हो रहा है">
      <div className="bg-white border border-slate-200 rounded-2xl p-5 space-y-5">
        <div className="text-center space-y-2">
          {data?.status === 'FAILED' ? (
            <AlertCircle className="w-10 h-10 text-red-500 mx-auto" />
          ) : data?.status === 'READY' ? (
            <CheckCircle2 className="w-10 h-10 text-emerald-500 mx-auto" />
          ) : (
            <Loader2 className="w-10 h-10 text-indigo-600 animate-spin mx-auto" />
          )}
          <h2 className="text-base font-bold text-slate-900">
            {data?.status === 'FAILED'
              ? 'प्रोसेसिंग में त्रुटि आई'
              : data?.status === 'READY'
              ? 'अध्याय तैयार है!'
              : 'कृपया प्रतीक्षा करें...'}
          </h2>
          <p className="text-xs text-slate-500">
            प्रगति: {data?.progress_percent ?? 5}%
          </p>
        </div>

        <div className="w-full bg-slate-100 rounded-full h-2.5 overflow-hidden">
          <div
            className="bg-indigo-600 h-full transition-all duration-500"
            style={{ width: `${data?.progress_percent ?? 5}%` }}
          />
        </div>

        <div className="space-y-2.5">
          {STAGES.map((st, idx) => {
            const currentIdx = STAGES.findIndex((s) => s.key === data?.stage);
            const done = data?.status === 'READY' || (currentIdx >= 0 && idx < currentIdx);
            const active = data?.stage === st.key && data?.status !== 'READY';
            return (
              <div
                key={st.key}
                className={`flex items-center gap-2.5 text-xs p-2.5 rounded-xl border ${
                  done
                    ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                    : active
                    ? 'bg-indigo-50 border-indigo-200 text-indigo-800 font-semibold'
                    : 'bg-slate-50 border-slate-100 text-slate-400'
                }`}
              >
                <span className="w-2 h-2 rounded-full bg-current shrink-0" />
                <span>{st.label}</span>
              </div>
            );
          })}
        </div>

        {(error || data?.error_message) && (
          <div className="bg-red-50 border border-red-200 text-red-700 rounded-xl p-3 text-xs space-y-2">
            <p>{data?.error_message || (error instanceof Error ? error.message : 'Error')}</p>
            <Link to="/upload" className="inline-block font-semibold underline">
              दोबारा अपलोड करें
            </Link>
          </div>
        )}
      </div>
    </MobileShell>
  );
}
