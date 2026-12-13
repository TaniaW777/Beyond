// Screen 11 Edit (F12): editable answers, what changed, and a real regeneration.
import type { Dispatch } from "react"

import { type DraftField, type DraftValidation, type ProfileDraft, changedFields } from "../../forms/profile"
import type { Action } from "../../session/state"
import { CvUnavailable, ANSWER_FIELDS } from "./answers"

export function EditableAnswers({ draft, submitted, dispatch, validation, showErrors }: {
  draft: ProfileDraft; submitted: ProfileDraft | null; dispatch: Dispatch<Action>
  validation: DraftValidation; showErrors: boolean
}) {
  const changed = new Set<DraftField>(changedFields(submitted, draft))
  return (
    <div className="content-stretch flex flex-col gap-[32px] items-start overflow-visible relative shrink-0 w-full" data-name="Five personalization inputs"
      onClick={(e) => e.stopPropagation()}>
      <CvUnavailable />
      {ANSWER_FIELDS.map(({ field, title, hint, minH }) => {
        const error = showErrors ? validation.errors[field] : undefined
        return (
          <div key={field} className="content-stretch flex flex-col gap-[10px] items-start overflow-visible relative shrink-0 w-full" data-name="Personalization field">
            <div className="flex gap-[12px] items-center">
              <p className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink-0 text-[18px] text-black whitespace-nowrap">{title}</p>
              {changed.has(field) && (
                <span className="bg-[#fff5d9] font-['Inter:Regular'] font-normal leading-[normal] px-[11px] py-[6px] rounded-[100px] text-[#292925] text-[12px]" data-name="Status">Changed</span>
              )}
            </div>
            <p className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink-0 text-[#62625a] text-[13px] w-full">{hint}</p>
            <div className={`bg-white border border-[#e4e3dc] border-solid content-stretch flex flex-col focus-within:border-[#292925] items-start ${minH} overflow-visible p-[18px] relative rounded-[8px] shrink-0 w-full`} data-name="Text input">
              <textarea
                aria-label={title}
                aria-invalid={error ? true : undefined}
                className="bg-transparent field-sizing-content font-['Inter:Regular'] font-normal leading-[1.65] outline-none placeholder:text-[#62625a] resize-none text-[#292925] text-[15px] w-full"
                value={draft[field]}
                placeholder="Not provided"
                onChange={(e) => dispatch({ type: "draft/set", field, value: e.target.value })}
              />
            </div>
            {error && (
              <p className="font-['Inter:Medium'] font-medium leading-[1.65] text-[#292925] text-[13px] w-full" role="alert">{error}</p>
            )}
          </div>
        )
      })}
    </div>
  )
}

const DEPENDENTS = ["Strategic Profile Analysis", "Opportunity Scout Report", "Strategic Action Plan"]

export function ImpactPanel({ draft, submitted, onCancel }: {
  draft: ProfileDraft; submitted: ProfileDraft | null; onCancel: () => void
}) {
  const changed = changedFields(submitted, draft)
  const priorityChanged = changed.includes("immediate_priority")
  return (
    <div className="flex flex-col gap-[24px] w-full" data-name="Change impact">
      <div className="border border-[#e4e3dc] border-solid flex flex-col gap-[14px] p-[24px] rounded-[16px] w-full" data-name="Priority comparison">
        <p className="font-['Inter:Medium'] font-medium text-[18px] text-black">What’s changing?</p>
        <div className="flex flex-col gap-[6px]">
          <p className="font-['Inter:Semi_Bold'] font-semibold text-[13px] text-black">{priorityChanged ? "Previous priority · no longer current" : "Current priority"}</p>
          <p className="font-['Inter:Regular'] font-normal leading-[1.65] text-[#62625a] text-[15px]">{submitted?.immediate_priority || "Not set"}</p>
        </div>
        {priorityChanged && (
          <div className="flex flex-col gap-[6px]">
            <p className="font-['Inter:Semi_Bold'] font-semibold text-[13px] text-black">New priority · your edit</p>
            <p className="font-['Inter:Regular'] font-normal leading-[1.65] text-[#292925] text-[15px]">{draft.immediate_priority || "Not set"}</p>
          </div>
        )}
        <p className="font-['Inter:Regular'] font-normal leading-[1.65] text-[#62625a] text-[13px]">
          {changed.length === 0 ? "No answers changed yet." : `${changed.length} ${changed.length === 1 ? "answer" : "answers"} changed.`}
        </p>
      </div>
      <div className="flex flex-col w-full" data-name="Regeneration dependency">
        <p className="font-['Inter:Medium'] font-medium pb-[8px] text-[18px] text-black">Regenerated together</p>
        {DEPENDENTS.map((name, i) => (
          <div key={name} className="border-[#e4e3dc] border-b border-solid flex items-center justify-between py-[14px]" data-name="Dependent report">
            <p className="font-['Inter:Regular'] font-normal text-[15px] text-black">{`${i + 1}. ${name}`}</p>
            <p className="font-['Inter:Regular'] font-normal text-[#62625a] text-[13px]">{changed.length ? "Out of date · regenerate" : "Up to date"}</p>
          </div>
        ))}
        <div className="flex items-center justify-between py-[14px]" data-name="Dependent report">
          <p className="font-['Inter:Regular'] font-normal text-[15px] text-black">4. Weekly Mission Report</p>
          <p className="font-['Inter:Regular'] font-normal text-[#62625a] text-[13px]">Not available in this version</p>
        </div>
      </div>
      <p className="font-['Inter:Regular'] font-normal leading-[1.65] text-[#62625a] text-[13px]">
        Your current results stay available until the new analysis finishes successfully.
      </p>
      <button type="button" disabled={changed.length === 0}
        className="bg-white border border-[#e4e3dc] border-solid cursor-pointer disabled:cursor-not-allowed disabled:opacity-50 flex font-['Inter:Semi_Bold'] font-semibold gap-[12px] h-[52px] items-center px-[22px] rounded-[100px] text-[14px] text-black w-fit"
        onClick={(e) => { e.stopPropagation(); onCancel() }}>
        Cancel input changes
        <img alt="" className="size-[18px]" src="./assets/f5196.svg" />
      </button>
    </div>
  )
}
