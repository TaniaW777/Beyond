import React from "react"

import { go } from "../navigation"
import { useSession } from "../session/SessionContext"
import { resultsView } from "../session/state"
import { PlanReport } from "./parts/plan"

const assetPathPrefix = "./assets"
const imgBeyondWordmark = `${assetPathPrefix}/ad021.svg`
const imgLogOut = `${assetPathPrefix}/c723e.svg`
const imgMarker = `${assetPathPrefix}/e958e.svg`
const imgDownload = `${assetPathPrefix}/21360.svg`
const imgInfo = `${assetPathPrefix}/2e2a7.svg`
const imgPencil = `${assetPathPrefix}/86a21.svg`
const imgArrowUpRight = `${assetPathPrefix}/d5a5d.svg`

export default function Component07YourStrategicActionPlan({
  onNavigate = go,
}: {
  onNavigate?: (path: string) => void
}) {
  const { state } = useSession()
  const view = resultsView(state)
  return (
    <div
      className="bg-white content-stretch flex flex-col items-start relative size-full"
      data-node-id="27:18160"
      data-name="07 · Your Strategic Action Plan"
    >
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex min-h-[104px] items-center flex-wrap justify-between gap-y-3 overflow-visible px-4 sm:px-6 md:px-[80px] py-4 lg:py-0 relative shrink w-full"
        data-node-id="27:18161"
        data-name="Beyond navigation"
      >
        <div
          className="h-[50.36px] relative shrink w-[130px]"
          data-node-id="27:18162"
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
          data-node-id="27:18163"
          data-name="Session navigation"
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18164"
           data-nav="/" role="link" tabIndex={0}>
            How it works
          </p>
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18165"
           data-nav="/guide" role="link" tabIndex={0}>
            Guidance
          </p>
          <div
            className="bg-[#e4e3dc] h-[20px] relative shrink w-px"
            data-node-id="27:18166"
            data-name="Divider"
          />
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[13px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18167"
          >
            Current session only
          </p>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-[22px] relative rounded-[100px] shrink"
            data-node-id="27:18168"
            data-name="Action" data-action="end-session" role="button" tabIndex={0}
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
              data-node-id="27:18169"
            >
              End session
            </p>
            <div
              className="relative shrink size-[18px]"
              data-node-id="27:19351"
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
        data-node-id="27:18171"
        data-name="Session boundary"
      >
        <p
          className="font-['Inter:Regular'] font-normal relative shrink text-[#62625a]"
          data-node-id="27:18172"
        >
          No account needed. Inputs, reports, shortlist and chat are for this
          session only. Leaving or ending clears access.
        </p>
        <p
          className="font-['Inter:Medium'] font-medium relative shrink text-black"
          data-node-id="27:18173"
        
          hidden>
          Illustrative session · Maya Rao, fictional student
        </p>
      </div>
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex gap-x-4 gap-y-0 lg:gap-x-[32px] items-start flex-wrap overflow-visible px-4 sm:px-6 md:px-[80px] relative shrink w-full"
        data-node-id="27:18174"
        data-name="Session report tabs"
      >
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18175"
          data-name="Report tab" data-nav="/profile" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18176"
          >
            Strategic analysis
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18177"
          data-name="Report tab" data-nav="/opportunities" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18178"
          >
            Opportunities
          </p>
        </div>
        <div
          className="border-[#fdbf2d] border-b-3 border-solid content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18179"
          data-name="Report tab" data-nav="/action-plan" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18180"
          >
            Action plan
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18181"
          data-name="Report tab" data-nav="/mission" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18182"
          >
            Weekly mission
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18183"
          data-name="Report tab" data-nav="/advisor" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18184"
          >
            Advisor
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18185"
          data-name="Report tab" data-nav="/guide" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18186"
          >
            Guide
          </p>
        </div>
      </div>
      <div
        className="content-stretch flex flex-col gap-[36px] items-start overflow-visible pb-[72px] pt-[48px] px-4 sm:px-6 md:px-[80px] relative shrink w-full"
        data-node-id="27:18187"
        data-name="Page content"
      >
        <div
          className="content-stretch flex gap-[40px] items-end overflow-visible relative shrink w-full"
          data-node-id="27:18188"
          data-name="Page introduction"
        >
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-[16px] items-start min-w-0 overflow-visible relative"
            data-node-id="27:18189"
            data-name="Heading and context"
          >
            <div
              className="content-stretch flex gap-[10px] items-center flex-wrap overflow-visible relative shrink"
              data-node-id="27:18190"
              data-name="Journey label"
            >
              <div
                className="relative shrink size-[6px]"
                data-node-id="27:18191"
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
                data-node-id="27:18192"
              >
                07 / FROM POSSIBILITY TO A PLAN
              </p>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[1.13] min-w-0 not-italic relative shrink text-[32px] sm:text-[48px] text-black w-full"
              data-node-id="27:18193"
            >
              Your Strategic Action Plan
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] max-w-[950px] min-w-0 not-italic relative shrink text-[#62625a] text-[17px] w-full"
              data-node-id="27:18194"
            >
              {view.plan
                ? "A plan for the next 30 days and 3–6 months, built from your analysis and the opportunities that were checked."
                : "Your action plan appears here once at least one opportunity has been checked."}
</p>
          </div>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-[22px] relative rounded-[100px] shrink"
            data-node-id="27:18195"
            data-name="Action"
          
            hidden>
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
              data-node-id="27:18196"
            >
              Download plan
            </p>
            <div
              className="relative shrink size-[18px]"
              data-node-id="27:19354"
              data-name="download"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgDownload}
              />
            </div>
          </div>
        </div>
        <div
          className="bg-[#fff5d9] content-stretch flex gap-[14px] items-start flex-wrap overflow-visible p-[20px] relative rounded-[8px] shrink w-full"
          data-node-id="27:18198"
          data-name="Guidance note"
        >
          <div
            className="relative shrink size-[20px]"
            data-node-id="27:19357"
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
            data-node-id="27:18200"
            data-name="Message"
          >
            <p
              className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink text-[14px] text-black w-full"
              data-node-id="27:18201"
            >
              A sequence, not a race
</p>
            <p
              className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[13px] w-full"
              data-node-id="27:18202"
            >
              Resolve requirements before investing in applications. Timings are relative to
              starting this plan, not a verified admissions calendar.
</p>
          </div>
        </div>
        <div
          className="content-stretch flex gap-4 sm:gap-4 sm:gap-[64px] items-start flex-wrap overflow-visible relative shrink w-full"
          data-node-id="27:18203"
          data-name="Report reading layout"
        >
<PlanReport plan={view.plan} isPrevious={Boolean(state.previous)} />
</div>
      </div>
      <div
        className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex font-normal items-start flex-wrap justify-between leading-[normal] overflow-visible px-4 sm:px-6 md:px-[80px] py-[28px] relative shrink text-[#62625a] w-full whitespace-normal sm:whitespace-nowrap"
        data-node-id="27:18372"
        data-name="Session footer"
      >
        <p
          className="font-['Lora:Italic'] italic relative shrink text-[15px]"
          data-node-id="27:18373"
        >
          A little clarity. A next step that feels like yours.
        </p>
        <p
          className="font-['Inter:Regular'] not-italic relative shrink text-[12px]"
          data-node-id="27:18374"
        >
          Beyond · No permanent profile or cross-session history
        </p>
      </div>
    </div>
  )
}
