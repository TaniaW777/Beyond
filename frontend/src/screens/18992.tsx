import React from "react"

import { AI_DISCLOSURE } from "../copy"
import { go } from "../navigation"
import { retryRun } from "../session/rerun"
import { useSession } from "../session/SessionContext"
import { STAGES, isPipelineRunning } from "../session/state"
import { PrimaryButton, SecondaryButton } from "../ui/report"
import { StageRows, errorText } from "./parts/analysis"
import { ReadOnlyAnswers } from "./parts/answers"

const assetPathPrefix = "./assets"
const imgBeyondWordmark = `${assetPathPrefix}/ad021.svg`
const imgLogOut = `${assetPathPrefix}/c723e.svg`
const imgMarker = `${assetPathPrefix}/e958e.svg`
const imgCircleAlert = `${assetPathPrefix}/d11dd.svg`
const imgRefreshCw = `${assetPathPrefix}/9e430.svg`
const imgPencil = `${assetPathPrefix}/86a21.svg`
const imgFileWarning = `${assetPathPrefix}/f5187.svg`

export default function Component12RecoverAndContinue({
  onNavigate = go,
}: {
  onNavigate?: (path: string) => void
}) {
  const { state, pipeline } = useSession()
  const running = isPipelineRunning(state)
  const failedStage = STAGES.find((s) => state.stages[s] === "failed")
  const error = (failedStage && state.stageErrors[failedStage]) || state.lastRun?.error
  const last = state.lastRun
  const problem = Boolean(error) || (last && last.outcome !== "succeeded")
  const title = !problem ? "Nothing needs recovering"
    : last?.outcome === "interrupted" ? "Your analysis was interrupted"
    : last?.outcome === "incomplete" ? "Your analysis couldn’t be completed"
    : "We couldn’t complete your analysis"
  const detail = !problem
    ? "Your last analysis didn’t report a problem. You can follow its progress on the analysis page."
    : [error ? errorText(error) : last?.outcome === "incomplete"
        ? "None of the opportunities found could be checked against their sources right now."
        : "The page was reloaded or closed before the analysis finished.",
       last?.restoredPrevious ? "Your earlier results are still available." : "",
       "Your answers are kept below; you don’t need to retype them."].filter(Boolean).join(" ")

  const retry = () => {
    if (retryRun(state, pipeline)) onNavigate("/analysis")
  }
  const edit = () => onNavigate(state.submitted ? "/edit-inputs" : "/start")

  return (
    <div
      className="bg-white content-stretch flex flex-col items-start relative size-full"
      data-node-id="27:18992"
      data-name="12 · Recover and continue"
    >
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex min-h-[104px] items-center flex-wrap justify-between gap-y-3 overflow-visible px-4 sm:px-6 md:px-[80px] py-4 lg:py-0 relative shrink w-full"
        data-node-id="27:18993"
        data-name="Beyond navigation"
      >
        <div
          className="h-[50.36px] relative shrink w-[130px]"
          data-node-id="27:18994"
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
          data-node-id="27:18995"
          data-name="Session navigation"
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18996"
           data-nav="/" role="link" tabIndex={0}>
            How it works
          </p>
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18997"
           data-nav="/guide" role="link" tabIndex={0}>
            Guidance
          </p>
          <div
            className="bg-[#e4e3dc] h-[20px] relative shrink w-px"
            data-node-id="27:18998"
            data-name="Divider"
          />
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[13px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18999"
          >
            Current session only
          </p>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-3 sm:px-[22px] relative rounded-[100px] shrink"
            data-node-id="27:19000"
            data-name="Action" data-action="end-session" role="button" tabIndex={0}
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
              data-node-id="27:19001"
            >
              End session
            </p>
            <div
              className="relative shrink size-[18px]"
              data-node-id="27:19441"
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
        data-node-id="27:19003"
        data-name="Session boundary"
      >
        <p
          className="font-['Inter:Regular'] font-normal relative shrink text-[#62625a]"
          data-node-id="27:19004"
        >
          No account needed. Inputs, reports, shortlist and chat are for this
          session only. Leaving or ending clears access.
        </p>
        <p
          className="font-['Inter:Medium'] font-medium relative shrink text-black"
          data-node-id="27:19005"
        
          hidden>
          Illustrative session · Maya Rao, fictional student
        </p>
      </div>
      <div
        className="content-stretch flex flex-col gap-4 sm:gap-[36px] items-start overflow-visible pb-[72px] pt-[48px] px-4 sm:px-6 md:px-[80px] relative shrink w-full"
        data-node-id="27:19006"
        data-name="Page content"
      >
        <div
          className="content-stretch flex items-end overflow-visible relative shrink w-full"
          data-node-id="27:19007"
          data-name="Page introduction"
        >
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-[16px] items-start min-w-0 overflow-visible relative"
            data-node-id="27:19008"
            data-name="Heading and context"
          >
            <div
              className="content-stretch flex gap-[10px] items-center flex-wrap overflow-visible relative shrink"
              data-node-id="27:19009"
              data-name="Journey label"
            >
              <div
                className="relative shrink size-[6px]"
                data-node-id="27:19010"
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
                data-node-id="27:19011"
              >
                12 / A PAUSE, NOT A DEAD END
              </p>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[1.13] min-w-0 not-italic relative shrink text-[32px] sm:text-[48px] text-black w-full"
              data-node-id="27:19012"
            >
              Your story is still here.
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] max-w-[950px] min-w-0 not-italic relative shrink text-[#62625a] text-[17px] w-full"
              data-node-id="27:19013"
            >
              {problem
                ? "Your analysis didn’t finish. Your answers are still here: try again, or change them first."
                : "Nothing needs recovering right now."}
            </p>
          </div>
        </div>
        <div
          className="bg-[#fff1ea] content-stretch flex gap-[14px] items-start flex-wrap overflow-visible p-3 sm:p-[20px] relative rounded-[8px] shrink w-full"
          data-node-id="27:19014"
          data-name="Guidance note"
        >
          <div
            className="relative shrink size-[20px]"
            data-node-id="27:19444"
            data-name="circle-alert"
          >
            <img
              alt=""
              className="absolute block inset-0 max-w-none size-full"
              src={imgCircleAlert}
            />
          </div>
          <div
            className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[5px] items-start min-w-0 not-italic overflow-visible relative"
            data-node-id="27:19016"
            data-name="Message"
          >
<p className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink text-[14px] text-black w-full" role={problem ? "alert" : undefined}>
  {title}
</p>
<p className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[13px] w-full">
  {detail}
</p>
</div>
        </div>
        <div
          className="content-stretch flex flex-col lg:flex-row gap-4 sm:gap-[64px] items-start flex-wrap overflow-visible relative shrink w-full"
          data-node-id="27:19019"
          data-name="Recovery layout"
        >
          <div
            className="content-stretch flex flex-col gap-3 sm:gap-3 sm:p-[24px] items-start overflow-visible relative shrink w-full lg:max-w-[340px]"
            data-node-id="27:19020"
            data-name="Recovery guidance"
          >
<div className="flex flex-col gap-[16px] w-full" data-name="Retry panel">
  <p className="font-['Inter:Medium'] font-medium leading-[1.3] text-[24px] text-black">
    {problem ? "Let’s get you moving again." : "Your analysis"}
  </p>
  <div className="flex flex-wrap gap-[12px]">
    <PrimaryButton onClick={retry} disabled={running}>{problem ? "Retry analysis" : "Run the analysis again"}</PrimaryButton>
    <SecondaryButton icon="pencil" onClick={edit}>Edit my answers</SecondaryButton>
  </div>
  <p className="font-['Inter:Regular'] font-normal leading-[1.65] text-[#62625a] text-[13px]" data-name="AI provider disclosure">{AI_DISCLOSURE}</p>
</div>
<div className="border border-[#e4e3dc] border-solid flex flex-col px-[24px] rounded-[16px] w-full" data-name="Interrupted analysis stages">
  <StageRows state={state} pipeline={pipeline} />
</div>
</div>
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-4 sm:gap-4 sm:p-[28px] items-start min-w-0 overflow-visible relative"
            data-node-id="27:19053"
            data-name="Retained questionnaire"
          >
            <div
              className="content-stretch flex items-center flex-wrap justify-between overflow-visible relative shrink w-full"
              data-node-id="27:19054"
              data-name="Retained form heading"
            >
              <p
                className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink text-[20px] text-black whitespace-normal sm:whitespace-nowrap"
                data-node-id="27:19055"
              >
                Review your five inputs
              </p>
              <div
                className="bg-[#f7f6f1] content-stretch flex items-start flex-wrap overflow-visible px-2 sm:px-[11px] py-[6px] relative rounded-[100px] shrink"
                data-node-id="27:19056"
                data-name="Status"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#292925] text-[12px] whitespace-normal sm:whitespace-nowrap"
                  data-node-id="27:19057"
                >
                  Current session · entries retained
                </p>
              </div>
            </div>
            <div
              className="content-stretch flex flex-col gap-4 sm:gap-[32px] items-start overflow-visible relative shrink w-full"
              data-node-id="27:19058"
              data-name="Five personalization inputs"
            >
<ReadOnlyAnswers draft={state.draft} />
</div>
            <div
              className="content-stretch flex gap-[14px] items-start flex-wrap overflow-visible relative shrink"
              data-node-id="27:19092"
              data-name="Retry actions"
            >
<PrimaryButton onClick={retry} disabled={running}>{problem ? "Retry analysis" : "Run the analysis again"}</PrimaryButton>
<SecondaryButton icon="pencil" onClick={edit}>Edit my answers</SecondaryButton>
</div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#62625a] text-[13px] w-full"
              data-node-id="27:19099"
            >
              Retrying uses the answers shown here. To change them first,
              choose Edit my answers. No CV is needed; no extra
              personalization questions are required.
            </p>
          </div>
        </div>
      </div>
      <div
        className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex font-normal items-start flex-wrap justify-between leading-[normal] overflow-visible px-4 sm:px-6 md:px-[80px] py-[28px] relative shrink text-[#62625a] w-full whitespace-normal sm:whitespace-nowrap"
        data-node-id="27:19100"
        data-name="Session footer"
      >
        <p
          className="font-['Lora:Italic'] italic relative shrink text-[15px]"
          data-node-id="27:19101"
        >
          A little clarity. A next step that feels like yours.
        </p>
        <p
          className="font-['Inter:Regular'] not-italic relative shrink text-[12px]"
          data-node-id="27:19102"
        >
          Beyond · No permanent profile or cross-session history
        </p>
      </div>
    </div>
  )
}
