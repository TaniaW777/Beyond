import { describe, expect, it } from "vitest"

import {
  EMPTY_DRAFT,
  MESSAGES,
  type ProfileDraft,
  changedFields,
  draftsEqual,
  isValidPriority,
  normalizeText,
  toProfileInput,
  validateDraft,
} from "./profile"

const ok: ProfileDraft = {
  ...EMPTY_DRAFT,
  immediate_priority: "A funded Master's in data science",
  primary_field: "Machine Learning",
  personal_story_background: "x".repeat(60),
}

const draft = (patch: Partial<ProfileDraft>): ProfileDraft => ({ ...ok, ...patch })

describe("validateDraft: every row of spec §4.4", () => {
  it.each([
    ["priority empty", { immediate_priority: "   " }, MESSAGES.priorityEmpty],
    ["priority under 10 characters", { immediate_priority: "MSc ML" }, MESSAGES.priorityTooShort],
    ["priority with fewer than 2 words", { immediate_priority: "Scholarships" }, MESSAGES.priorityTooShort],
    ["priority over 500", { immediate_priority: "ab ".repeat(200) }, MESSAGES.priorityTooLong],
  ])("%s blocks", (_name, patch, message) => {
    const v = validateDraft(draft(patch))
    expect(v.valid).toBe(false)
    expect(v.errors.immediate_priority).toBe(message)
  })

  it.each([
    ["story over 6,000", { personal_story_background: "a".repeat(6_001) }, "personal_story_background", MESSAGES.storyTooLong],
    ["field over 120", { primary_field: "a".repeat(121) }, "primary_field", MESSAGES.fieldTooLong],
    ["goals over 2,000", { career_goals_text: "a".repeat(2_001) }, "career_goals_text", MESSAGES.goalsTooLong],
  ])("%s blocks", (_name, patch, field, message) => {
    const v = validateDraft(draft(patch))
    expect(v.valid).toBe(false)
    expect(v.errors[field as keyof ProfileDraft]).toBe(message)
  })

  it("limits are inclusive", () => {
    const v = validateDraft(draft({
      immediate_priority: "ab " + "c".repeat(497),
      personal_story_background: "a".repeat(6_000),
      primary_field: "a".repeat(120),
      career_goals_text: "a".repeat(2_000),
    }))
    expect(v.errors).toEqual({})
    expect(v.valid).toBe(true)
  })

  it("non-blocking notices: no CV and a short story; no CV and no field", () => {
    expect(validateDraft(ok).notices).toEqual([])
    const v = validateDraft(draft({ personal_story_background: "short", primary_field: "" }))
    expect(v.valid).toBe(true)                    // notices never block
    expect(v.notices).toEqual([MESSAGES.noticeShortStory, MESSAGES.noticeNoField])
  })

  it("only the priority is required", () => {
    const v = validateDraft({ ...EMPTY_DRAFT, immediate_priority: "Research internship abroad" })
    expect(v.valid).toBe(true)
  })

  it("counts characters as the server does (code points, after normalization)", () => {
    const emoji = "🎓".repeat(120)                  // 240 UTF-16 units, 120 code points
    expect(validateDraft(draft({ primary_field: emoji })).errors.primary_field).toBeUndefined()
    expect(validateDraft(draft({ primary_field: `   ${"a".repeat(120)}   ` })).valid).toBe(true)
  })
})

describe("isValidPriority matches the backend rule", () => {
  // the same cases as backend/tests/test_profile_contract.py
  it.each(["A funded Master's in data science", "Research internship", "Funded MSc in ML, 2027 intake",
           "Une bourse de master"])("valid: %s", (v) => expect(isValidPriority(v)).toBe(true))
  it.each(["MSc ML", "Scholarships", "MSc 2027 2028 2029", "a b c d e f g h"])(
    "invalid: %s", (v) => expect(isValidPriority(v)).toBe(false))
})

describe("normalizeText matches the backend", () => {
  it("strips, drops control characters except newline and tab, collapses newlines", () => {
    expect(normalizeText("  hello  ")).toBe("hello")
    expect(normalizeText("a\u0000b\u0007c\u001bd\u007fe\u0085f")).toBe("abcdef")
    expect(normalizeText("tab\tkept\nnewline kept")).toBe("tab\tkept\nnewline kept")
    expect(normalizeText("one\n\n\n\n\ntwo\n\nthree")).toBe("one\n\ntwo\n\nthree")
    expect(normalizeText("windows\r\nline")).toBe("windows\nline")
    expect(normalizeText("   \n\t  ")).toBeNull()
  })
})

describe("toProfileInput: the §4.1 mapping", () => {
  it("maps the four inputs to the backend's field names", () => {
    expect(toProfileInput({
      immediate_priority: "  A funded Master's in data science ",
      personal_story_background: "My story\n\n\n\nmore",
      primary_field: " Machine Learning ",
      career_goals_text: "Lead climate research. Teach others.",
    })).toEqual({
      immediate_priority: "A funded Master's in data science",
      personal_story_background: "My story\n\nmore",
      target_fields_specializations: ["Machine Learning"],
      career_goals: ["Lead climate research. Teach others."],   // never split
    })
  })

  it("empty inputs become null or []", () => {
    expect(toProfileInput(EMPTY_DRAFT)).toEqual({
      immediate_priority: null, personal_story_background: null,
      target_fields_specializations: [], career_goals: [],
    })
  })
})

describe("draft comparison (Screen 11)", () => {
  it("compares normalized values", () => {
    expect(draftsEqual(ok, { ...ok, primary_field: "  Machine Learning  " })).toBe(true)
    expect(draftsEqual(ok, { ...ok, primary_field: "Biology" })).toBe(false)
    expect(draftsEqual(null, null)).toBe(true)
    expect(draftsEqual(ok, null)).toBe(false)
  })

  it("lists changed fields", () => {
    expect(changedFields(ok, { ...ok, immediate_priority: "A research internship abroad" }))
      .toEqual(["immediate_priority"])
    expect(changedFields(null, ok)).toEqual([])
  })
})
