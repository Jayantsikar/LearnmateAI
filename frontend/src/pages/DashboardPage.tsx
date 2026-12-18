import { useQuery } from '@tanstack/react-query';
import { Link, useNavigate } from 'react-router-dom';
import { BookOpen, ChevronRight, FilePlus2, Loader2 } from 'lucide-react';
import { MobileShell } from '../components/layout/MobileShell';
import { useStudent } from '../contexts/StudentContext';
import { apiClient } from '../services/apiClient';

export function DashboardPage() {
  const { student } = useStudent();
  const navigate = useNavigate();

  const { data: chapters, isLoading, error } = useQuery({
    queryKey: ['chapters'],
    queryFn: apiClient.listChapters,
  });

  if (!student) {
    navigate('/');
    return null;
  }

  return (
    <MobileShell title="मेरा डैशबोर्ड">
      <div className="space-y-5">
        <div className="bg-indigo-600 text-white rounded-2xl p-4 shadow-sm">
          <p className="text-xs text-indigo-100">कक्षा {student.grade} • विज्ञान</p>
          <h2 className="text-lg font-bold mt-0.5">नमस्ते, {student.display_name}!</h2>
          <p className="text-xs text-indigo-100 mt-1">
            अपना NCERT अध्याय अपलोड करें और सरल हिंदी में समझें।
          </p>
          <Link
            to="/upload"
            className="mt-3 inline-flex items-center gap-2 bg-white text-indigo-700 font-semibold text-sm px-4 py-2.5 rounded-xl shadow-sm"
          >
            <FilePlus2 className="w-4 h-4" />
            नया अध्याय अपलोड करें
          </Link>
        </div>

        <div>
          <h3 className="text-sm font-bold text-slate-800 mb-2.5">
            मेरे अध्याय (My Chapters)
          </h3>

          {isLoading && (
            <div className="flex items-center justify-center py-10 text-slate-500 text-sm gap-2">
              <Loader2 className="w-4 h-4 animate-spin" /> लोड हो रहा है...
            </div>
          )}

          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 rounded-xl p-3 text-xs">
              अध्याय लोड करने में समस्या: {error instanceof Error ? error.message : 'Error'}
            </div>
          )}

          {!isLoading && chapters && chapters.length === 0 && (
            <div className="bg-white border border-dashed border-slate-300 rounded-2xl p-6 text-center space-y-2">
              <BookOpen className="w-8 h-8 text-slate-400 mx-auto" />
              <p className="text-sm font-medium text-slate-700">अभी कोई अध्याय अपलोड नहीं है</p>
              <p className="text-xs text-slate-500">
                NCERT Science Chapter 6 (Life Processes) की PDF या फ़ोटो अपलोड करके शुरू करें।
              </p>
            </div>
          )}

          <div className="space-y-2.5">
            {chapters?.map((ch) => {
              const target =
                ch.status === 'READY'
                  ? `/chapters/${ch.chapter_id}/read`
                  : `/chapters/${ch.chapter_id}/processing`;

              return (
                <Link
                  key={ch.chapter_id}
                  to={target}
                  className="flex items-center justify-between bg-white border border-slate-200 rounded-xl p-3.5 hover:border-indigo-300 transition"
                >
                  <div className="min-w-0 pr-2">
                    <h4 className="text-sm font-semibold text-slate-900 truncate">{ch.title}</h4>
                    <p className="text-xs text-slate-500 mt-0.5">
                      कक्षा {ch.grade} • {ch.page_count || '?'} पृष्ठ •{' '}
                      <span
                        className={
                          ch.status === 'READY'
                            ? 'text-emerald-600 font-medium'
                            : ch.status === 'FAILED'
                            ? 'text-red-600 font-medium'
                            : 'text-amber-600 font-medium'
                        }
                      >
                        {ch.status === 'READY' ? 'तैयार (Ready)' : ch.status}
                      </span>
                    </p>
                  </div>
                  <ChevronRight className="w-5 h-5 text-slate-400 shrink-0" />
                </Link>
              );
            })}
          </div>
        </div>
      </div>
    </MobileShell>
  );
}
