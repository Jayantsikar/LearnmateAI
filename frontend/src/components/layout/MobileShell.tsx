import React, { useEffect, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { BarChart3, BookOpen, Home, Upload, WifiOff } from 'lucide-react';

export function MobileShell({
  title,
  children,
}: {
  title?: string;
  children: React.ReactNode;
}) {
  const { pathname } = useLocation();
  const [online, setOnline] = useState(() => navigator.onLine);

  useEffect(() => {
    const onOnline = () => setOnline(true);
    const onOffline = () => setOnline(false);
    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    return () => {
      window.removeEventListener('online', onOnline);
      window.removeEventListener('offline', onOffline);
    };
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col max-w-md mx-auto border-x border-slate-200 shadow-sm">
      <header className="sticky top-0 z-20 bg-white/95 backdrop-blur border-b border-slate-200 px-4 py-3 flex items-center justify-between">
        <Link to="/dashboard" className="flex items-center gap-2 font-bold text-indigo-700 text-lg">
          <BookOpen className="w-5 h-5" />
          <span>{title || 'LearnMate AI'}</span>
        </Link>
        <span className="text-xs font-medium bg-indigo-50 text-indigo-700 px-2.5 py-1 rounded-full">
          NCERT कक्षा 9–10
        </span>
      </header>

      {!online && (
        <div className="bg-amber-100 border-b border-amber-200 text-amber-900 px-4 py-1.5 text-xs font-medium flex items-center gap-1.5">
          <WifiOff className="w-3.5 h-3.5 shrink-0" />
          <span>ऑफ़लाइन मोड: सेव किए गए अध्याय और ऑडियो उपलब्ध हैं।</span>
        </div>
      )}

      <main className="flex-1 px-4 py-4 pb-20">{children}</main>

      <nav className="fixed bottom-0 left-1/2 -translate-x-1/2 w-full max-w-md bg-white border-t border-slate-200 flex justify-around py-2 z-20">
        <Link
          to="/dashboard"
          className={`flex flex-col items-center gap-0.5 px-4 py-1 text-xs font-medium ${
            pathname === '/dashboard' ? 'text-indigo-700' : 'text-slate-500'
          }`}
        >
          <Home className="w-5 h-5" />
          <span>होम (Home)</span>
        </Link>
        <Link
          to="/upload"
          className={`flex flex-col items-center gap-0.5 px-4 py-1 text-xs font-medium ${
            pathname === '/upload' ? 'text-indigo-700' : 'text-slate-500'
          }`}
        >
          <Upload className="w-5 h-5" />
          <span>अपलोड (Upload)</span>
        </Link>
        <Link
          to="/progress"
          className={`flex flex-col items-center gap-0.5 px-4 py-1 text-xs font-medium ${
            pathname === '/progress' ? 'text-indigo-700' : 'text-slate-500'
          }`}
        >
          <BarChart3 className="w-5 h-5" />
          <span>प्रगति (Progress)</span>
        </Link>
      </nav>
    </div>
  );
}
