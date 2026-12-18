export type ReadingLevel = 'simple' | 'standard' | 'exam';

export interface StudentSession {
  student_id: string;
  display_name: string;
  grade: number;
  reading_level: ReadingLevel;
}

export interface ChapterUploadResponse {
  chapter_id: string;
  title: string;
  status: string;
  already_processed: boolean;
}

export interface ChapterSummaryItem {
  chapter_id: string;
  title: string;
  subject: string;
  grade: number;
  page_count: number;
  status: string;
  created_at: string;
}

export interface ChapterStatusResponse {
  chapter_id: string;
  status: 'PROCESSING' | 'READY' | 'FAILED';
  stage: string;
  progress_percent: number;
  page_count: number;
  error_message: string | null;
}

export interface KeyTermItem {
  en: string;
  hi: string;
  definition_hi: string;
}

export interface SimplifiedSectionItem {
  section_id: string;
  section_heading: string;
  page_range: string;
  simplified_hi: string;
  key_terms: KeyTermItem[];
}

export interface SimplifiedContentResponse {
  chapter_id: string;
  title: string;
  reading_level: ReadingLevel;
  sections: SimplifiedSectionItem[];
}

export interface CitationItem {
  chunk_id: string;
  page_number: number;
  section_heading: string;
  passage: string;
}

export interface TutorAskResponse {
  answered: boolean;
  answer_hi: string;
  citations: CitationItem[];
  confidence: number;
  suggested_topics: string[];
}

export interface TutorHistoryItem {
  id: string;
  role: 'student' | 'tutor';
  message_text: string;
  citations: CitationItem[];
  answered: boolean;
  created_at: string;
}

export interface QuizQuestionPublic {
  question_id: string;
  concept_tag: string;
  page_number: number;
  question_hi: string;
  options_hi: string[];
}

export interface QuizGenerateResponse {
  quiz_id: string;
  chapter_id: string;
  questions: QuizQuestionPublic[];
}

export interface QuizResultItem {
  question_id: string;
  is_correct: boolean;
  selected_index: number;
  correct_option_index: number;
  concept_tag: string;
  page_number: number;
}

export interface QuizSubmitResponse {
  attempt_id: string;
  chapter_id: string;
  score_percent: number;
  correct_count: number;
  total_count: number;
  weak_concepts: string[];
  recommended_reading_level: ReadingLevel;
  results: QuizResultItem[];
}

export interface ReteachResponse {
  concept_tag: string;
  simple_explanation_hi: string;
  local_example_hi: string;
  follow_up_question: {
    question_hi: string;
    expected_answer_hi: string;
  };
  source_page: number;
}

export interface ConceptMasteryItem {
  chapter_id: string;
  chapter_title: string;
  concept_tag: string;
  attempts_count: number;
  correct_count: number;
  mastery_percent: number;
}

export interface RecentAttemptItem {
  attempt_id: string;
  chapter_id: string;
  chapter_title: string;
  score_percent: number;
  weak_concepts: string[];
  created_at: string;
}

export interface StudentProgressResponse {
  student_id: string;
  display_name: string;
  grade: number;
  reading_level: ReadingLevel;
  chapters_count: number;
  average_quiz_score: number;
  weak_concepts: ConceptMasteryItem[];
  recent_attempts: RecentAttemptItem[];
}
