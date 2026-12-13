import React, { useState } from "react"

import { AI_DISCLOSURE } from "../copy"
import { validateDraft } from "../forms/profile"
import { go } from "../navigation"
import { useSession } from "../session/SessionContext"

const assetPathPrefix = "./assets"
const imgLearningTogether = `${assetPathPrefix}/b3005.png`
const imgBeyondWordmark = `${assetPathPrefix}/ad021.svg`
const imgLogOut = `${assetPathPrefix}/c723e.svg`
const imgMarker = `${assetPathPrefix}/e958e.svg`
const imgCompass = `${assetPathPrefix}/3285c.svg`
const imgUpload = `${assetPathPrefix}/466a9.svg`
const imgArrowUpRight = `${assetPathPrefix}/d5a5d.svg`

export default function Component01StartYourNextChapter({
  onNavigate = go,
}: {
  onNavigate?: (path: string) => void
}) {
  const { state, dispatch } = useSession()
  const [attempted, setAttempted] = useState(false)
  const validation = validateDraft(state.draft)
  const showErrors = attempted ? validation.errors : {}

  const begin = (event: React.MouseEvent) => {
    event.stopPropagation()
    setAttempted(true)
    if (validation.valid) onNavigate("/review")
  }

  return (
    <div
      className="bg-white content-stretch flex flex-col items-start relative size-full"
      data-node-id="27:17175"
      data-name="01 · Start your next chapter"
    >
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex min-h-[104px] items-center flex-wrap justify-between gap-y-3 overflow-visible px-4 sm:px-6 md:px-[80px] py-4 lg:py-0 relative shrink w-full"
        data-node-id="27:17176"
        data-name="Beyond navigation"
      >
        <div
          className="h-[50.36px] relative shrink w-[130px]"
          data-node-id="27:17177"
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
          data-node-id="27:17178"
          data-name="Session navigation"
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:17179"
           data-nav="/" role="link" tabIndex={0}>
            How it works
          </p>
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:17180"
           data-nav="/guide" role="link" tabIndex={0}>
            Guidance
          </p>
          <div
            className="bg-[#e4e3dc] h-[20px] relative shrink w-px"
            data-node-id="27:17181"
            data-name="Divider"
          />
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[13px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:17182"
          >
            Current session only
          </p>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-[22px] relative rounded-[100px] shrink"
            data-node-id="27:17183"
            data-name="Action" data-action="end-session" role="button" tabIndex={0}
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
              data-node-id="27:17184"
            >
              End session
            </p>
            <div
              className="relative shrink size-[18px]"
              data-node-id="27:19216"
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
        className="bg-[#f7f6f1] content-stretch flex items-center flex-wrap justify-between overflow-visible px-4 sm:px-6 md:px-[80px] py-[12px] relative shrink w-full"
        data-node-id="27:17186"
        data-name="Session boundary"
      >
        <p
          className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[12px] whitespace-normal sm:whitespace-nowrap"
          data-node-id="27:17187"
        >
          No account needed. Inputs, reports, shortlist and chat are for this
          session only. Leaving or ending clears access.
        </p>
      </div>
      <div
        className="content-stretch flex flex-col gap-[36px] items-start overflow-visible pb-[72px] pt-[48px] px-4 sm:px-6 md:px-[80px] relative shrink w-full"
        data-node-id="27:17188"
        data-name="Page content"
      >
        <div
          className="content-stretch flex items-end overflow-visible relative shrink w-full"
          data-node-id="27:17189"
          data-name="Page introduction"
        >
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-[16px] items-start min-w-0 overflow-visible relative"
            data-node-id="27:17190"
            data-name="Heading and context"
          >
            <div
              className="content-stretch flex gap-[10px] items-center flex-wrap overflow-visible relative shrink"
              data-node-id="27:17191"
              data-name="Journey label"
            >
              <div
                className="relative shrink size-[6px]"
                data-node-id="27:17192"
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
                data-node-id="27:17193"
              >
                01 / BEGIN WITH YOUR STORY
              </p>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[1.13] min-w-0 not-italic relative shrink text-[32px] sm:text-[48px] text-black w-full"
              data-node-id="27:17194"
            >
              A little about you. A world to explore.
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] max-w-[950px] min-w-0 not-italic relative shrink text-[#62625a] text-[17px] w-full"
              data-node-id="27:17195"
            >
              Let’s find a starting point that feels like yours. Share what
              matters to you below — no account needed.
            </p>
          </div>
        </div>
        <div
          className="content-stretch flex flex-col lg:flex-row gap-4 sm:gap-[80px] items-start flex-wrap overflow-visible relative shrink w-full"
          data-node-id="27:17196"
          data-name="Questionnaire layout"
        >
          <div
            className="content-stretch flex flex-col gap-[28px] items-start overflow-visible relative shrink w-full lg:max-w-[340px]"
            data-node-id="27:17197"
            data-name="Welcoming guidance"
          >
            <div
              className="bg-[#fff5d9] content-stretch flex flex-col gap-[20px] items-start overflow-visible p-[28px] relative rounded-[24px] shrink w-full"
              data-node-id="27:17198"
              data-name="Introduction panel"
            >
              <div
                className="relative shrink size-[30px]"
                data-node-id="27:19219"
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
                data-node-id="27:17200"
              >
                Start where you are.
              </p>
              <p
                className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#292925] text-[15px] w-full"
                data-node-id="27:17201"
              >
                You don’t need a perfect plan or a polished story. These five
                inputs help us connect your experience with possibilities worth
                a closer look.
              </p>
              <div
                className="bg-[#e4e3dc] h-px relative shrink w-full"
                data-node-id="27:17202"
                data-name="Divider"
              />
              <p
                className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#292925] text-[13px] w-full"
                data-node-id="27:17203"
              >
                Your immediate priority sets the direction: analysis →
                opportunities → action plan → weekly mission.
              </p>
            </div>
            <div
              className="h-[270px] relative rounded-[16px] shrink w-full max-w-[340px]"
              data-node-id="27:17204"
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
              data-node-id="27:17205"
            >
              No perfect plan required.
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#62625a] text-[13px] w-full"
              data-node-id="27:17206"
            >
              There’s no account and no saved progress for a later visit. Keep
              this session open while exploring. Copy anything you want to
              keep before ending.
            </p>
          </div>
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-[32px] items-start min-w-0 overflow-visible relative"
            data-node-id="27:17207"
            data-name="Questionnaire"
          >
            <div
              className="content-stretch flex flex-col gap-[32px] items-start overflow-visible relative shrink w-full"
              data-node-id="27:17208"
              data-name="Five personalization inputs"
              onClick={(e) => e.stopPropagation()}
            >
              <div
                className="content-stretch flex flex-col gap-[12px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:17209"
                data-name="Resume input"
              >
                <div
                  className="content-stretch flex items-start flex-wrap justify-between overflow-visible relative shrink w-full"
                  data-node-id="27:17210"
                  data-name="Field label"
                >
                  <p
                    className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink text-[18px] text-black whitespace-normal sm:whitespace-nowrap"
                    data-node-id="27:17211"
                  >
                    Upload Your CV or Resume
                  </p>
                  <div
                    className="bg-[#f7f6f1] content-stretch flex items-start flex-wrap overflow-visible px-[11px] py-[6px] relative rounded-[100px] shrink"
                    data-node-id="27:17212"
                    data-name="Status"
                  >
                    <p
                      className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#292925] text-[12px] whitespace-normal sm:whitespace-nowrap"
                      data-node-id="27:17213"
                    >
                      Optional
                    </p>
                  </div>
                </div>
                <p
                  className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink text-[#62625a] text-[13px] w-full"
                  data-node-id="27:17214"
                >
                  CV upload isn't available in this version. Your story and the
                  answers below are enough to begin.
                </p>
                <div
                  className="bg-[#f7f6f1] border border-[#e4e3dc] border-solid content-stretch flex flex-col gap-[14px] items-center overflow-visible p-[24px] relative rounded-[16px] shrink w-full"
                  data-node-id="27:17215"
                  data-name="Upload area"
                  aria-disabled="true"
                >
                  <div
                    className="relative shrink size-[28px]"
                    data-node-id="27:19222"
                    data-name="upload"
                  >
                    <img
                      alt=""
                      className="absolute block inset-0 max-w-none size-full"
                      src={imgUpload}
                    />
                  </div>
                  <p
                    className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink text-[15px] text-black whitespace-normal sm:whitespace-nowrap"
                    data-node-id="27:17217"
                  >
                    CV upload is coming later
                  </p>
                  <p
                    className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[13px] whitespace-normal sm:whitespace-nowrap"
                    data-node-id="27:17218"
                  >
                    You can continue without a CV
                  </p>
                </div>
              </div>
              <div
                className="content-stretch flex flex-col gap-[10px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:17219"
                data-name="Personalization field"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink text-[18px] text-black whitespace-normal sm:whitespace-nowrap"
                  data-node-id="27:17220"
                >
                  Tell Us Your Story
                </p>
                <p
                  className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#62625a] text-[13px] w-full"
                  data-node-id="27:17221"
                >
                  Share your background, passions and interests, proudest
                  achievements, values, desired impact, dreams and long-term
                  aspirations. A few honest paragraphs are enough.
                </p>
                <div
                  className="bg-white border border-[#e4e3dc] border-solid content-stretch flex flex-col focus-within:border-[#292925] items-start min-h-[160px] overflow-visible p-[18px] relative rounded-[8px] shrink w-full"
                  data-node-id="27:17222"
                  data-name="Text input"
                >
                  <textarea
                    className="[word-break:break-word] bg-transparent field-sizing-content font-['Inter:Regular'] font-normal leading-[1.65] min-h-[124px] not-italic outline-none placeholder:text-[#62625a] relative resize-none shrink text-[#292925] text-[15px] w-full"
                    data-node-id="27:17223"
                    aria-label="Tell Us Your Story"
                    aria-invalid={showErrors.personal_story_background ? true : undefined}
                    aria-describedby={showErrors.personal_story_background ? "error-personal_story_background" : undefined}
                    placeholder="I’m curious about… I’m proud of… One day, I’d love to…"
                    value={state.draft.personal_story_background}
                    onChange={(e) => dispatch({ type: "draft/set", field: "personal_story_background", value: e.target.value })}
                  />
                </div>
                {showErrors.personal_story_background && (
                  <p
                    className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[1.65] not-italic relative shrink text-[#292925] text-[13px] w-full"
                    id="error-personal_story_background"
                    role="alert"
                  >
                    {showErrors.personal_story_background}
                  </p>
                )}
              </div>
              <div
                className="content-stretch flex flex-col gap-[10px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:17224"
                data-name="Personalization field"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink text-[18px] text-black whitespace-normal sm:whitespace-nowrap"
                  data-node-id="27:17225"
                >
                  Primary Field of Interest
                </p>
                <p
                  className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#62625a] text-[13px] w-full"
                  data-node-id="27:17226"
                >
                  Free text. For example: Machine Learning, Computational
                  Biology, Environmental Policy, International Development or
                  Sustainable Architecture.
                </p>
                <div
                  className="bg-white border border-[#e4e3dc] border-solid content-stretch flex flex-col focus-within:border-[#292925] items-start min-h-[58px] overflow-visible p-[18px] relative rounded-[8px] shrink w-full"
                  data-node-id="27:17227"
                  data-name="Text input"
                >
                  <textarea
                    className="[word-break:break-word] bg-transparent field-sizing-content font-['Inter:Regular'] font-normal leading-[1.65] min-h-[22px] not-italic outline-none placeholder:text-[#62625a] relative resize-none shrink text-[#292925] text-[15px] w-full"
                    data-node-id="27:17228"
                    aria-label="Primary Field of Interest"
                    aria-invalid={showErrors.primary_field ? true : undefined}
                    aria-describedby={showErrors.primary_field ? "error-primary_field" : undefined}
                    placeholder="What field would you like to explore?"
                    value={state.draft.primary_field}
                    onChange={(e) => dispatch({ type: "draft/set", field: "primary_field", value: e.target.value })}
                  />
                </div>
                {showErrors.primary_field && (
                  <p
                    className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[1.65] not-italic relative shrink text-[#292925] text-[13px] w-full"
                    id="error-primary_field"
                    role="alert"
                  >
                    {showErrors.primary_field}
                  </p>
                )}
              </div>
              <div
                className="content-stretch flex flex-col gap-[10px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:17229"
                data-name="Personalization field"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink text-[18px] text-black whitespace-normal sm:whitespace-nowrap"
                  data-node-id="27:17230"
                >
                  Career Goals
                </p>
                <p
                  className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#62625a] text-[13px] w-full"
                  data-node-id="27:17231"
                >
                  Think 10–15 years ahead: the roles, institutions or impact you
                  would like to work toward. It’s okay if this changes.
                </p>
                <div
                  className="bg-white border border-[#e4e3dc] border-solid content-stretch flex flex-col focus-within:border-[#292925] items-start min-h-[110px] overflow-visible p-[18px] relative rounded-[8px] shrink w-full"
                  data-node-id="27:17232"
                  data-name="Text input"
                >
                  <textarea
                    className="[word-break:break-word] bg-transparent field-sizing-content font-['Inter:Regular'] font-normal leading-[1.65] min-h-[74px] not-italic outline-none placeholder:text-[#62625a] relative resize-none shrink text-[#292925] text-[15px] w-full"
                    data-node-id="27:17233"
                    aria-label="Career Goals"
                    aria-invalid={showErrors.career_goals_text ? true : undefined}
                    aria-describedby={showErrors.career_goals_text ? "error-career_goals_text" : undefined}
                    placeholder="In the longer term, I would love to…"
                    value={state.draft.career_goals_text}
                    onChange={(e) => dispatch({ type: "draft/set", field: "career_goals_text", value: e.target.value })}
                  />
                </div>
                {showErrors.career_goals_text && (
                  <p
                    className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[1.65] not-italic relative shrink text-[#292925] text-[13px] w-full"
                    id="error-career_goals_text"
                    role="alert"
                  >
                    {showErrors.career_goals_text}
                  </p>
                )}
              </div>
              <div
                className="content-stretch flex flex-col gap-[10px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:17234"
                data-name="Personalization field"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink text-[18px] text-black whitespace-normal sm:whitespace-nowrap"
                  data-node-id="27:17235"
                >
                  Your Immediate Priority
                </p>
                <p
                  className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#62625a] text-[13px] w-full"
                  data-node-id="27:17236"
                >
                  What is your primary objective right now? A funded Master’s in
                  AI/ML/Data Science, a research internship, a startup
                  accelerator or a leadership fellowship? This guides every
                  report.
                </p>
                <div
                  className="bg-white border border-[#e4e3dc] border-solid content-stretch flex flex-col focus-within:border-[#292925] items-start min-h-[120px] overflow-visible p-[18px] relative rounded-[8px] shrink w-full"
                  data-node-id="27:17237"
                  data-name="Text input"
                >
                  <textarea
                    className="[word-break:break-word] bg-transparent field-sizing-content font-['Inter:Regular'] font-normal leading-[1.65] min-h-[84px] not-italic outline-none placeholder:text-[#62625a] relative resize-none shrink text-[#292925] text-[15px] w-full"
                    data-node-id="27:17238"
                    aria-label="Your Immediate Priority"
                    aria-invalid={showErrors.immediate_priority ? true : undefined}
                    aria-describedby={showErrors.immediate_priority ? "error-immediate_priority" : undefined}
                    placeholder="Right now, I’m looking for…"
                    value={state.draft.immediate_priority}
                    onChange={(e) => dispatch({ type: "draft/set", field: "immediate_priority", value: e.target.value })}
                  />
                </div>
                {showErrors.immediate_priority && (
                  <p
                    className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[1.65] not-italic relative shrink text-[#292925] text-[13px] w-full"
                    id="error-immediate_priority"
                    role="alert"
                  >
                    {showErrors.immediate_priority}
                  </p>
                )}
              </div>
            </div>
            <div
              className="content-stretch flex gap-[22px] items-center flex-wrap overflow-visible relative shrink w-full"
              data-node-id="27:17239"
              data-name="Analysis action"
            >
              <button
                type="button"
                className="bg-[#fdbf2d] content-stretch cursor-pointer flex focus-visible:outline-2 focus-visible:outline-[#292925] focus-visible:outline-offset-2 gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-[22px] relative rounded-[100px] shrink"
                data-node-id="27:17240"
                data-name="Action"
                onClick={begin}
              >
                <p
                  className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
                  data-node-id="27:17241"
                >
                  Begin my analysis
                </p>
                <div
                  className="relative shrink size-[18px]"
                  data-node-id="27:19225"
                  data-name="arrow-up-right"
                >
                  <img
                    alt=""
                    className="absolute block inset-0 max-w-none size-full"
                    src={imgArrowUpRight}
                  />
                </div>
              </button>
              <p
                className="[word-break:break-word] flex-[1_0_0] font-['Inter:Regular'] font-normal leading-[1.5] min-w-0 not-italic relative text-[#62625a] text-[13px]"
                data-node-id="27:17243"
              >
                No CV? That’s okay. Your story is a place to begin.
              </p>
            </div>
            {attempted && validation.notices.map((notice) => (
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
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink text-[#62625a] text-[13px] w-full"
              data-node-id="27:17244"
            >
              Your answers shape guidance, not an admissions decision. Unknown
              requirements will be highlighted, not assumed.
            </p>
          </div>
        </div>
      </div>
      <div
        className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex font-normal items-start flex-wrap justify-between leading-[normal] overflow-visible px-4 sm:px-6 md:px-[80px] py-[28px] relative shrink text-[#62625a] w-full whitespace-normal sm:whitespace-nowrap"
        data-node-id="27:17245"
        data-name="Session footer"
      >
        <p
          className="font-['Lora:Italic'] italic relative shrink text-[15px]"
          data-node-id="27:17246"
        >
          A little clarity. A next step that feels like yours.
        </p>
        <p
          className="font-['Inter:Regular'] not-italic relative shrink text-[12px]"
          data-node-id="27:17247"
        >
          Beyond · No permanent profile or cross-session history
        </p>
      </div>
    </div>
  )
}
