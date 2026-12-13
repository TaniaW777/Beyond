import React from "react"

import { go } from "../navigation"
import { useSession } from "../session/SessionContext"
import { resultsView } from "../session/state"
import { PrimaryButton, SecondaryButton, two } from "../ui/report"
import { DetailReport, StaleDetail, detailParams, findEntry } from "./parts/detail"

const assetPathPrefix = "./assets"
const imgBeyondWordmark = `${assetPathPrefix}/ad021.svg`
const imgLogOut = `${assetPathPrefix}/c723e.svg`
const imgMarker = `${assetPathPrefix}/e958e.svg`
const imgArrowLeft = `${assetPathPrefix}/f3755.svg`
const imgBookmark = `${assetPathPrefix}/739ca.svg`
const imgInfo = `${assetPathPrefix}/2e2a7.svg`
const imgPencil = `${assetPathPrefix}/86a21.svg`
const imgExternalLink = `${assetPathPrefix}/2db75.svg`
const imgArrowUpRight = `${assetPathPrefix}/d5a5d.svg`

export default function Component06OpportunityDetail({
  onNavigate = go,
}: {
  onNavigate?: (path: string) => void
}) {
  const { state, dispatch } = useSession()
  const view = resultsView(state)
  const { id, g } = detailParams(window.location.search)
  // §7.7: the link must name the current generation and a report entry
  const entry = g === state.generation || (state.previous && g !== null) ? findEntry(view.report?.entries, id) : null
  const total = view.report?.entries.length ?? 0
  const shortlisted = Boolean(entry?.candidate_id && state.shortlist.includes(entry.candidate_id))
  return (
    <div
      className="bg-white content-stretch flex flex-col items-start relative size-full"
      data-node-id="27:17993"
      data-name="06 · Opportunity detail"
    >
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex min-h-[104px] items-center flex-wrap justify-between gap-y-3 overflow-visible px-4 sm:px-6 md:px-[80px] py-4 lg:py-0 relative shrink w-full"
        data-node-id="27:17994"
        data-name="Beyond navigation"
      >
        <div
          className="h-[50.36px] relative shrink w-[130px]"
          data-node-id="27:17995"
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
          data-node-id="27:17996"
          data-name="Session navigation"
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:17997"
           data-nav="/" role="link" tabIndex={0}>
            How it works
          </p>
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:17998"
           data-nav="/guide" role="link" tabIndex={0}>
            Guidance
          </p>
          <div
            className="bg-[#e4e3dc] h-[20px] relative shrink w-px"
            data-node-id="27:17999"
            data-name="Divider"
          />
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[13px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18000"
          >
            Current session only
          </p>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-[22px] relative rounded-[100px] shrink"
            data-node-id="27:18001"
            data-name="Action" data-action="end-session" role="button" tabIndex={0}
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
              data-node-id="27:18002"
            >
              End session
            </p>
            <div
              className="relative shrink size-[18px]"
              data-node-id="27:19330"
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
        data-node-id="27:18004"
        data-name="Session boundary"
      >
        <p
          className="font-['Inter:Regular'] font-normal relative shrink text-[#62625a]"
          data-node-id="27:18005"
        >
          No account needed. Inputs, reports, shortlist and chat are for this
          session only. Leaving or ending clears access.
        </p>
        <p
          className="font-['Inter:Medium'] font-medium relative shrink text-black"
          data-node-id="27:18006"
        
          hidden>
          Illustrative session · Maya Rao, fictional student
        </p>
      </div>
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex gap-x-4 gap-y-0 lg:gap-x-[32px] items-start flex-wrap overflow-visible px-4 sm:px-6 md:px-[80px] relative shrink w-full"
        data-node-id="27:18007"
        data-name="Session report tabs"
      >
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18008"
          data-name="Report tab" data-nav="/profile" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18009"
          >
            Strategic analysis
          </p>
        </div>
        <div
          className="border-[#fdbf2d] border-b-3 border-solid content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18010"
          data-name="Report tab" data-nav="/opportunities" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18011"
          >
            Opportunities
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18012"
          data-name="Report tab" data-nav="/action-plan" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18013"
          >
            Action plan
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18014"
          data-name="Report tab" data-nav="/mission" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18015"
          >
            Weekly mission
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18016"
          data-name="Report tab" data-nav="/advisor" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18017"
          >
            Advisor
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18018"
          data-name="Report tab" data-nav="/guide" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18019"
          >
            Guide
          </p>
        </div>
      </div>
      <div
        className="content-stretch flex flex-col gap-[36px] items-start overflow-visible pb-[72px] pt-[48px] px-4 sm:px-6 md:px-[80px] relative shrink w-full"
        data-node-id="27:18020"
        data-name="Page content"
      >
        <div
          className="content-stretch flex items-end overflow-visible relative shrink w-full"
          data-node-id="27:18021"
          data-name="Page introduction"
        >
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-[16px] items-start min-w-0 overflow-visible relative"
            data-node-id="27:18022"
            data-name="Heading and context"
          >
            <div
              className="content-stretch flex gap-[10px] items-center flex-wrap overflow-visible relative shrink"
              data-node-id="27:18023"
              data-name="Journey label"
            >
              <div
                className="relative shrink size-[6px]"
                data-node-id="27:18024"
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
                data-node-id="27:18025"
              >
                {entry ? `06 / A CLOSER LOOK · OPPORTUNITY ${two(entry.rank)} OF ${two(total)}` : "06 / A CLOSER LOOK"}
              </p>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[1.13] min-w-0 not-italic relative shrink text-[32px] sm:text-[48px] text-black w-full"
              data-node-id="27:18026"
            >
              {entry ? entry.name : "Opportunity not found"}
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] max-w-[950px] min-w-0 not-italic relative shrink text-[#62625a] text-[17px] w-full"
              data-node-id="27:18027"
            >
              {entry
                ? [entry.organization, entry.source_url ? "checked against its own source" : "no source link"].filter(Boolean).join(" · ")
                : "This opportunity isn’t part of your current report."}
</p>
          </div>
        </div>
        <div
          className="content-stretch flex items-center flex-wrap justify-between overflow-visible relative shrink w-full"
          data-node-id="27:18028"
          data-name="Opportunity actions"
        >
          <div
            className="content-stretch flex gap-[12px] items-start flex-wrap overflow-visible relative shrink"
            data-node-id="27:18029"
            data-name="Opportunity metadata"
          >
{entry && (
  <>
    <div className="bg-[#fff5d9] content-stretch flex items-start flex-wrap overflow-visible px-[11px] py-[6px] relative rounded-[100px] shrink" data-name="Status">
      <p className="font-['Inter:Regular'] font-normal leading-[normal] text-[#292925] text-[12px] whitespace-normal sm:whitespace-nowrap">{entry.priority_label}</p>
    </div>
    <div className="bg-[#f7f6f1] content-stretch flex items-start flex-wrap overflow-visible px-[11px] py-[6px] relative rounded-[100px] shrink" data-name="Status">
      <p className="font-['Inter:Regular'] font-normal leading-[normal] text-[#292925] text-[12px] whitespace-normal sm:whitespace-nowrap">{`eligibility: ${entry.eligibility_status.replace(/_/g, " ")}`}</p>
    </div>
  </>
)}
</div>
          <div
            className="content-stretch flex gap-[12px] items-start flex-wrap overflow-visible relative shrink"
            data-node-id="27:18034"
            data-name="Session actions"
          >
<SecondaryButton onClick={() => onNavigate("/opportunities")}>Back to your opportunities</SecondaryButton>
{entry?.candidate_id && (
  <PrimaryButton icon="none" onClick={() => dispatch({ type: "shortlist/toggle", candidateId: entry.candidate_id! })}>
    {shortlisted ? "Remove from shortlist" : "Shortlist for this session"}
  </PrimaryButton>
)}
</div>
        </div>
        <div
          className="bg-[#fff5d9] content-stretch flex gap-[14px] items-start flex-wrap overflow-visible p-[20px] relative rounded-[8px] shrink w-full"
          data-node-id="27:18041"
          data-name="Guidance note"
        >
          <div
            className="relative shrink size-[20px]"
            data-node-id="27:19339"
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
            data-node-id="27:18043"
            data-name="Message"
          >
            <p
              className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink text-[14px] text-black w-full"
              data-node-id="27:18044"
            >
              {entry ? `Checked: ${entry.funding.status === "verified" ? "funding confirmed on the source" : "some details could not be confirmed"}` : "Nothing to show"}
</p>
            <p
              className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[13px] w-full"
              data-node-id="27:18045"
            >
              {entry
                ? "What couldn’t be confirmed stays marked as unknown. Confirm eligibility, funding and the deadline with the provider before applying."
                : "Open an opportunity from your report to see its details."}
</p>
          </div>
        </div>
        <div
          className="content-stretch flex gap-4 sm:gap-4 sm:gap-[64px] items-start flex-wrap overflow-visible relative shrink w-full"
          data-node-id="27:18046"
          data-name="Report reading layout"
        >
{entry ? <DetailReport e={entry} /> : <StaleDetail />}
</div>
      </div>
      <div
        className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex font-normal items-start flex-wrap justify-between leading-[normal] overflow-visible px-4 sm:px-6 md:px-[80px] py-[28px] relative shrink text-[#62625a] w-full whitespace-normal sm:whitespace-nowrap"
        data-node-id="27:18156"
        data-name="Session footer"
      >
        <p
          className="font-['Lora:Italic'] italic relative shrink text-[15px]"
          data-node-id="27:18157"
        >
          A little clarity. A next step that feels like yours.
        </p>
        <p
          className="font-['Inter:Regular'] not-italic relative shrink text-[12px]"
          data-node-id="27:18158"
        >
          Beyond · No permanent profile or cross-session history
        </p>
      </div>
    </div>
  )
}
