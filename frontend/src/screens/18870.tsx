import React, { useEffect, useState } from "react"

import { AI_DISCLOSURE } from "../copy"
import { changedFields, validateDraft } from "../forms/profile"
import { go } from "../navigation"
import { startRun } from "../session/rerun"
import { useSession } from "../session/SessionContext"
import { isPipelineRunning } from "../session/state"
import { PrimaryButton } from "../ui/report"
import { EditableAnswers, ImpactPanel } from "./parts/edit"

const assetPathPrefix = "./assets"
const imgBeyondWordmark = `${assetPathPrefix}/ad021.svg`
const imgLogOut = `${assetPathPrefix}/c723e.svg`
const imgMarker = `${assetPathPrefix}/e958e.svg`
const imgInfo = `${assetPathPrefix}/2e2a7.svg`
const imgUndo2 = `${assetPathPrefix}/f5196.svg`
const imgFileText = `${assetPathPrefix}/ca835.svg`
const imgRefreshCw = `${assetPathPrefix}/9e430.svg`

export default function Component11EditInputsAndRegenerate({
  onNavigate = go,
}: {
  onNavigate?: (path: string) => void
}) {
  const { state, dispatch, pipeline } = useSession()
  const [attempted, setAttempted] = useState(false)
  const validation = validateDraft(state.draft)
  const changed = changedFields(state.submitted, state.draft)
  const running = isPipelineRunning(state)

  // §10 row 11: nothing submitted yet -> the questions start on Screen 01
  useEffect(() => {
    if (!state.submitted && !state.restoring) onNavigate("/start")
  }, [state.submitted, state.restoring, onNavigate])

  const regenerate = () => {
    setAttempted(true)
    if (!validation.valid || running) return
    if (startRun(state, pipeline)) onNavigate("/analysis")
  }
  const cancel = () => {
    dispatch({ type: "draft/reset_to_submitted" })
    onNavigate("/profile")
  }

  return (
    <div
      className="bg-white content-stretch flex flex-col items-start relative size-full"
      data-node-id="27:18870"
      data-name="11 · Edit inputs and regenerate"
    >
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex min-h-[104px] items-center flex-wrap justify-between gap-y-3 overflow-visible px-4 sm:px-6 md:px-[80px] py-4 lg:py-0 relative shrink w-full"
        data-node-id="27:18871"
        data-name="Beyond navigation"
      >
        <div
          className="h-[50.36px] relative shrink w-[130px]"
          data-node-id="27:18872"
          data-name="Beyond wordmark"
        >
          <img
            alt=""
            className="absolute block inset-0 max-w-none size-full"
            src={imgBeyondWordmark}
          />
        </div>
        <div
          className="content-stretch flex gap-4 sm:gap-4 sm:p-[28px] items-center flex-wrap overflow-visible relative shrink"
          data-node-id="27:18873"
          data-name="Session navigation"
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18874"
           data-nav="/" role="link" tabIndex={0}>
            How it works
          </p>
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18875"
           data-nav="/guide" role="link" tabIndex={0}>
            Guidance
          </p>
          <div
            className="bg-[#e4e3dc] h-[20px] relative shrink w-px"
            data-node-id="27:18876"
            data-name="Divider"
          />
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[13px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18877"
          >
            Current session only
          </p>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-3 sm:px-[22px] relative rounded-[100px] shrink"
            data-node-id="27:18878"
            data-name="Action" data-action="end-session" role="button" tabIndex={0}
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
              data-node-id="27:18879"
            >
              End session
            </p>
            <div
              className="relative shrink size-[18px]"
              data-node-id="27:19423"
              data-name="log-out"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgLogOut}
              />
            </div>
          </div>
        </div>
      </div>
      <div
        className="[word-break:break-word] bg-[#f7f6f1] content-stretch flex items-center flex-wrap justify-between leading-[normal] not-italic overflow-visible px-4 sm:px-6 md:px-[80px] py-[12px] relative shrink text-[12px] w-full whitespace-normal sm:whitespace-nowrap"
        data-node-id="27:18881"
        data-name="Session boundary"
      >
        <p
          className="font-['Inter:Regular'] font-normal relative shrink text-[#62625a]"
          data-node-id="27:18882"
        >
          No account needed. Inputs, reports, shortlist and chat are for this
          session only. Leaving or ending clears access.
        </p>
        <p
          className="font-['Inter:Medium'] font-medium relative shrink text-black"
          data-node-id="27:18883"
        
          hidden>
          Illustrative session · Maya Rao, fictional student
        </p>
      </div>
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex gap-x-4 gap-y-0 lg:gap-x-[32px] items-start flex-wrap overflow-visible px-4 sm:px-6 md:px-[80px] relative shrink w-full"
        data-node-id="27:18884"
        data-name="Session report tabs"
      >
        <div
          className="border-[#fdbf2d] border-b-3 border-solid content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18885"
          data-name="Report tab" data-nav="/profile" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18886"
          >
            Strategic analysis
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18887"
          data-name="Report tab" data-nav="/opportunities" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18888"
          >
            Opportunities
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18889"
          data-name="Report tab" data-nav="/action-plan" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18890"
          >
            Action plan
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18891"
          data-name="Report tab" data-nav="/mission" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18892"
          >
            Weekly mission
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18893"
          data-name="Report tab" data-nav="/advisor" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18894"
          >
            Advisor
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18895"
          data-name="Report tab" data-nav="/guide" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18896"
          >
            Guide
          </p>
        </div>
      </div>
      <div
        className="content-stretch flex flex-col gap-4 sm:gap-[36px] items-start overflow-visible pb-[72px] pt-[48px] px-4 sm:px-6 md:px-[80px] relative shrink w-full"
        data-node-id="27:18897"
        data-name="Page content"
      >
        <div
          className="content-stretch flex items-end overflow-visible relative shrink w-full"
          data-node-id="27:18898"
          data-name="Page introduction"
        >
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-[16px] items-start min-w-0 overflow-visible relative"
            data-node-id="27:18899"
            data-name="Heading and context"
          >
            <div
              className="content-stretch flex gap-[10px] items-center flex-wrap overflow-visible relative shrink"
              data-node-id="27:18900"
              data-name="Journey label"
            >
              <div
                className="relative shrink size-[6px]"
                data-node-id="27:18901"
                data-name="Marker"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgMarker}
                />
              </div>
              <p
                className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[#62625a] text-[11px] whitespace-normal sm:whitespace-nowrap"
                data-node-id="27:18902"
              >
                11 / YOUR DIRECTION CAN CHANGE
              </p>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[1.13] min-w-0 not-italic relative shrink text-[32px] sm:text-[48px] text-black w-full"
              data-node-id="27:18903"
            >
              A new priority. A new direction.
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] max-w-[950px] min-w-0 not-italic relative shrink text-[#62625a] text-[17px] w-full"
              data-node-id="27:18904"
            >
              Change any answer, then run a new analysis. Your current results stay
              available until the new analysis finishes successfully.
</p>
          </div>
        </div>
        <div
          className="bg-[#fff5d9] content-stretch flex gap-[14px] items-start flex-wrap overflow-visible p-3 sm:p-[20px] relative rounded-[8px] shrink w-full"
          data-node-id="27:18905"
          data-name="Guidance note"
        >
          <div
            className="relative shrink size-[20px]"
            data-node-id="27:19426"
            data-name="info"
          >
            <img
              alt=""
              className="absolute block inset-0 max-w-none size-full"
              src={imgInfo}
            />
          </div>
          <div
            className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[5px] items-start min-w-0 not-italic overflow-visible relative"
            data-node-id="27:18907"
            data-name="Message"
          >
            <p
              className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink text-[14px] text-black w-full"
              data-node-id="27:18908"
            >
              {changed.length ? "Inputs changed · your current results use your earlier answers" : "No changes yet"}
            </p>
            <p
              className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[13px] w-full"
              data-node-id="27:18909"
            >
              {changed.length
                ? "Regenerating runs the analysis, the opportunity search and the action plan again in one go. If it fails, your current results are kept."
                : "Edit an answer below to change the direction of your analysis."}
            </p>
          </div>
        </div>
        <div
          className="content-stretch flex flex-col lg:flex-row gap-4 sm:gap-[64px] items-start flex-wrap overflow-visible relative shrink w-full"
          data-node-id="27:18910"
          data-name="Edit layout"
        >
          <div
            className="content-stretch flex flex-col gap-3 sm:gap-3 sm:p-[24px] items-start overflow-visible relative shrink w-full lg:max-w-[340px]"
            data-node-id="27:18911"
            data-name="Change impact"
          >
<ImpactPanel draft={state.draft} submitted={state.submitted} onCancel={cancel} />
</div>
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-4 sm:gap-[32px] items-start min-w-0 overflow-visible relative"
            data-node-id="27:18943"
            data-name="Changed questionnaire"
          >
            <div
              className="content-stretch flex flex-col gap-4 sm:gap-[32px] items-start overflow-visible relative shrink w-full"
              data-node-id="27:18944"
              data-name="Five personalization inputs"
            >
<EditableAnswers draft={state.draft} submitted={state.submitted} dispatch={dispatch} validation={validation} showErrors={attempted} />
</div>
            <div
              className="bg-[#fff5d9] content-stretch flex gap-[14px] items-start flex-wrap overflow-visible p-3 sm:p-[20px] relative rounded-[8px] shrink w-full"
              data-node-id="27:18978"
              data-name="Guidance note"
            >
              <div
                className="relative shrink size-[20px]"
                data-node-id="27:19435"
                data-name="info"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgInfo}
                />
              </div>
              <div
                className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[5px] items-start min-w-0 not-italic overflow-visible relative"
                data-node-id="27:18980"
                data-name="Message"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink text-[14px] text-black w-full"
                  data-node-id="27:18981"
                >
                  How your data is used
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[13px] w-full"
                  data-node-id="27:18982"
                >
                  {AI_DISCLOSURE}
                </p>
              </div>
            </div>
            <div
              className="content-stretch flex gap-3 sm:p-[18px] items-center flex-wrap overflow-visible relative shrink w-full"
              data-node-id="27:18983"
              data-name="Regeneration actions"
            >
<PrimaryButton disabled={running || changed.length === 0} onClick={regenerate}>Regenerate analysis first</PrimaryButton>
<p className="font-['Inter:Regular'] font-normal leading-[1.5] text-[#62625a] text-[13px]">
  {running ? "An analysis is already running." : changed.length === 0 ? "Change an answer to regenerate." : "Opportunities and the plan are rebuilt in the same run."}
</p>
</div>
          </div>
        </div>
      </div>
      <div
        className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex font-normal items-start flex-wrap justify-between leading-[normal] overflow-visible px-4 sm:px-6 md:px-[80px] py-[28px] relative shrink text-[#62625a] w-full whitespace-normal sm:whitespace-nowrap"
        data-node-id="27:18988"
        data-name="Session footer"
      >
        <p
          className="font-['Lora:Italic'] italic relative shrink text-[15px]"
          data-node-id="27:18989"
        >
          A little clarity. A next step that feels like yours.
        </p>
        <p
          className="font-['Inter:Regular'] not-italic relative shrink text-[12px]"
          data-node-id="27:18990"
        >
          Beyond · No permanent profile or cross-session history
        </p>
      </div>
    </div>
  )
}
