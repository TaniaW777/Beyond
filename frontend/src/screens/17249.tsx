import React from "react"

import { AI_DISCLOSURE } from "../copy"
import { type DraftField, normalizeText, validateDraft } from "../forms/profile"
import { go } from "../navigation"
import { useSession } from "../session/SessionContext"
import { startRun } from "../session/rerun"
import { isPipelineRunning } from "../session/state"

const assetPathPrefix = "./assets"
const imgLearningTogether = `${assetPathPrefix}/b3005.png`
const imgBeyondWordmark = `${assetPathPrefix}/ad021.svg`
const imgLogOut = `${assetPathPrefix}/c723e.svg`
const imgMarker = `${assetPathPrefix}/e958e.svg`
const imgInfo = `${assetPathPrefix}/2e2a7.svg`
const imgCompass = `${assetPathPrefix}/3285c.svg`
const imgFileText = `${assetPathPrefix}/ca835.svg`
const imgArrowUpRight = `${assetPathPrefix}/d5a5d.svg`
const imgPencil = `${assetPathPrefix}/86a21.svg`

export default function Component02ReviewYourFiveInputs({
  onNavigate = go,
}: {
  onNavigate?: (path: string) => void
}) {
  const { state, pipeline } = useSession()
  const validation = validateDraft(state.draft)
  const running = isPipelineRunning(state)
  const empty = (Object.values(state.draft) as string[]).every((v) => normalizeText(v) === null)
  const canBegin = validation.valid && !running

  const answer = (field: DraftField) => normalizeText(state.draft[field])

  const begin = (event: React.MouseEvent) => {
    event.stopPropagation()
    if (!canBegin) return
    // R1: confirm first when this replaces earlier successful results
    if (startRun(state, pipeline)) onNavigate("/analysis")
  }

  const edit = (event: React.MouseEvent) => {
    event.stopPropagation()
    onNavigate("/start")
  }

  return (
    <div
      className="bg-white content-stretch flex flex-col items-start relative size-full"
      data-node-id="27:17249"
      data-name="02 · Review your five inputs"
    >
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex min-h-[104px] items-center flex-wrap justify-between gap-y-3 overflow-visible px-4 sm:px-6 md:px-[80px] py-4 lg:py-0 relative shrink w-full"
        data-node-id="27:17250"
        data-name="Beyond navigation"
      >
        <div
          className="h-[50.36px] relative shrink w-[130px]"
          data-node-id="27:17251"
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
          data-node-id="27:17252"
          data-name="Session navigation"
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:17253"
           data-nav="/" role="link" tabIndex={0}>
            How it works
          </p>
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:17254"
           data-nav="/guide" role="link" tabIndex={0}>
            Guidance
          </p>
          <div
            className="bg-[#e4e3dc] h-[20px] relative shrink w-px"
            data-node-id="27:17255"
            data-name="Divider"
          />
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[13px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:17256"
          >
            Current session only
          </p>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-3 sm:px-[22px] relative rounded-[100px] shrink"
            data-node-id="27:17257"
            data-name="Action" data-action="end-session" role="button" tabIndex={0}
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
              data-node-id="27:17258"
            >
              End session
            </p>
            <div
              className="relative shrink size-[18px]"
              data-node-id="27:19228"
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
        data-node-id="27:17260"
        data-name="Session boundary"
      >
        <p
          className="font-['Inter:Regular'] font-normal relative shrink text-[#62625a]"
          data-node-id="27:17261"
        >
          No account needed. Inputs, reports, shortlist and chat are for this
          session only. Leaving or ending clears access.
        </p>
        <p
          className="font-['Inter:Medium'] font-medium relative shrink text-black"
          data-node-id="27:17262"
          hidden
        >
          Illustrative session · Maya Rao, fictional student
        </p>
      </div>
      <div
        className="content-stretch flex flex-col gap-4 sm:gap-[36px] items-start overflow-visible pb-[72px] pt-[48px] px-4 sm:px-6 md:px-[80px] relative shrink w-full"
        data-node-id="27:17263"
        data-name="Page content"
      >
        <div
          className="content-stretch flex items-end overflow-visible relative shrink w-full"
          data-node-id="27:17264"
          data-name="Page introduction"
        >
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-[16px] items-start min-w-0 overflow-visible relative"
            data-node-id="27:17265"
            data-name="Heading and context"
          >
            <div
              className="content-stretch flex gap-[10px] items-center flex-wrap overflow-visible relative shrink"
              data-node-id="27:17266"
              data-name="Journey label"
            >
              <div
                className="relative shrink size-[6px]"
                data-node-id="27:17267"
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
                data-node-id="27:17268"
              >
                02 / READY WHEN YOU ARE
              </p>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[1.13] min-w-0 not-italic relative shrink text-[32px] sm:text-[48px] text-black w-full"
              data-node-id="27:17269"
            >
              Your next chapter starts here.
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] max-w-[950px] min-w-0 not-italic relative shrink text-[#62625a] text-[17px] w-full"
              data-node-id="27:17270"
            >
              Review your answers below. A clear immediate priority helps keep
              every recommendation relevant.
            </p>
          </div>
        </div>
        <div
          className="bg-[#fff5d9] content-stretch flex gap-[14px] items-start flex-wrap overflow-visible p-3 sm:p-[20px] relative rounded-[8px] shrink w-full"
          data-node-id="27:17271"
          data-name="Guidance note"
          hidden={!empty}
        >
          <div
            className="relative shrink size-[20px]"
            data-node-id="27:19231"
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
            data-node-id="27:17273"
            data-name="Message"
          >
            <p
              className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink text-[14px] text-black w-full"
              data-node-id="27:17274"
            >
              Nothing to review yet
            </p>
            <p
              className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[13px] w-full"
              data-node-id="27:17275"
            >
              Add your answers first. Use “Edit answers” to go back to the
              questions.
            </p>
          </div>
        </div>
        <div
          className="content-stretch flex flex-col lg:flex-row gap-4 sm:gap-[80px] items-start flex-wrap overflow-visible relative shrink w-full"
          data-node-id="27:17276"
          data-name="Review layout"
        >
          <div
            className="content-stretch flex flex-col gap-4 sm:gap-4 sm:p-[28px] items-start overflow-visible relative shrink w-full lg:max-w-[340px]"
            data-node-id="27:17277"
            data-name="Welcoming guidance"
          >
            <div
              className="bg-[#fff5d9] content-stretch flex flex-col gap-3 sm:p-[20px] items-start overflow-visible p-4 sm:p-[28px] relative rounded-[24px] shrink w-full"
              data-node-id="27:17278"
              data-name="Introduction panel"
            >
              <div
                className="relative shrink size-[30px]"
                data-node-id="27:19234"
                data-name="compass"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgCompass}
                />
              </div>
              <p
                className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 not-italic relative shrink text-[24px] text-black w-full"
                data-node-id="27:17280"
              >
                Your direction, in your words.
              </p>
              <p
                className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#292925] text-[15px] w-full"
                data-node-id="27:17281"
              >
                Check your answers before beginning. You can change any answer
                in this session.
              </p>
              <div
                className="bg-[#e4e3dc] h-px relative shrink w-full"
                data-node-id="27:17282"
                data-name="Divider"
              />
              <p
                className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#292925] text-[13px] w-full"
                data-node-id="27:17283"
              >
                Your immediate priority sets the direction: analysis →
                opportunities → action plan.
              </p>
            </div>
            <div
              className="h-[270px] relative rounded-[16px] shrink w-full max-w-[340px]"
              data-node-id="27:17284"
              data-name="Learning together"
            >
              <img
                alt=""
                className="absolute inset-0 max-w-none object-cover pointer-events-none rounded-[16px] size-full"
                src={imgLearningTogether}
              />
            </div>
            <p
              className="[word-break:break-word] font-['Lora:Italic'] font-normal italic leading-[1.5] min-w-0 relative shrink text-[#62625a] text-[20px] w-full"
              data-node-id="27:17285"
            >
              No perfect plan required.
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#62625a] text-[13px] w-full"
              data-node-id="27:17286"
            >
              There’s no account and no saved progress for a later visit. Keep
              this session open while exploring. Copy anything you want to
              keep before ending.
            </p>
          </div>
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-4 sm:gap-[32px] items-start min-w-0 overflow-visible relative"
            data-node-id="27:17287"
            data-name="Completed questionnaire"
          >
            <div
              className="content-stretch flex flex-col gap-4 sm:gap-[32px] items-start overflow-visible relative shrink w-full"
              data-node-id="27:17288"
              data-name="Five personalization inputs"
              onClick={(e) => e.stopPropagation()}
            >
              <div
                className="content-stretch flex flex-col gap-[12px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:17289"
                data-name="Resume input"
              >
                <div
                  className="content-stretch flex items-start flex-wrap justify-between overflow-visible relative shrink w-full"
                  data-node-id="27:17290"
                  data-name="Field label"
                >
                  <p
                    className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink text-[18px] text-black whitespace-normal sm:whitespace-nowrap"
                    data-node-id="27:17291"
                  >
                    Upload Your CV or Resume
                  </p>
                  <div
                    className="bg-[#f7f6f1] content-stretch flex items-start flex-wrap overflow-visible px-2 sm:px-[11px] py-[6px] relative rounded-[100px] shrink"
                    data-node-id="27:17292"
                    data-name="Status"
                  >
                    <p
                      className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#292925] text-[12px] whitespace-normal sm:whitespace-nowrap"
                      data-node-id="27:17293"
                    >
                      Optional
                    </p>
                  </div>
                </div>
                <p
                  className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink text-[#62625a] text-[13px] w-full"
                  data-node-id="27:17294"
                >
                  CV upload isn't available in this version. Your story and the
                  answers below are enough to begin.
                </p>
                <div
                  className="bg-[#f7f6f1] border border-[#e4e3dc] border-solid content-stretch flex flex-col gap-[14px] items-start overflow-visible p-3 sm:p-[24px] relative rounded-[16px] shrink w-full"
                  data-node-id="27:17295"
                  data-name="Upload area"
                  aria-disabled="true"
                >
                  <div
                    className="relative shrink size-[28px]"
                    data-node-id="27:19237"
                    data-name="file-text"
                  >
                    <img
                      alt=""
                      className="absolute block inset-0 max-w-none size-full"
                      src={imgFileText}
                    />
                  </div>
                  <p
                    className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink text-[15px] text-black whitespace-normal sm:whitespace-nowrap"
                    data-node-id="27:17297"
                  >
                    No CV
                  </p>
                  <p
                    className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[13px] whitespace-normal sm:whitespace-nowrap"
                    data-node-id="27:17298"
                  >
                    CV upload is coming later
                  </p>
                  <div
                    className="[word-break:break-word] content-stretch flex font-['Inter:Semi_Bold'] font-semibold gap-3 sm:gap-3 sm:p-[24px] items-start flex-wrap leading-[normal] not-italic overflow-visible relative shrink text-[13px] text-black whitespace-normal sm:whitespace-nowrap"
                    data-node-id="27:17299"
                    data-name="File actions"
                    hidden
                  >
                    <p className="relative shrink" data-node-id="27:17300">
                      Replace file
                    </p>
                    <p className="relative shrink" data-node-id="27:17301">
                      Remove
                    </p>
                  </div>
                </div>
              </div>
              <div
                className="content-stretch flex flex-col gap-[10px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:17302"
                data-name="Personalization field"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink text-[18px] text-black whitespace-normal sm:whitespace-nowrap"
                  data-node-id="27:17303"
                >
                  Tell Us Your Story
                </p>
                <p
                  className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#62625a] text-[13px] w-full"
                  data-node-id="27:17304"
                >
                  Share your background, passions and interests, proudest
                  achievements, values, desired impact, dreams and long-term
                  aspirations. A few honest paragraphs are enough.
                </p>
                <div
                  className="bg-white border border-[#e4e3dc] border-solid content-stretch flex flex-col items-start min-h-[160px] overflow-visible p-3 sm:p-[18px] relative rounded-[8px] shrink w-full"
                  data-node-id="27:17305"
                  data-name="Text input"
                >
                  <p
                    className={`[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink ${answer("personal_story_background") ? "text-[#292925]" : "text-[#62625a]"} text-[15px] w-full whitespace-pre-line`}
                    data-node-id="27:17306"
                    data-answer="personal_story_background"
                  >
                    {answer("personal_story_background") ?? "Not provided"}
                  </p>
                </div>
              </div>
              <div
                className="content-stretch flex flex-col gap-[10px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:17307"
                data-name="Personalization field"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink text-[18px] text-black whitespace-normal sm:whitespace-nowrap"
                  data-node-id="27:17308"
                >
                  Primary Field of Interest
                </p>
                <p
                  className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#62625a] text-[13px] w-full"
                  data-node-id="27:17309"
                >
                  Free text. For example: Machine Learning, Computational
                  Biology, Environmental Policy, International Development or
                  Sustainable Architecture.
                </p>
                <div
                  className="bg-white border border-[#e4e3dc] border-solid content-stretch flex flex-col items-start min-h-[58px] overflow-visible p-3 sm:p-[18px] relative rounded-[8px] shrink w-full"
                  data-node-id="27:17310"
                  data-name="Text input"
                >
                  <p
                    className={`[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink ${answer("primary_field") ? "text-[#292925]" : "text-[#62625a]"} text-[15px] w-full whitespace-pre-line`}
                    data-node-id="27:17311"
                    data-answer="primary_field"
                  >
                    {answer("primary_field") ?? "Not provided"}
                  </p>
                </div>
              </div>
              <div
                className="content-stretch flex flex-col gap-[10px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:17312"
                data-name="Personalization field"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink text-[18px] text-black whitespace-normal sm:whitespace-nowrap"
                  data-node-id="27:17313"
                >
                  Career Goals
                </p>
                <p
                  className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#62625a] text-[13px] w-full"
                  data-node-id="27:17314"
                >
                  Think 10–15 years ahead: the roles, institutions or impact you
                  would like to work toward. It’s okay if this changes.
                </p>
                <div
                  className="bg-white border border-[#e4e3dc] border-solid content-stretch flex flex-col items-start min-h-[110px] overflow-visible p-3 sm:p-[18px] relative rounded-[8px] shrink w-full"
                  data-node-id="27:17315"
                  data-name="Text input"
                >
                  <p
                    className={`[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink ${answer("career_goals_text") ? "text-[#292925]" : "text-[#62625a]"} text-[15px] w-full whitespace-pre-line`}
                    data-node-id="27:17316"
                    data-answer="career_goals_text"
                  >
                    {answer("career_goals_text") ?? "Not provided"}
                  </p>
                </div>
              </div>
              <div
                className="content-stretch flex flex-col gap-[10px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:17317"
                data-name="Personalization field"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink text-[18px] text-black whitespace-normal sm:whitespace-nowrap"
                  data-node-id="27:17318"
                >
                  Your Immediate Priority
                </p>
                <p
                  className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#62625a] text-[13px] w-full"
                  data-node-id="27:17319"
                >
                  What is your primary objective right now? A funded Master’s in
                  AI/ML/Data Science, a research internship, a startup
                  accelerator or a leadership fellowship? This guides every
                  report.
                </p>
                <div
                  className="bg-white border border-[#e4e3dc] border-solid content-stretch flex flex-col items-start min-h-[120px] overflow-visible p-3 sm:p-[18px] relative rounded-[8px] shrink w-full"
                  data-node-id="27:17320"
                  data-name="Text input"
                >
                  <p
                    className={`[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink ${answer("immediate_priority") ? "text-[#292925]" : "text-[#62625a]"} text-[15px] w-full whitespace-pre-line`}
                    data-node-id="27:17321"
                    data-answer="immediate_priority"
                  >
                    {answer("immediate_priority") ?? "Not provided"}
                  </p>
                </div>
              </div>
            </div>
            <div
              className="content-stretch flex gap-[16px] items-start flex-wrap overflow-visible relative shrink"
              data-node-id="27:17322"
              data-name="Review actions"
            >
              <button
                type="button"
                className="bg-[#fdbf2d] content-stretch cursor-pointer disabled:cursor-not-allowed disabled:opacity-50 flex focus-visible:outline-2 focus-visible:outline-[#292925] focus-visible:outline-offset-2 gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-3 sm:px-[22px] relative rounded-[100px] shrink"
                data-node-id="27:17323"
                data-name="Action"
                disabled={!canBegin}
                onClick={begin}
              >
                <p
                  className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
                  data-node-id="27:17324"
                >
                  Begin analysis
                </p>
                <div
                  className="relative shrink size-[18px]"
                  data-node-id="27:19240"
                  data-name="arrow-up-right"
                >
                  <img
                    alt=""
                    className="absolute block inset-0 max-w-none size-full"
                    src={imgArrowUpRight}
                  />
                </div>
              </button>
              <button
                type="button"
                className="bg-white border border-[#e4e3dc] border-solid content-stretch cursor-pointer flex focus-visible:outline-2 focus-visible:outline-[#292925] focus-visible:outline-offset-2 gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-3 sm:px-[22px] relative rounded-[100px] shrink"
                data-node-id="27:17326"
                data-name="Action"
                onClick={edit}
              >
                <p
                  className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
                  data-node-id="27:17327"
                >
                  Edit answers
                </p>
                <div
                  className="relative shrink size-[18px]"
                  data-node-id="27:19243"
                  data-name="pencil"
                >
                  <img
                    alt=""
                    className="absolute block inset-0 max-w-none size-full"
                    src={imgPencil}
                  />
                </div>
              </button>
            </div>
            {!validation.valid && !empty && Object.values(validation.errors).map((message) => (
              <p
                key={message}
                className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[1.65] not-italic relative shrink text-[#292925] text-[13px] w-full"
                role="alert"
              >
                {message}
              </p>
            ))}
            {validation.valid && validation.notices.map((notice) => (
              <p
                key={notice}
                className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink text-[#62625a] text-[13px] w-full"
              >
                {notice}
              </p>
            ))}
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink text-[#62625a] text-[13px] w-full"
              data-name="AI provider disclosure"
            >
              {AI_DISCLOSURE}
            </p>
          </div>
        </div>
      </div>
      <div
        className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex font-normal items-start flex-wrap justify-between leading-[normal] overflow-visible px-4 sm:px-6 md:px-[80px] py-[28px] relative shrink text-[#62625a] w-full whitespace-normal sm:whitespace-nowrap"
        data-node-id="27:17329"
        data-name="Session footer"
      >
        <p
          className="font-['Lora:Italic'] italic relative shrink text-[15px]"
          data-node-id="27:17330"
        >
          A little clarity. A next step that feels like yours.
        </p>
        <p
          className="font-['Inter:Regular'] not-italic relative shrink text-[12px]"
          data-node-id="27:17331"
        >
          Beyond · No permanent profile or cross-session history
        </p>
      </div>
    </div>
  )
}
