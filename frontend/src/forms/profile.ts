// The five-input profile form (spec rev 118 §4.1, §4.4). CV upload is
// deferred (decision D2), so the draft holds the four text inputs and every
// "no CV" notice applies.

import type { ProfileInput } from "../api/types"

export interface ProfileDraft {
  personal_story_background: string
  primary_field: string
  career_goals_text: string
  immediate_priority: string
}

export const EMPTY_DRAFT: ProfileDraft = {
  personal_story_background: "",
  primary_field: "",
  career_goals_text: "",
  immediate_priority: "",
}

export const LIMITS = {
  priorityMin: 10,
  priorityMax: 500,
  story: 6_000,
  field: 120,
  goals: 2_000,
  shortStory: 50,
} as const

export const MESSAGES = {
  priorityEmpty: "Tell us what you're looking for right now. One sentence is enough.",
  priorityTooShort: "Add a little more detail, for example: 'A funded Master's in data science'.",
  priorityTooLong: "Please keep your immediate priority under 500 characters.",
  storyTooLong: "Your story is over 6,000 characters. Please shorten it a little.",
  fieldTooLong: "Please keep the field of interest under 120 characters.",
  goalsTooLong: "Please keep your career goals under 2,000 characters.",
  noticeShortStory: "You can continue. With no CV and a short story, your analysis will be more limited.",
  noticeNoField: "You can continue. Adding a field of interest helps us find more relevant opportunities.",
} as const

export type DraftField = keyof ProfileDraft

export interface DraftValidation {
  /** Blocking messages, by field. Empty when the draft can be submitted. */
  errors: Partial<Record<DraftField, string>>
  /** Non-blocking notes shown under the form. */
  notices: string[]
  valid: boolean
}

/** The server's normalization (backend schemas.py normalize_text): strip;
 * remove control characters except newline and tab; collapse 3+ newlines
 * into 2; "" becomes null. */
export function normalizeText(value: string): string | null {
  // eslint-disable-next-line no-control-regex
  const cleaned = value.replace(/[\u0000-\u0008\u000B-\u001F\u007F-\u009F]/g, "")
  const collapsed = cleaned.trim().replace(/\n{3,}/g, "\n\n")
  return collapsed === "" ? null : collapsed
}

/** Length in code points, as the server counts (Python len). */
export function charCount(value: string): number {
  return [...value].length
}

/** The server's priority rule: at least 10 characters and 2 words of 2+ letters. */
export function isValidPriority(value: string): boolean {
  const words = value.match(/\p{L}{2,}/gu) ?? []
  return charCount(value) >= LIMITS.priorityMin && words.length >= 2
}

export function validateDraft(draft: ProfileDraft): DraftValidation {
  const errors: DraftValidation["errors"] = {}
  const priority = normalizeText(draft.immediate_priority) ?? ""
  const story = normalizeText(draft.personal_story_background) ?? ""
  const field = normalizeText(draft.primary_field) ?? ""
  const goals = normalizeText(draft.career_goals_text) ?? ""

  if (priority === "") errors.immediate_priority = MESSAGES.priorityEmpty
  else if (charCount(priority) > LIMITS.priorityMax) errors.immediate_priority = MESSAGES.priorityTooLong
  else if (!isValidPriority(priority)) errors.immediate_priority = MESSAGES.priorityTooShort
  if (charCount(story) > LIMITS.story) errors.personal_story_background = MESSAGES.storyTooLong
  if (charCount(field) > LIMITS.field) errors.primary_field = MESSAGES.fieldTooLong
  if (charCount(goals) > LIMITS.goals) errors.career_goals_text = MESSAGES.goalsTooLong

  const notices: string[] = []
  if (charCount(story) < LIMITS.shortStory) notices.push(MESSAGES.noticeShortStory)
  if (field === "") notices.push(MESSAGES.noticeNoField)

  return { errors, notices, valid: Object.keys(errors).length === 0 }
}

/** §4.1: story -> personal_story_background; field -> [target_fields_specializations];
 * goals -> [career_goals] (one item, never split); priority -> immediate_priority. */
export function toProfileInput(draft: ProfileDraft): ProfileInput {
  const field = normalizeText(draft.primary_field)
  const goals = normalizeText(draft.career_goals_text)
  return {
    immediate_priority: normalizeText(draft.immediate_priority),
    personal_story_background: normalizeText(draft.personal_story_background),
    target_fields_specializations: field ? [field] : [],
    career_goals: goals ? [goals] : [],
  }
}

export function draftsEqual(a: ProfileDraft | null, b: ProfileDraft | null): boolean {
  if (a === null || b === null) return a === b
  return (Object.keys(EMPTY_DRAFT) as DraftField[]).every(
    (k) => (normalizeText(a[k]) ?? "") === (normalizeText(b[k]) ?? ""),
  )
}

/** Fields whose normalized value differs (Screen 11 "Changed questionnaire"). */
export function changedFields(submitted: ProfileDraft | null, draft: ProfileDraft): DraftField[] {
  if (submitted === null) return []
  return (Object.keys(EMPTY_DRAFT) as DraftField[]).filter(
    (k) => (normalizeText(submitted[k]) ?? "") !== (normalizeText(draft[k]) ?? ""),
  )
}
