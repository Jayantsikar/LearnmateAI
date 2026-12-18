import { useEffect, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link, useParams } from 'react-router-dom';
import {
  BookText,
  CheckCircle2,
  ClipboardCheck,
  Download,
  Loader2,
  MessageCircleQuestion,
} from 'lucide-react';
import { MobileShell } from '../components/layout/MobileShell';
import { AudioPlayButton } from '../components/audio/AudioPlayButton';
import { useStudent } from '../contexts/StudentContext';
import { API_BASE, apiClient } from '../services/apiClient';
import { offlineDb, type OfflineChapterRecord } from '../services/offlineDb';
import type { ReadingLevel } from '../types/api';

export function SimplifiedReaderPage() {
  const { chapterId } = useParams<{ chapterId: string }>();
  const { student } = useStudent();
  const [level, setLevel] = useState<ReadingLevel>(student?.reading_level || 'standard');
  const [offlineData, setOfflineData] = useState<OfflineChapterRecord | null>(null);
  const [savingOffline, setSavingOffline] = useState(false);
  const [savedOffline, setSavedOffline] = useState(false);

  useEffect(() => {
    if (!chapterId) return;
    offlineDb.getChapter(chapterId, level).then((rec) => {
      if (rec) {
        setOfflineData(rec);
        setSavedOffline(true);
      } else {
        setOfflineData(null);
        setSavedOffline(false);
      }
    });
  }, [chapterId, level]);

  const { data, isLoading, error } = useQuery({
    queryKey: ['simplified-content', chapterId, level],
    queryFn: () => apiClient.getSimplifiedContent(chapterId!, level),
    enabled: Boolean(chapterId) && navigator.onLine,
  });

  const displayData = data || offlineData;

  const handleSaveOffline = async () => {
    if (!chapterId) return;
    setSavingOffline(true);
    try {
      const bundle = await apiClient.getOfflineBundle(chapterId, level);
      await offlineDb.saveChapter(bundle, bundle.audio_urls, API_BASE);
      setSavedOffline(true);
    } catch {
      // ignore
    } finally {
      setSavingOffline(false);
    }
  };

  return (
    <MobileShell title={displayData?.title || 'सरल हिंदी पाठ'}>
      <div className="space-y-4">
        <div className="bg-white border border-slate-200 rounded-2xl p-3 flex items-center justify-between gap-2">
          <span className="text-xs font-semibold text-slate-600">भाषा का स्तर:</span>
          <div className="flex gap-1.5">
            {(
              [
                { id: 'simple', label: 'सरल' },
                { id: 'standard', label: 'मानक' },
                { id: 'exam', label: 'परीक्षा' },
              ] as const
            ).map((opt) => (
              <button
                key={opt.id}
                onClick={() => setLevel(opt.id)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition ${
                  level === opt.id
                    ? 'bg-indigo-600 text-white'
                    : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        <div className="grid grid-cols-2 gap-2">
          <Link
            to={`/chapters/${chapterId}/tutor`}
            className="flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-xl bg-indigo-600 text-white text-xs font-semibold shadow-xs hover:bg-indigo-700 transition"
          >
            <MessageCircleQuestion className="w-4 h-4" />
            <span>AI ट्यूटर से पूछें</span>
          </Link>
          <Link
            to={`/chapters/${chapterId}/quiz`}
            className="flex items-center justify-center gap-1.5 py-2.5 px-3 rounded-xl bg-emerald-600 text-white text-xs font-semibold shadow-xs hover:bg-emerald-700 transition"
          >
            <ClipboardCheck className="w-4 h-4" />
            <span>अभ्यास क्विज़</span>
          </Link>
        </div>

        <button
          type="button"
          onClick={handleSaveOffline}
          disabled={savingOffline || savedOffline || !navigator.onLine}
          className={`w-full py-2 px-3 rounded-xl border text-xs font-semibold flex items-center justify-center gap-1.5 transition ${
            savedOffline
              ? 'bg-emerald-50 border-emerald-200 text-emerald-700'
              : 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50'
          }`}
        >
          {savingOffline ? (
            <>
              <Loader2 className="w-3.5 h-3.5 animate-spin" /> ऑफ़लाइन सेव हो रहा है (ऑडियो सहित)...
            </>
          ) : savedOffline ? (
            <>
              <CheckCircle2 className="w-3.5 h-3.5" /> ऑफ़लाइन पढ़ने और सुनने के लिए सेव है
            </>
          ) : (
            <>
              <Download className="w-3.5 h-3.5" /> ऑफ़लाइन सेव करें (Save Offline + Audio)
            </>
          )}
        </button>

        {isLoading && !displayData && (
          <div className="bg-white border border-slate-200 rounded-2xl p-8 flex flex-col items-center gap-2 text-slate-500 text-sm">
            <Loader2 className="w-6 h-6 animate-spin text-indigo-600" />
            <span>सरल हिंदी तैयार हो रही है...</span>
          </div>
        )}

        {error && !displayData && (
          <div className="bg-red-50 border border-red-200 text-red-700 rounded-xl p-3 text-xs">
            {error instanceof Error ? error.message : 'लोड करने में त्रुटि'}
          </div>
        )}

        {displayData?.sections.map((sec) => (
          <article
            key={sec.section_id}
            className="bg-white border border-slate-200 rounded-2xl p-4 space-y-3 shadow-xs"
          >
            <div className="flex items-start justify-between gap-2">
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-1.5">
                <BookText className="w-4 h-4 text-indigo-600 shrink-0" />
                <span>{sec.section_heading}</span>
              </h2>
              <span className="text-[11px] font-medium bg-slate-100 text-slate-600 px-2 py-0.5 rounded-md shrink-0">
                पृष्ठ {sec.page_range}
              </span>
            </div>

            <AudioPlayButton
              textHi={sec.simplified_hi}
              cachedRelUrl={offlineData?.audioUrls?.[sec.section_id]}
            />

            <p className="text-[15px] leading-relaxed text-slate-800 whitespace-pre-line">
              {sec.simplified_hi}
            </p>

            {sec.key_terms.length > 0 && (
              <div className="pt-2 border-t border-slate-100 space-y-1.5">
                <p className="text-xs font-semibold text-slate-500">मुख्य वैज्ञानिक शब्द (Key Terms):</p>
                <div className="flex flex-wrap gap-1.5">
                  {sec.key_terms.map((term) => (
                    <span
                      key={term.en}
                      title={term.definition_hi}
                      className="inline-flex items-center text-xs bg-indigo-50 text-indigo-800 border border-indigo-100 px-2.5 py-1 rounded-lg"
                    >
                      {term.hi} ({term.en})
                    </span>
                  ))}
                </div>
              </div>
            )}
          </article>
        ))}
      </div>
    </MobileShell>
  );
}
