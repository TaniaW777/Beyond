import React, { useEffect, useRef } from "react"

import { go } from "../navigation"
import { useSession } from "../session/SessionContext"
import { isPipelineRunning } from "../session/state"
import { OutcomeNote, StageRows } from "./parts/analysis"

const assetPathPrefix = "./assets"
const imgBeyondWordmark = `${assetPathPrefix}/ad021.svg`
const imgLogOut = `${assetPathPrefix}/c723e.svg`
const imgMarker = `${assetPathPrefix}/e958e.svg`
const imgOrbitMotif = `${assetPathPrefix}/c636d.svg`
const imgInfo = `${assetPathPrefix}/2e2a7.svg`
const imgPencil = `${assetPathPrefix}/86a21.svg`

export default function Component03AnalysisInProgress({
  onNavigate = go,
}: {
  onNavigate?: (path: string) => void
}) {
  const { state, pipeline } = useSession()
  const priority = (state.run || !state.submitted ? state.draft : state.submitted).immediate_priority.trim()

  // §10 row 03: when the profile analysis itself fails, recovery has the details
  const handled = useRef<unknown>(null)
  const profileError = state.stageErrors.profile
  useEffect(() => {
    if (profileError && !isPipelineRunning(state) && handled.current !== profileError) {
      handled.current = profileError
      onNavigate("/recover")
    }
  }, [profileError, state, onNavigate])

  return (
    <div
      className="bg-white content-stretch flex flex-col items-start relative size-full"
      data-node-id="27:17333"
      data-name="03 · Analysis in progress"
    >
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex min-h-[104px] items-center flex-wrap justify-between gap-y-3 overflow-visible px-4 sm:px-6 md:px-[80px] py-4 lg:py-0 relative shrink w-full"
        data-node-id="27:17334"
        data-name="Beyond navigation"
      >
        <div
          className="h-[50.36px] relative shrink w-[130px]"
          data-node-id="27:17335"
          data-name="Beyond wordmark"
        >
          <img
            alt=""
            className="absolute block inset-0 max-w-none size-full"
            src={imgBeyondWordmark}
          />
        </div>
        <div
          className="content-stretch flex gap-[28px] items-center flex-wrap overflow-visible relative shrink"
          data-node-id="27:17336"
          data-name="Session navigation"
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:17337"
           data-nav="/" role="link" tabIndex={0}>
            How it works
          </p>
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:17338"
           data-nav="/guide" role="link" tabIndex={0}>
            Guidance
          </p>
          <div
            className="bg-[#e4e3dc] h-[20px] relative shrink w-px"
            data-node-id="27:17339"
            data-name="Divider"
          />
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[13px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:17340"
          >
            Current session only
          </p>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-[22px] relative rounded-[100px] shrink"
            data-node-id="27:17341"
            data-name="Action" data-action="end-session" role="button" tabIndex={0}
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
              data-node-id="27:17342"
            >
              End session
            </p>
            <div
              className="relative shrink size-[18px]"
              data-node-id="27:19246"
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
        data-node-id="27:17344"
        data-name="Session boundary"
      >
        <p
          className="font-['Inter:Regular'] font-normal relative shrink text-[#62625a]"
          data-node-id="27:17345"
        >
          No account needed. Inputs, reports, shortlist and chat are for this
          session only. Leaving or ending clears access.
        </p>
        <p
          className="font-['Inter:Medium'] font-medium relative shrink text-black"
          data-node-id="27:17346"
          hidden
        >
          Illustrative session · Maya Rao, fictional student
        </p>
      </div>
      <div
        className="content-stretch flex flex-col gap-[36px] items-start overflow-visible pb-[72px] pt-[48px] px-4 sm:px-6 md:px-[80px] relative shrink w-full"
        data-node-id="27:17347"
        data-name="Page content"
      >
        <div
          className="content-stretch flex items-end overflow-visible relative shrink w-full"
          data-node-id="27:17348"
          data-name="Page introduction"
        >
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-[16px] items-start min-w-0 overflow-visible relative"
            data-node-id="27:17349"
            data-name="Heading and context"
          >
            <div
              className="content-stretch flex gap-[10px] items-center flex-wrap overflow-visible relative shrink"
              data-node-id="27:17350"
              data-name="Journey label"
            >
              <div
                className="relative shrink size-[6px]"
                data-node-id="27:17351"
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
                data-node-id="27:17352"
              >
                03 / MAKING SENSE OF YOUR DIRECTION
              </p>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[1.13] min-w-0 not-italic relative shrink text-[32px] sm:text-[48px] text-black w-full"
              data-node-id="27:17353"
            >
              Connecting your story to possibility.
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] max-w-[950px] min-w-0 not-italic relative shrink text-[#62625a] text-[17px] w-full"
              data-node-id="27:17354"
            >
              {priority
                ? `Your immediate priority is guiding the analysis: ${priority}`
                : "Your analysis starts from the answers you review and send."}
            </p>
          </div>
        </div>
        <div
          className="content-stretch flex gap-4 sm:gap-4 sm:gap-[64px] items-start flex-wrap overflow-visible relative shrink w-full"
          data-node-id="27:17355"
          data-name="Analysis layout"
        >
          <div
            className="border border-[#e4e3dc] border-solid content-stretch flex flex-col items-start overflow-visible p-[32px] relative rounded-[16px] shrink w-[780px]"
            data-node-id="27:17356"
            data-name="Analysis stages"
          >
<StageRows state={state} pipeline={pipeline} />
</div>
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-[26px] items-start min-w-0 overflow-visible relative"
            data-node-id="27:17389"
            data-name="While you wait"
          >
<OutcomeNote state={state} pipeline={pipeline} />
            <div
              className="h-[180px] relative shrink w-[320px]"
              data-node-id="27:17390"
              data-name="Orbit motif"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgOrbitMotif}
              />
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#292925] text-[15px] w-full"
              data-node-id="27:17394"
            >
              We’ll separate evidence from assumptions, and show what still
              needs checking. Recommendations are a starting point; providers
              decide eligibility, funding and admissions.
            </p>
            <div
              className="bg-[#fff5d9] content-stretch flex gap-[14px] items-start flex-wrap overflow-visible p-[20px] relative rounded-[8px] shrink w-full"
              data-node-id="27:17395"
              data-name="Guidance note"
             hidden>
              <div
                className="relative shrink size-[20px]"
                data-node-id="27:19249"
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
                data-node-id="27:17397"
                data-name="Message"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink text-[14px] text-black w-full"
                  data-node-id="27:17398"
                >
                  Stay in this session
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[13px] w-full"
                  data-node-id="27:17399"
                >
                  There’s no background delivery or saved progress after
                  leaving. Review each report before relying on it. This example
                  does not represent a live search.
                </p>
              </div>
            </div>
            <div
              className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-[22px] relative rounded-[100px] shrink"
              data-node-id="27:17400"
              data-name="Action"
              data-nav="/review" role="link" tabIndex={0}
            >
              <p
                className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
                data-node-id="27:17401"
              >
                Review my inputs
              </p>
              <div
                className="relative shrink size-[18px]"
                data-node-id="27:19252"
                data-name="pencil"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgPencil}
                />
              </div>
            </div>
          </div>
        </div>
      </div>
      <div
        className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex font-normal items-start flex-wrap justify-between leading-[normal] overflow-visible px-4 sm:px-6 md:px-[80px] py-[28px] relative shrink text-[#62625a] w-full whitespace-normal sm:whitespace-nowrap"
        data-node-id="27:17403"
        data-name="Session footer"
      >
        <p
          className="font-['Lora:Italic'] italic relative shrink text-[15px]"
          data-node-id="27:17404"
        >
          A little clarity. A next step that feels like yours.
        </p>
        <p
          className="font-['Inter:Regular'] not-italic relative shrink text-[12px]"
          data-node-id="27:17405"
        >
          Beyond · No permanent profile or cross-session history
        </p>
      </div>
    </div>
  )
}
