import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { BookOpen, Camera, Languages, Sparkles } from 'lucide-react';
import { apiClient } from '../services/apiClient';
import { useStudent } from '../contexts/StudentContext';
import type { ReadingLevel } from '../types/api';

export function LandingPage() {
  const { student, setStudent } = useStudent();
  const navigate = useNavigate();

  const [displayName, setDisplayName] = useState('');
  const [grade, setGrade] = useState<9 | 10>(10);
  const [readingLevel, setReadingLevel] = useState<ReadingLevel>('standard');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  if (student) {
    return (
      <div className="min-h-screen bg-slate-50 flex flex-col items-center justify-center px-4 max-w-md mx-auto">
        <div className="bg-white rounded-2xl shadow-sm border border-slate-200 p-6 w-full text-center space-y-4">
          <div className="w-12 h-12 rounded-full bg-indigo-100 text-indigo-700 flex items-center justify-center mx-auto">
            <BookOpen className="w-6 h-6" />
          </div>
          <h1 className="text-xl font-bold text-slate-900">
            नमस्ते, {student.display_name}!
          </h1>
          <p className="text-sm text-slate-600">
            कक्षा {student.grade} • विज्ञान (Science)
          </p>
          <button
            onClick={() => navigate('/dashboard')}
            className="w-full py-3 rounded-xl bg-indigo-600 text-white font-semibold hover:bg-indigo-700 transition"
          >
            पढ़ाई जारी रखें (Continue)
          </button>
          <button
            onClick={() => setStudent(null)}
            className="text-xs text-slate-500 underline"
          >
            नए छात्र के रूप में शुरू करें
          </button>
        </div>
      </div>
    );
  }

  const handleStart = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!displayName.trim()) {
      setError('कृपया अपना नाम या उपनाम लिखें।');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const session = await apiClient.createStudentSession({
        display_name: displayName.trim(),
        grade,
        reading_level: readingLevel,
      });
      setStudent(session);
      navigate('/dashboard');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'शुरू करने में त्रुटि हुई');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-indigo-50 to-slate-50 flex flex-col justify-center px-4 py-8 max-w-md mx-auto">
      <div className="text-center space-y-2 mb-6">
        <span className="inline-flex items-center gap-1.5 text-xs font-semibold bg-indigo-100 text-indigo-800 px-3 py-1 rounded-full">
          <Sparkles className="w-3.5 h-3.5" /> LearnMate AI
        </span>
        <h1 className="text-2xl font-bold text-slate-900">
          अंग्रेज़ी किताब को आसान हिंदी में समझें
        </h1>
        <p className="text-sm text-slate-600">
          NCERT विज्ञान के कठिन शब्द अंग्रेज़ी में साथ रहते हैं, ताकि परीक्षा में भी मदद मिले।
        </p>
      </div>

      <div className="grid grid-cols-3 gap-2 mb-6 text-center">
        <div className="bg-white p-3 rounded-xl border border-slate-200">
          <Camera className="w-5 h-5 text-indigo-600 mx-auto mb-1" />
          <p className="text-xs font-medium text-slate-700">PDF / फ़ोटो अपलोड</p>
        </div>
        <div className="bg-white p-3 rounded-xl border border-slate-200">
          <Languages className="w-5 h-5 text-indigo-600 mx-auto mb-1" />
          <p className="text-xs font-medium text-slate-700">सरल हिंदी + शब्द</p>
        </div>
        <div className="bg-white p-3 rounded-xl border border-slate-200">
          <BookOpen className="w-5 h-5 text-indigo-600 mx-auto mb-1" />
          <p className="text-xs font-medium text-slate-700">अध्याय आधारित</p>
        </div>
      </div>

      <form onSubmit={handleStart} className="bg-white rounded-2xl shadow-sm border border-slate-200 p-5 space-y-4">
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            आपका नाम (Nickname)
          </label>
          <input
            type="text"
            value={displayName}
            onChange={(e) => setDisplayName(e.target.value)}
            placeholder="जैसे: रोहन या प्रिया"
            className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">कक्षा (Class)</label>
          <div className="grid grid-cols-2 gap-2">
            {([9, 10] as const).map((g) => (
              <button
                type="button"
                key={g}
                onClick={() => setGrade(g)}
                className={`py-2.5 rounded-xl text-sm font-semibold border transition ${
                  grade === g
                    ? 'bg-indigo-600 text-white border-indigo-600'
                    : 'bg-slate-50 text-slate-700 border-slate-200'
                }`}
              >
                कक्षा {g}
              </button>
            ))}
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">
            पढ़ने का स्तर (Reading Level)
          </label>
          <select
            value={readingLevel}
            onChange={(e) => setReadingLevel(e.target.value as ReadingLevel)}
            className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm bg-white"
          >
            <option value="simple">सरल (Simple — बहुत आसान भाषा)</option>
            <option value="standard">मानक (Standard — कक्षा 9–10)</option>
            <option value="exam">परीक्षा स्तर (Exam — NCERT शब्द)</option>
          </select>
        </div>

        {error && <p className="text-xs text-red-600 font-medium">{error}</p>}

        <button
          type="submit"
          disabled={loading}
          className="w-full py-3 rounded-xl bg-indigo-600 text-white font-semibold hover:bg-indigo-700 disabled:opacity-60 transition"
        >
          {loading ? 'शुरू हो रहा है...' : 'शुरू करें (Start Learning)'}
        </button>
        <p className="text-[11px] text-center text-slate-400">
          कोई फ़ोन नंबर या ईमेल नहीं माँगा जाता।
        </p>
      </form>
    </div>
  );
}
