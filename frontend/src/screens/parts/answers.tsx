// The user's answers, read-only, in the Figma questionnaire boxes (Screens 02,
// 12). CV upload is deferred (decision D2): the CV box says so honestly.
import { type DraftField, type ProfileDraft, normalizeText } from "../../forms/profile"

const FIELDS: { field: DraftField; title: string; hint: string; minH: string }[] = [
  { field: "personal_story_background", title: "Tell Us Your Story", minH: "min-h-[160px]",
    hint: "Share your background, passions and interests, proudest achievements, values, desired impact, dreams and long-term aspirations. A few honest paragraphs are enough." },
  { field: "primary_field", title: "Primary Field of Interest", minH: "min-h-[58px]",
    hint: "Free text. For example: Machine Learning, Computational Biology, Environmental Policy, International Development or Sustainable Architecture." },
  { field: "career_goals_text", title: "Career Goals", minH: "min-h-[110px]",
    hint: "Think 10–15 years ahead: the roles, institutions or impact you would like to work toward. It’s okay if this changes." },
  { field: "immediate_priority", title: "Your Immediate Priority", minH: "min-h-[120px]",
    hint: "What is your primary objective right now? A funded Master’s in AI/ML/Data Science, a research internship, a startup accelerator or a leadership fellowship? This guides every report." },
]

export function CvUnavailable() {
  return (
    <div className="content-stretch flex flex-col gap-[12px] items-start overflow-visible relative shrink-0 w-full" data-name="Resume input">
      <div className="content-stretch flex items-start justify-between overflow-visible relative shrink-0 w-full" data-name="Field label">
        <p className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink-0 text-[18px] text-black whitespace-nowrap">Upload Your CV or Resume</p>
        <div className="bg-[#f7f6f1] content-stretch flex items-start overflow-visible px-[11px] py-[6px] relative rounded-[100px] shrink-0" data-name="Status">
          <p className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#292925] text-[12px] whitespace-nowrap">Optional</p>
        </div>
      </div>
      <p className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink-0 text-[#62625a] text-[13px] w-full">
        CV upload isn't available in this version. Your story and the answers below are enough to begin.
      </p>
      <div className="bg-[#f7f6f1] border border-[#e4e3dc] border-solid content-stretch flex flex-col gap-[6px] items-start overflow-visible p-[24px] relative rounded-[16px] shrink-0 w-full" data-name="Upload area" aria-disabled="true">
        <p className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink-0 text-[15px] text-black">No CV</p>
        <p className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[13px]">CV upload is coming later</p>
      </div>
    </div>
  )
}

export function ReadOnlyAnswers({ draft }: { draft: ProfileDraft }) {
  return (
    <div className="content-stretch flex flex-col gap-[32px] items-start overflow-visible relative shrink-0 w-full" data-name="Five personalization inputs"
      onClick={(e) => e.stopPropagation()}>
      <CvUnavailable />
      {FIELDS.map(({ field, title, hint, minH }) => {
        const value = normalizeText(draft[field])
        return (
          <div key={field} className="content-stretch flex flex-col gap-[10px] items-start overflow-visible relative shrink-0 w-full" data-name="Personalization field">
            <p className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink-0 text-[18px] text-black whitespace-nowrap">{title}</p>
            <p className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink-0 text-[#62625a] text-[13px] w-full">{hint}</p>
            <div className={`bg-white border border-[#e4e3dc] border-solid content-stretch flex flex-col items-start ${minH} overflow-visible p-[18px] relative rounded-[8px] shrink-0 w-full`} data-name="Text input">
              <p className={`[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink-0 ${value ? "text-[#292925]" : "text-[#62625a]"} text-[15px] w-full whitespace-pre-line`} data-answer={field}>
                {value ?? "Not provided"}
              </p>
            </div>
          </div>
        )
      })}
    </div>
  )
}

export { FIELDS as ANSWER_FIELDS }
