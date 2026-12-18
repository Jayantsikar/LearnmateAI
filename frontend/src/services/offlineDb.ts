import { openDB } from 'idb';
import type { ReadingLevel, SimplifiedContentResponse } from '../types/api';

const DB_NAME = 'learnmate-offline-db';
const DB_VERSION = 1;

async function getDb() {
  return openDB(DB_NAME, DB_VERSION, {
    upgrade(db) {
      if (!db.objectStoreNames.contains('chapters')) {
        db.createObjectStore('chapters', { keyPath: 'cacheKey' });
      }
      if (!db.objectStoreNames.contains('audio')) {
        db.createObjectStore('audio', { keyPath: 'url' });
      }
    },
  });
}

export interface OfflineChapterRecord extends SimplifiedContentResponse {
  cacheKey: string;
  savedAt: string;
  audioUrls: Record<string, string>;
}

export const offlineDb = {
  async saveChapter(
    content: SimplifiedContentResponse,
    audioUrls: Record<string, string>,
    apiBase: string
  ): Promise<void> {
    const db = await getDb();
    const cacheKey = `${content.chapter_id}:${content.reading_level}`;
    await db.put('chapters', {
      ...content,
      cacheKey,
      savedAt: new Date().toISOString(),
      audioUrls,
    });

    // Pre-fetch audio MP3 blobs into IndexedDB for guaranteed offline playback
    for (const relUrl of Object.values(audioUrls)) {
      try {
        const fullUrl = relUrl.startsWith('http') ? relUrl : `${apiBase}${relUrl}`;
        const res = await fetch(fullUrl);
        if (res.ok) {
          const blob = await res.blob();
          await db.put('audio', { url: relUrl, blob });
        }
      } catch {
        // Ignore individual audio fetch failures
      }
    }
  },

  async getChapter(
    chapterId: string,
    level: ReadingLevel
  ): Promise<OfflineChapterRecord | undefined> {
    const db = await getDb();
    return db.get('chapters', `${chapterId}:${level}`);
  },

  async getAudioBlob(relUrl: string): Promise<Blob | undefined> {
    const db = await getDb();
    const entry = await db.get('audio', relUrl);
    return entry?.blob as Blob | undefined;
  },
};
