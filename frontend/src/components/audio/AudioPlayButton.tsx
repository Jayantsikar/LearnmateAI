import { useRef, useState } from 'react';
import { Loader2, Square, Volume2 } from 'lucide-react';
import { API_BASE, apiClient } from '../../services/apiClient';
import { offlineDb } from '../../services/offlineDb';

export function AudioPlayButton({
  textHi,
  cachedRelUrl,
  label = 'सुनें (Listen)',
}: {
  textHi: string;
  cachedRelUrl?: string;
  label?: string;
}) {
  const [loading, setLoading] = useState(false);
  const [playing, setPlaying] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const stop = () => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
    }
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    setPlaying(false);
  };

  const play = async () => {
    if (playing) {
      stop();
      return;
    }
    setLoading(true);
    try {
      let srcUrl: string | null = null;

      // 1. Try IndexedDB cached blob first (works offline)
      if (cachedRelUrl) {
        const blob = await offlineDb.getAudioBlob(cachedRelUrl);
        if (blob) {
          srcUrl = URL.createObjectURL(blob);
        } else if (navigator.onLine) {
          srcUrl = `${API_BASE}${cachedRelUrl}`;
        }
      }

      // 2. Otherwise request TTS from backend when online
      if (!srcUrl && navigator.onLine) {
        const res = await apiClient.generateAudio(textHi);
        srcUrl = `${API_BASE}${res.audio_url}`;
      }

      if (srcUrl) {
        const audio = new Audio(srcUrl);
        audioRef.current = audio;
        audio.onended = () => setPlaying(false);
        audio.onerror = () => setPlaying(false);
        await audio.play();
        setPlaying(true);
      } else if ('speechSynthesis' in window) {
        // 3. Offline browser SpeechSynthesis fallback
        const utter = new SpeechSynthesisUtterance(textHi);
        utter.lang = 'hi-IN';
        utter.onend = () => setPlaying(false);
        window.speechSynthesis.speak(utter);
        setPlaying(true);
      }
    } catch {
      // Fallback to browser SpeechSynthesis
      if ('speechSynthesis' in window) {
        const utter = new SpeechSynthesisUtterance(textHi);
        utter.lang = 'hi-IN';
        utter.onend = () => setPlaying(false);
        window.speechSynthesis.speak(utter);
        setPlaying(true);
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <button
      type="button"
      onClick={play}
      disabled={loading}
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs font-semibold transition ${
        playing
          ? 'bg-rose-100 text-rose-700'
          : 'bg-indigo-50 text-indigo-700 hover:bg-indigo-100'
      }`}
    >
      {loading ? (
        <Loader2 className="w-3.5 h-3.5 animate-spin" />
      ) : playing ? (
        <Square className="w-3.5 h-3.5" />
      ) : (
        <Volume2 className="w-3.5 h-3.5" />
      )}
      <span>{playing ? 'रोकें' : label}</span>
    </button>
  );
}
