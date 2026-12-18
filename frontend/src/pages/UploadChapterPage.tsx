import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileUp, Loader2 } from 'lucide-react';
import { MobileShell } from '../components/layout/MobileShell';
import { useStudent } from '../contexts/StudentContext';
import { apiClient } from '../services/apiClient';

export function UploadChapterPage() {
  const { student } = useStudent();
  const navigate = useNavigate();

  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState('Chapter 6: Life Processes');
  const [grade, setGrade] = useState<number>(student?.grade || 10);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError('कृपया PDF या किताब के पृष्ठ की फ़ोटो चुनें।');
      return;
    }
    if (file.size > 15 * 1024 * 1024) {
      setError('फ़ाइल 15 MB से बड़ी नहीं होनी चाहिए।');
      return;
    }

    setUploading(true);
    setError('');
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('title', title.trim() || 'NCERT Science Chapter');
      formData.append('grade', String(grade));
      formData.append('subject', 'Science');
      if (student?.student_id) {
        formData.append('student_id', student.student_id);
      }

      const res = await apiClient.uploadChapter(formData);
      if (res.already_processed) {
        navigate(`/chapters/${res.chapter_id}/read`);
      } else {
        navigate(`/chapters/${res.chapter_id}/processing`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'अपलोड विफल रहा');
    } finally {
      setUploading(false);
    }
  };

  return (
    <MobileShell title="अध्याय अपलोड करें">
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="bg-white border border-slate-200 rounded-2xl p-4 space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              अध्याय का नाम (Chapter Title)
            </label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">कक्षा (Grade)</label>
            <select
              value={grade}
              onChange={(e) => setGrade(Number(e.target.value))}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 text-sm bg-white"
            >
              <option value={9}>कक्षा 9 (Class 9)</option>
              <option value={10}>कक्षा 10 (Class 10)</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              PDF या फ़ोटो चुनें (Max 15 MB)
            </label>
            <label className="flex flex-col items-center justify-center border-2 border-dashed border-indigo-200 bg-indigo-50/40 rounded-2xl p-6 cursor-pointer hover:bg-indigo-50 transition text-center">
              <FileUp className="w-8 h-8 text-indigo-600 mb-2" />
              <span className="text-sm font-medium text-indigo-900">
                {file ? file.name : 'PDF, JPG या PNG चुनने के लिए टैप करें'}
              </span>
              <span className="text-xs text-slate-500 mt-1">
                {file ? `${(file.size / (1024 * 1024)).toFixed(2)} MB` : 'मोबाइल कैमरा फ़ोटो भी चलेगी'}
              </span>
              <input
                type="file"
                accept=".pdf,image/jpeg,image/png"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
                className="hidden"
              />
            </label>
          </div>

          {error && (
            <div className="bg-red-50 border border-red-200 text-red-700 rounded-xl p-3 text-xs">
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={uploading}
            className="w-full py-3 rounded-xl bg-indigo-600 text-white font-semibold flex items-center justify-center gap-2 hover:bg-indigo-700 disabled:opacity-60 transition"
          >
            {uploading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" /> अपलोड हो रहा है...
              </>
            ) : (
              'अध्याय प्रोसेस करें (Upload & Simplify)'
            )}
          </button>
        </div>
      </form>
    </MobileShell>
  );
}
