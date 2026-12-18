import React, { createContext, useContext, useState } from 'react';
import type { ReadingLevel, StudentSession } from '../types/api';

interface StudentContextValue {
  student: StudentSession | null;
  setStudent: (s: StudentSession | null) => void;
  updateReadingLevel: (level: ReadingLevel) => void;
}

const STORAGE_KEY = 'learnmate_student_session';
const StudentContext = createContext<StudentContextValue | undefined>(undefined);

export function StudentProvider({ children }: { children: React.ReactNode }) {
  const [student, setStudentState] = useState<StudentSession | null>(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      return raw ? (JSON.parse(raw) as StudentSession) : null;
    } catch {
      return null;
    }
  });

  const setStudent = (s: StudentSession | null) => {
    setStudentState(s);
    if (s) {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(s));
    } else {
      localStorage.removeItem(STORAGE_KEY);
    }
  };

  const updateReadingLevel = (level: ReadingLevel) => {
    if (!student) return;
    setStudent({ ...student, reading_level: level });
  };

  return (
    <StudentContext.Provider value={{ student, setStudent, updateReadingLevel }}>
      {children}
    </StudentContext.Provider>
  );
}

export function useStudent() {
  const ctx = useContext(StudentContext);
  if (!ctx) throw new Error('useStudent must be used inside StudentProvider');
  return ctx;
}
