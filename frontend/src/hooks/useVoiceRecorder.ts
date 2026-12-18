import { useRef, useState } from 'react';

export function useVoiceRecorder(onRecorded: (audioBlob: Blob) => void) {
  const [recording, setRecording] = useState(false);
  const [error, setError] = useState('');
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);
  const timerRef = useRef<number | null>(null);

  const start = async () => {
    setError('');
    if (!navigator.mediaDevices?.getUserMedia) {
      setError('इस ब्राउज़र में माइक्रोफ़ोन समर्थित नहीं है। कृपया टाइप करके पूछें।');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus'
        : 'audio/mp4';
      const recorder = new MediaRecorder(stream, { mimeType });
      chunksRef.current = [];

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      recorder.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType });
        if (blob.size > 0) onRecorded(blob);
      };

      recorderRef.current = recorder;
      recorder.start();
      setRecording(true);

      // Auto-stop after 30 seconds
      timerRef.current = window.setTimeout(() => {
        stop();
      }, 30000);
    } catch {
      setError('माइक्रोफ़ोन की अनुमति नहीं मिली। कृपया ब्राउज़र में Mic अनुमति दें।');
    }
  };

  const stop = () => {
    if (timerRef.current) {
      clearTimeout(timerRef.current);
      timerRef.current = null;
    }
    if (recorderRef.current && recorderRef.current.state !== 'inactive') {
      recorderRef.current.stop();
    }
    setRecording(false);
  };

  return { recording, error, start, stop };
}
