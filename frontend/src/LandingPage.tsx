import type { MouseEvent } from "react"

const assetPathPrefix = "/assets"
const imgStudentsMovingForward = `${assetPathPrefix}/8f016.png`
const imgLearningTogether = `${assetPathPrefix}/b3005.png`
const imgBeyondWordmark = `${assetPathPrefix}/c3393.svg`
const imgRocket = `${assetPathPrefix}/54fe7.svg`
const imgAsterisk = `${assetPathPrefix}/96394.svg`
const imgArrowUpRight = `${assetPathPrefix}/7af51.svg`
const imgCompass = `${assetPathPrefix}/369ea.svg`
const imgOrbit = `${assetPathPrefix}/8d2bc.svg`
const imgCompass1 = `${assetPathPrefix}/fbf07.svg`
const imgOrbitMarker = `${assetPathPrefix}/968ea.svg`
const imgSearch = `${assetPathPrefix}/72598.svg`
const imgListChecks = `${assetPathPrefix}/4c904.svg`
const imgSignpost = `${assetPathPrefix}/aeb31.svg`
const imgGraduationCap = `${assetPathPrefix}/dfb1b.svg`
const imgBriefcaseBusiness = `${assetPathPrefix}/b7b2e.svg`
const imgBookOpen = `${assetPathPrefix}/f51e6.svg`
const imgTrophy = `${assetPathPrefix}/a37b5.svg`
const imgSprout = `${assetPathPrefix}/8f1b7.svg`
const imgMoveUpRight = `${assetPathPrefix}/48fcd.svg`
const imgChevronDown = `${assetPathPrefix}/c158b.svg`
const imgGraduationCap1 = `${assetPathPrefix}/713b5.svg`
const imgBookmark = `${assetPathPrefix}/0c0c4.svg`
const imgUsers = `${assetPathPrefix}/186ed.svg`
const imgArrowUpRight1 = `${assetPathPrefix}/d5a5d.svg`
const imgBriefcaseBusiness1 = `${assetPathPrefix}/445c8.svg`
const imgBookOpen1 = `${assetPathPrefix}/c7f01.svg`
const imgScanSearch = `${assetPathPrefix}/5f1d8.svg`
const imgCheck = `${assetPathPrefix}/a0df2.svg`
const imgInfo = `${assetPathPrefix}/71b27.svg`
const imgCompass2 = `${assetPathPrefix}/125ce.svg`
const imgBookmarkCheck = `${assetPathPrefix}/2cbed.svg`
const imgFootprints = `${assetPathPrefix}/03565.svg`
const imgLightbulb = `${assetPathPrefix}/d4dd4.svg`
const imgListFilter = `${assetPathPrefix}/9978e.svg`
const imgHeartHandshake = `${assetPathPrefix}/6a757.svg`
const imgSparkles = `${assetPathPrefix}/d6cc1.svg`
const imgBeyondFlourish = `${assetPathPrefix}/165e1.svg`
const imgMinus = `${assetPathPrefix}/aedc7.svg`
const imgOpenHorizonMotif = `${assetPathPrefix}/f286d.svg`
const imgBeyondWordmark1 = `${assetPathPrefix}/d8774.svg`

function scrollToSection(label: string) {
  const destinations: Record<string, string> = {
    "Explore opportunities": "opportunities",
    "Explore all opportunities": "opportunities",
    "How it works": "guidance",
    Guidance: "guidance",
    "Our story": "story",
  }
  const id = destinations[label.trim()]
  if (id) document.getElementById(id)?.scrollIntoView({ behavior: "smooth" })
}

interface LandingPageProps {
  onNavigate?: (path: string) => void
}

export default function BeyondPossibilitiesStartHere({
  onNavigate,
}: LandingPageProps) {
  const handlePageClick = (event: MouseEvent<HTMLElement>) => {
    const el = event.target as HTMLElement

    // If clicking Beyond wordmark on landing page, scroll smoothly to top
    if (el.closest('[data-name="Beyond wordmark"]')) {
      window.scrollTo({ top: 0, behavior: "smooth" })
      return
    }

    // Check for primary CTA or main links
    const target = el.closest<HTMLElement>(
      '[data-name="Get started — no account needed"], [data-name="Call to action"], [data-name="Main links"] > p',
    )
    if (!target) return

    const text = target.textContent?.trim() || ""

    // Primary Call to Action navigates to the application starting screen
    if (/get started/i.test(text) || /find your next step/i.test(text)) {
      if (onNavigate) {
        onNavigate("/start")
      }
      return
    }

    scrollToSection(text)
  }
  return (
    <div
      onClick={handlePageClick}
      className="bg-white content-stretch flex flex-col items-start relative size-full"
      data-node-id="15:6198"
      data-name="Beyond — possibilities start here"
    >
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex h-[104px] items-center justify-between overflow-clip px-[80px] relative shrink-0 w-full"
        data-node-id="15:6199"
        data-name="Navigation"
      >
        <div
          className="h-[50.36px] relative shrink-0 w-[130px]"
          data-node-id="15:6200"
          data-name="Beyond wordmark"
        >
          <img
            alt=""
            className="absolute block inset-0 max-w-none size-full"
            src={imgBeyondWordmark}
          />
        </div>
        <div
          className="[word-break:break-word] content-stretch flex font-['Inter:Regular'] font-normal gap-[32px] items-center leading-[normal] not-italic overflow-clip relative shrink-0 text-[#292925] text-[14px] whitespace-nowrap"
          data-node-id="15:6201"
          data-name="Main links"
        >
          <p className="relative shrink-0" data-node-id="15:6202">
            Explore opportunities
          </p>
          <p className="relative shrink-0" data-node-id="15:6203">
            How it works
          </p>
          <p className="relative shrink-0" data-node-id="15:6204">
            Guidance
          </p>
          <p className="relative shrink-0" data-node-id="15:6205">
            Our story
          </p>
        </div>
        <div
          className="bg-[#fdbf2d] border border-[rgba(0,0,0,0)] border-solid content-stretch flex gap-[14px] h-[52px] items-center overflow-clip px-[24px] relative rounded-[100px] shrink-0"
          data-node-id="25:2"
          data-name="Get started — no account needed"
        >
          <p
            className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[15px] text-black whitespace-nowrap"
            data-node-id="25:3"
          >
            Get started
          </p>
          <div
            className="relative shrink-0 size-[18px]"
            data-node-id="25:4"
            data-name="Rocket"
          >
            <img
              alt=""
              className="absolute block inset-0 max-w-none size-full"
              src={imgRocket}
            />
          </div>
        </div>
      </div>
      <div
        className="content-stretch flex flex-col gap-[48px] items-start overflow-clip pb-[32px] pt-[64px] px-[80px] relative shrink-0 w-full"
        data-node-id="15:6211"
        data-name="Welcome to possibility"
      >
        <div
          className="content-stretch flex gap-[54px] items-center relative shrink-0 w-full"
          data-node-id="15:6212"
          data-name="Hero content"
        >
          <div
            className="content-stretch flex flex-col gap-[26px] items-start overflow-clip relative shrink-0 w-[630px]"
            data-node-id="15:6213"
            data-name="Welcome message"
          >
            <div
              className="content-stretch flex gap-[10px] items-center overflow-clip relative shrink-0"
              data-node-id="15:6214"
              data-name="Section label"
            >
              <div
                className="relative shrink-0 size-[16px]"
                data-node-id="15:6598"
                data-name="asterisk"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgAsterisk}
                />
              </div>
              <p
                className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[12px] uppercase whitespace-nowrap"
                data-node-id="15:6216"
              >
                For the possibilities ahead
              </p>
            </div>
            <div
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[0] min-w-full not-italic relative shrink-0 text-[70px] text-black w-[min-content]"
              data-node-id="15:6217"
            >
              <p className="leading-[1.08] mb-0">There’s more</p>
              <p className="leading-[1.08]">within your reach.</p>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink-0 text-[#62625a] text-[19px] w-[540px]"
              data-node-id="15:6218"
            >
              Discover opportunities you might not know exist. Find the guidance
              to take your next step — even if you’re not sure where to begin.
            </p>
            <div
              className="content-stretch flex gap-[16px] items-start overflow-clip pt-[8px] relative shrink-0"
              data-node-id="15:6219"
              data-name="Hero actions"
            >
              <div
                className="bg-[#fdbf2d] border border-[rgba(0,0,0,0)] border-solid content-stretch flex gap-[14px] h-[52px] items-center overflow-clip px-[24px] relative rounded-[100px] shrink-0"
                data-node-id="15:6220"
                data-name="Call to action"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[15px] text-black whitespace-nowrap"
                  data-node-id="15:6221"
                >
                  Get started
                </p>
                <div
                  className="relative shrink-0 size-[18px]"
                  data-node-id="15:6222"
                  data-name="Rocket"
                >
                  <img
                    alt=""
                    className="absolute block inset-0 max-w-none size-full"
                    src={imgRocket}
                  />
                </div>
              </div>
              <div
                className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[14px] h-[52px] items-center overflow-clip px-[24px] relative rounded-[100px] shrink-0"
                data-node-id="15:6223"
                data-name="Call to action"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[15px] text-black whitespace-nowrap"
                  data-node-id="15:6224"
                >
                  Explore opportunities
                </p>
                <div
                  className="relative shrink-0 size-[20px]"
                  data-node-id="15:6601"
                  data-name="arrow-up-right"
                >
                  <img
                    alt=""
                    className="absolute block inset-0 max-w-none size-full"
                    src={imgArrowUpRight}
                  />
                </div>
              </div>
            </div>
            <div
              className="content-stretch flex gap-[8px] items-center overflow-clip relative shrink-0"
              data-node-id="15:6226"
              data-name="Reassurance"
            >
              <div
                className="relative shrink-0 size-[16px]"
                data-node-id="15:6604"
                data-name="compass"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgCompass}
                />
              </div>
              <p
                className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[13px] whitespace-nowrap"
                data-node-id="15:6228"
              >
                You don’t need a plan to start exploring.
              </p>
            </div>
          </div>
          <div
            className="content-stretch flex flex-[1_0_0] flex-col h-[550px] items-start min-w-px relative"
            data-node-id="15:6229"
            data-name="Student possibilities"
          >
            <div
              className="absolute flex h-[544.658px] items-center justify-center left-[-20px] top-[-63.17px] w-[670.62px]"
              data-node-id="15:6230"
            >
              <div className="-rotate-8 flex-none">
                <div className="h-[464px] relative w-[612px]" data-name="Orbit">
                  <img
                    alt=""
                    className="absolute block inset-0 max-w-none size-full"
                    src={imgOrbit}
                  />
                </div>
              </div>
            </div>
            <div
              className="absolute h-[520px] left-[24px] rounded-bl-[24px] rounded-br-[24px] rounded-tl-[180px] rounded-tr-[180px] top-0 w-[518px]"
              data-node-id="15:6231"
              data-name="Students moving forward"
            >
              <img
                alt=""
                className="absolute inset-0 max-w-none object-cover pointer-events-none rounded-bl-[24px] rounded-br-[24px] rounded-tl-[180px] rounded-tr-[180px] size-full"
                src={imgStudentsMovingForward}
              />
            </div>
            <div
              className="absolute bg-white content-stretch flex gap-[14px] items-center left-[-14px] overflow-clip p-[18px] rounded-[12px] shadow-[0px_12px_32px_0px_rgba(34,34,15,0.08)] top-[350px]"
              data-node-id="15:6232"
              data-name="Possibility note"
            >
              <div
                className="bg-[#fff5d9] content-stretch flex items-center justify-center overflow-clip relative rounded-[100px] shrink-0 size-[42px]"
                data-node-id="15:6233"
                data-name="Compass badge"
              >
                <div
                  className="relative shrink-0 size-[20px]"
                  data-node-id="15:6607"
                  data-name="compass"
                >
                  <img
                    alt=""
                    className="absolute block inset-0 max-w-none size-full"
                    src={imgCompass1}
                  />
                </div>
              </div>
              <div
                className="[word-break:break-word] content-stretch flex flex-col gap-[5px] items-start leading-[normal] not-italic overflow-clip relative shrink-0 whitespace-nowrap"
                data-node-id="15:6235"
                data-name="Note"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold relative shrink-0 text-[14px] text-black"
                  data-node-id="15:6236"
                >
                  A new direction starts here.
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal relative shrink-0 text-[#62625a] text-[12px]"
                  data-node-id="15:6237"
                >
                  Your interests. Your pace. Your next step.
                </p>
              </div>
            </div>
            <div
              className="absolute left-[538px] size-[16px] top-[118px]"
              data-node-id="15:6238"
              data-name="Orbit marker"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgOrbitMarker}
              />
            </div>
            <p
              className="[word-break:break-word] absolute font-['Lora:Italic'] font-normal italic leading-[normal] left-[94px] text-[#62625a] text-[16px] top-[538px] whitespace-nowrap"
              data-node-id="15:6239"
            >
              A future with room for you.
            </p>
          </div>
        </div>
        <div
          className="border-[#e4e3dc] border-b border-solid border-t content-stretch flex items-start justify-between overflow-clip py-[24px] relative shrink-0 w-full"
          data-node-id="15:6240"
          data-name="Promise strip"
        >
          <div
            className="content-stretch flex gap-[12px] items-center overflow-clip relative shrink-0"
            data-node-id="15:6241"
            data-name="Promise"
          >
            <div
              className="relative shrink-0 size-[18px]"
              data-node-id="15:6610"
              data-name="search"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgSearch}
              />
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#292925] text-[14px] whitespace-nowrap"
              data-node-id="15:6243"
            >
              Discover a wider world of opportunities
            </p>
          </div>
          <div
            className="content-stretch flex gap-[12px] items-center overflow-clip relative shrink-0"
            data-node-id="15:6244"
            data-name="Promise"
          >
            <div
              className="relative shrink-0 size-[18px]"
              data-node-id="15:6613"
              data-name="list-checks"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgListChecks}
              />
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#292925] text-[14px] whitespace-nowrap"
              data-node-id="15:6246"
            >
              Understand what’s right for you
            </p>
          </div>
          <div
            className="content-stretch flex gap-[12px] items-center overflow-clip relative shrink-0"
            data-node-id="15:6247"
            data-name="Promise"
          >
            <div
              className="relative shrink-0 size-[18px]"
              data-node-id="15:6616"
              data-name="signpost"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgSignpost}
              />
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#292925] text-[14px] whitespace-nowrap"
              data-node-id="15:6249"
            >
              Move forward with a clearer next step
            </p>
          </div>
        </div>
      </div>
      <div
        className="content-stretch flex flex-col gap-[32px] items-start overflow-clip pb-[88px] pt-[64px] px-[80px] relative shrink-0 w-full"
        data-node-id="15:6250"
        data-name="Paths to explore"
      >
        <div
          className="content-stretch flex items-end justify-between overflow-clip relative shrink-0 w-full"
          data-node-id="15:6251"
          data-name="Section introduction"
        >
          <div
            className="content-stretch flex flex-col gap-[16px] items-start overflow-clip relative shrink-0"
            data-node-id="15:6252"
            data-name="Title"
          >
            <div
              className="content-stretch flex gap-[10px] items-center overflow-clip relative shrink-0"
              data-node-id="15:6253"
              data-name="Section label"
            >
              <div
                className="relative shrink-0 size-[16px]"
                data-node-id="15:6619"
                data-name="asterisk"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgAsterisk}
                />
              </div>
              <p
                className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[12px] uppercase whitespace-nowrap"
                data-node-id="15:6255"
              >
                Many ways to go beyond
              </p>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[1.13] not-italic relative shrink-0 text-[42px] text-black w-[740px]"
              data-node-id="15:6256"
            >
              Not one path. A world of possibilities.
            </p>
          </div>
          <div
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[0] not-italic relative shrink-0 text-[#62625a] text-[15px] w-[300px]"
            data-node-id="15:6257"
          >
            <p className="leading-[1.6] mb-0">Start with what interests you.</p>
            <p className="leading-[1.6]">
              You can always discover something new.
            </p>
          </div>
        </div>
        <div
          className="content-stretch flex gap-[12px] items-start overflow-clip relative shrink-0 w-full"
          data-node-id="15:6258"
          data-name="Opportunity categories"
        >
          <div
            className="bg-[#f7f6f1] content-stretch flex flex-[1_0_0] flex-col gap-[14px] h-[172px] items-start min-w-px overflow-clip p-[20px] relative rounded-[12px]"
            data-node-id="15:6259"
            data-name="Category"
          >
            <div
              className="relative shrink-0 size-[26px]"
              data-node-id="15:6622"
              data-name="graduation-cap"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgGraduationCap}
              />
            </div>
            <div
              className="[word-break:break-word] content-stretch flex flex-col gap-[8px] items-start not-italic overflow-clip relative shrink-0 w-full"
              data-node-id="15:6261"
              data-name="Category description"
            >
              <p
                className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[15px] text-black w-full"
                data-node-id="15:6262"
              >
                Scholarships
              </p>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.5] relative shrink-0 text-[#62625a] text-[12px] w-full"
                data-node-id="15:6263"
              >
                Support for your studies
              </p>
            </div>
          </div>
          <div
            className="bg-[#f7f6f1] content-stretch flex flex-[1_0_0] flex-col gap-[14px] h-[172px] items-start min-w-px overflow-clip p-[20px] relative rounded-[12px]"
            data-node-id="15:6264"
            data-name="Category"
          >
            <div
              className="relative shrink-0 size-[26px]"
              data-node-id="15:6625"
              data-name="briefcase-business"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgBriefcaseBusiness}
              />
            </div>
            <div
              className="[word-break:break-word] content-stretch flex flex-col gap-[8px] items-start not-italic overflow-clip relative shrink-0 w-full"
              data-node-id="15:6266"
              data-name="Category description"
            >
              <p
                className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[15px] text-black w-full"
                data-node-id="15:6267"
              >
                Internships
              </p>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.5] relative shrink-0 text-[#62625a] text-[12px] w-full"
                data-node-id="15:6268"
              >
                Experience the world of work
              </p>
            </div>
          </div>
          <div
            className="bg-[#f7f6f1] content-stretch flex flex-[1_0_0] flex-col gap-[14px] h-[172px] items-start min-w-px overflow-clip p-[20px] relative rounded-[12px]"
            data-node-id="15:6269"
            data-name="Category"
          >
            <div
              className="relative shrink-0 size-[26px]"
              data-node-id="15:6628"
              data-name="book-open"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgBookOpen}
              />
            </div>
            <div
              className="[word-break:break-word] content-stretch flex flex-col gap-[8px] items-start not-italic overflow-clip relative shrink-0 w-full"
              data-node-id="15:6271"
              data-name="Category description"
            >
              <p
                className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[15px] text-black w-full"
                data-node-id="15:6272"
              >
                Training programs
              </p>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.5] relative shrink-0 text-[#62625a] text-[12px] w-full"
                data-node-id="15:6273"
              >
                Build a new skill
              </p>
            </div>
          </div>
          <div
            className="bg-[#f7f6f1] content-stretch flex flex-[1_0_0] flex-col gap-[14px] h-[172px] items-start min-w-px overflow-clip p-[20px] relative rounded-[12px]"
            data-node-id="15:6274"
            data-name="Category"
          >
            <div
              className="relative shrink-0 size-[26px]"
              data-node-id="15:6631"
              data-name="trophy"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgTrophy}
              />
            </div>
            <div
              className="[word-break:break-word] content-stretch flex flex-col gap-[8px] items-start not-italic overflow-clip relative shrink-0 w-full"
              data-node-id="15:6276"
              data-name="Category description"
            >
              <p
                className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[15px] text-black w-full"
                data-node-id="15:6277"
              >
                Competitions
              </p>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.5] relative shrink-0 text-[#62625a] text-[12px] w-full"
                data-node-id="15:6278"
              >
                Put your ideas into practice
              </p>
            </div>
          </div>
          <div
            className="bg-[#f7f6f1] content-stretch flex flex-[1_0_0] flex-col gap-[14px] h-[172px] items-start min-w-px overflow-clip p-[20px] relative rounded-[12px]"
            data-node-id="15:6279"
            data-name="Category"
          >
            <div
              className="relative shrink-0 size-[26px]"
              data-node-id="15:6634"
              data-name="sprout"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgSprout}
              />
            </div>
            <div
              className="[word-break:break-word] content-stretch flex flex-col gap-[8px] items-start not-italic overflow-clip relative shrink-0 w-full"
              data-node-id="15:6281"
              data-name="Category description"
            >
              <p
                className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[15px] text-black w-full"
                data-node-id="15:6282"
              >
                Fellowships
              </p>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.5] relative shrink-0 text-[#62625a] text-[12px] w-full"
                data-node-id="15:6283"
              >
                Grow with a community
              </p>
            </div>
          </div>
          <div
            className="bg-[#f7f6f1] content-stretch flex flex-[1_0_0] flex-col gap-[14px] h-[172px] items-start min-w-px overflow-clip p-[20px] relative rounded-[12px]"
            data-node-id="15:6284"
            data-name="Category"
          >
            <div
              className="relative shrink-0 size-[26px]"
              data-node-id="15:6637"
              data-name="move-up-right"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgMoveUpRight}
              />
            </div>
            <div
              className="[word-break:break-word] content-stretch flex flex-col gap-[8px] items-start not-italic overflow-clip relative shrink-0 w-full"
              data-node-id="15:6286"
              data-name="Category description"
            >
              <p
                className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[15px] text-black w-full"
                data-node-id="15:6287"
              >
                More possibilities
              </p>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.5] relative shrink-0 text-[#62625a] text-[12px] w-full"
                data-node-id="15:6288"
              >
                Find a different way forward
              </p>
            </div>
          </div>
        </div>
      </div>
      <div
        className="bg-[#f7f6f1] content-stretch flex flex-col gap-[32px] items-start overflow-clip px-[80px] py-[88px] relative shrink-0 w-full"
        id="opportunities"
        data-node-id="15:6289"
        data-name="Discover opportunities"
      >
        <div
          className="content-stretch flex gap-[80px] items-end overflow-clip relative shrink-0 w-full"
          data-node-id="15:6290"
          data-name="Introduction"
        >
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-[18px] items-start min-w-px overflow-clip relative"
            data-node-id="15:6291"
            data-name="Section heading"
          >
            <div
              className="content-stretch flex gap-[10px] items-center overflow-clip relative shrink-0"
              data-node-id="15:6292"
              data-name="Section label"
            >
              <div
                className="relative shrink-0 size-[16px]"
                data-node-id="15:6640"
                data-name="asterisk"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgAsterisk}
                />
              </div>
              <p
                className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[12px] uppercase whitespace-nowrap"
                data-node-id="15:6294"
              >
                Follow your curiosity
              </p>
            </div>
            <div
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[0] not-italic relative shrink-0 text-[48px] text-black w-[650px]"
              data-node-id="15:6295"
            >
              <p className="leading-[1.13] mb-0">Your next chapter could</p>
              <p className="leading-[1.13]">start with a look.</p>
            </div>
          </div>
          <div
            className="content-stretch flex flex-col items-start overflow-clip relative shrink-0 w-[360px]"
            data-node-id="15:6296"
            data-name="Context"
          >
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink-0 text-[#62625a] text-[16px] w-full"
              data-node-id="15:6297"
            >
              A glimpse of what you can explore. Use your interests, stage of
              study and location to find a place to begin.
            </p>
          </div>
        </div>
        <div
          className="content-stretch flex gap-[12px] items-center overflow-clip relative shrink-0 w-full"
          data-node-id="15:6298"
          data-name="Discovery filters"
        >
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex flex-[1_0_0] gap-[12px] h-[52px] items-center min-w-px overflow-clip px-[18px] relative rounded-[100px]"
            data-node-id="15:6299"
            data-name="Search"
          >
            <div
              className="relative shrink-0 size-[18px]"
              data-node-id="15:6643"
              data-name="search"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgSearch}
              />
            </div>
            <input
              aria-label="Search opportunities"
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative min-w-0 flex-1 text-[#62625a] text-[14px]"
              data-node-id="15:6301"
              placeholder="What would you like to explore?"
              type="search"
            />
          </div>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[24px] h-[52px] items-center overflow-clip px-[18px] relative rounded-[100px] shrink-0"
            data-node-id="15:6302"
            data-name="Filter"
          >
            <select
              aria-label="Interest or field"
              className="appearance-none bg-transparent font-['Inter:Regular'] text-[13px] text-black outline-none"
              data-node-id="15:6303"
              defaultValue=""
            >
              <option value="" disabled>
                Interest or field
              </option>
              <option>Study support</option>
              <option>Work experience</option>
              <option>Skills and training</option>
            </select>
            <div
              className="relative shrink-0 size-[16px]"
              data-node-id="15:6646"
              data-name="chevron-down"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgChevronDown}
              />
            </div>
          </div>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[24px] h-[52px] items-center overflow-clip px-[18px] relative rounded-[100px] shrink-0"
            data-node-id="15:6305"
            data-name="Filter"
          >
            <select
              aria-label="Study level"
              className="appearance-none bg-transparent font-['Inter:Regular'] text-[13px] text-black outline-none"
              data-node-id="15:6306"
              defaultValue=""
            >
              <option value="" disabled>
                Study level
              </option>
              <option>Undergraduate</option>
              <option>Postgraduate</option>
              <option>Open to beginners</option>
            </select>
            <div
              className="relative shrink-0 size-[16px]"
              data-node-id="15:6649"
              data-name="chevron-down"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgChevronDown}
              />
            </div>
          </div>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[24px] h-[52px] items-center overflow-clip px-[18px] relative rounded-[100px] shrink-0"
            data-node-id="15:6308"
            data-name="Filter"
          >
            <select
              aria-label="Location"
              className="appearance-none bg-transparent font-['Inter:Regular'] text-[13px] text-black outline-none"
              data-node-id="15:6309"
              defaultValue=""
            >
              <option value="" disabled>
                Location
              </option>
              <option>Online</option>
              <option>On site</option>
              <option>Hybrid</option>
            </select>
            <div
              className="relative shrink-0 size-[16px]"
              data-node-id="15:6652"
              data-name="chevron-down"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgChevronDown}
              />
            </div>
          </div>
        </div>
        <div
          className="content-stretch flex gap-[20px] items-start overflow-clip relative shrink-0 w-full"
          data-node-id="15:6311"
          data-name="Example results"
        >
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex flex-[1_0_0] flex-col gap-[22px] items-start min-w-px overflow-clip p-[26px] relative rounded-[20px]"
            data-node-id="15:6312"
            data-name="Illustrative opportunity"
          >
            <div
              className="content-stretch flex items-center justify-between overflow-clip relative shrink-0 w-full"
              data-node-id="15:6313"
              data-name="Category and save"
            >
              <div
                className="bg-[#fff5d9] content-stretch flex items-center justify-center overflow-clip relative rounded-[12px] shrink-0 size-[46px]"
                data-node-id="15:6314"
                data-name="Category icon"
              >
                <div
                  className="relative shrink-0 size-[24px]"
                  data-node-id="15:6655"
                  data-name="graduation-cap"
                >
                  <img
                    alt=""
                    className="absolute block inset-0 max-w-none size-full"
                    src={imgGraduationCap1}
                  />
                </div>
              </div>
              <div
                className="relative shrink-0 size-[20px]"
                data-node-id="15:6658"
                data-name="bookmark"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgBookmark}
                />
              </div>
            </div>
            <div
              className="[word-break:break-word] content-stretch flex flex-col gap-[12px] items-start not-italic overflow-clip relative shrink-0 w-full"
              data-node-id="15:6317"
              data-name="Opportunity details"
            >
              <p
                className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[#62625a] text-[12px] whitespace-nowrap"
                data-node-id="15:6318"
              >
                Scholarship
              </p>
              <div
                className="font-['Inter:Medium'] font-medium leading-[0] min-w-full relative shrink-0 text-[26px] text-black w-[min-content]"
                data-node-id="15:6319"
              >
                <p className="leading-[1.25] mb-0">A little support.</p>
                <p className="leading-[1.25]">More room to learn.</p>
              </div>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.6] min-w-full relative shrink-0 text-[#62625a] text-[14px] w-[min-content]"
                data-node-id="15:6320"
              >
                An example study-support award for students continuing their
                undergraduate education.
              </p>
            </div>
            <div
              className="content-stretch flex gap-[8px] items-start overflow-clip relative shrink-0"
              data-node-id="15:6321"
              data-name="Metadata"
            >
              <div
                className="bg-[#f7f6f1] content-stretch flex items-start overflow-clip px-[11px] py-[6px] relative rounded-[100px] shrink-0"
                data-node-id="15:6322"
                data-name="Tag"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink-0 text-[#292925] text-[12px] whitespace-nowrap"
                  data-node-id="15:6323"
                >
                  Study support
                </p>
              </div>
              <div
                className="bg-[#f7f6f1] content-stretch flex items-start overflow-clip px-[11px] py-[6px] relative rounded-[100px] shrink-0"
                data-node-id="15:6324"
                data-name="Tag"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink-0 text-[#292925] text-[12px] whitespace-nowrap"
                  data-node-id="15:6325"
                >
                  Annual award
                </p>
              </div>
            </div>
            <div
              className="content-stretch flex gap-[8px] items-center overflow-clip relative shrink-0"
              data-node-id="15:6326"
              data-name="Audience"
            >
              <div
                className="relative shrink-0 size-[16px]"
                data-node-id="15:6661"
                data-name="users"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgUsers}
                />
              </div>
              <p
                className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[12px] whitespace-nowrap"
                data-node-id="15:6328"
              >
                Undergraduate students
              </p>
            </div>
            <div
              className="bg-[#e4e3dc] h-px relative shrink-0 w-full"
              data-node-id="15:6329"
              data-name="Divider"
            />
            <div
              className="content-stretch flex items-start justify-between overflow-clip relative shrink-0 w-full"
              data-node-id="15:6330"
              data-name="Example detail link"
            >
              <p
                className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[14px] text-black whitespace-nowrap"
                data-node-id="15:6331"
              >
                Explore this example
              </p>
              <div
                className="relative shrink-0 size-[18px]"
                data-node-id="15:6664"
                data-name="arrow-up-right"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgArrowUpRight1}
                />
              </div>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[11px] whitespace-nowrap"
              data-node-id="15:6333"
            >
              ILLUSTRATIVE EXAMPLE · NOT A LIVE LISTING
            </p>
          </div>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex flex-[1_0_0] flex-col gap-[22px] items-start min-w-px overflow-clip p-[26px] relative rounded-[20px]"
            data-node-id="15:6334"
            data-name="Illustrative opportunity"
          >
            <div
              className="content-stretch flex items-center justify-between overflow-clip relative shrink-0 w-full"
              data-node-id="15:6335"
              data-name="Category and save"
            >
              <div
                className="bg-[#fff5d9] content-stretch flex items-center justify-center overflow-clip relative rounded-[12px] shrink-0 size-[46px]"
                data-node-id="15:6336"
                data-name="Category icon"
              >
                <div
                  className="relative shrink-0 size-[24px]"
                  data-node-id="15:6667"
                  data-name="briefcase-business"
                >
                  <img
                    alt=""
                    className="absolute block inset-0 max-w-none size-full"
                    src={imgBriefcaseBusiness1}
                  />
                </div>
              </div>
              <div
                className="relative shrink-0 size-[20px]"
                data-node-id="15:6670"
                data-name="bookmark"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgBookmark}
                />
              </div>
            </div>
            <div
              className="[word-break:break-word] content-stretch flex flex-col gap-[12px] items-start not-italic overflow-clip relative shrink-0 w-full"
              data-node-id="15:6339"
              data-name="Opportunity details"
            >
              <p
                className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[#62625a] text-[12px] whitespace-nowrap"
                data-node-id="15:6340"
              >
                Internship
              </p>
              <div
                className="font-['Inter:Medium'] font-medium leading-[0] min-w-full relative shrink-0 text-[26px] text-black w-[min-content]"
                data-node-id="15:6341"
              >
                <p className="leading-[1.25] mb-0">Your first look at</p>
                <p className="leading-[1.25]">meaningful work.</p>
              </div>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.6] min-w-full relative shrink-0 text-[#62625a] text-[14px] w-[min-content]"
                data-node-id="15:6342"
              >
                An example placement exploring research, teamwork and day-to-day
                problem solving.
              </p>
            </div>
            <div
              className="content-stretch flex gap-[8px] items-start overflow-clip relative shrink-0"
              data-node-id="15:6343"
              data-name="Metadata"
            >
              <div
                className="bg-[#f7f6f1] content-stretch flex items-start overflow-clip px-[11px] py-[6px] relative rounded-[100px] shrink-0"
                data-node-id="15:6344"
                data-name="Tag"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink-0 text-[#292925] text-[12px] whitespace-nowrap"
                  data-node-id="15:6345"
                >
                  Hybrid experience
                </p>
              </div>
              <div
                className="bg-[#f7f6f1] content-stretch flex items-start overflow-clip px-[11px] py-[6px] relative rounded-[100px] shrink-0"
                data-node-id="15:6346"
                data-name="Tag"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink-0 text-[#292925] text-[12px] whitespace-nowrap"
                  data-node-id="15:6347"
                >
                  8–12 weeks
                </p>
              </div>
            </div>
            <div
              className="content-stretch flex gap-[8px] items-center overflow-clip relative shrink-0"
              data-node-id="15:6348"
              data-name="Audience"
            >
              <div
                className="relative shrink-0 size-[16px]"
                data-node-id="15:6673"
                data-name="users"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgUsers}
                />
              </div>
              <p
                className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[12px] whitespace-nowrap"
                data-node-id="15:6350"
              >
                Current students
              </p>
            </div>
            <div
              className="bg-[#e4e3dc] h-px relative shrink-0 w-full"
              data-node-id="15:6351"
              data-name="Divider"
            />
            <div
              className="content-stretch flex items-start justify-between overflow-clip relative shrink-0 w-full"
              data-node-id="15:6352"
              data-name="Example detail link"
            >
              <p
                className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[14px] text-black whitespace-nowrap"
                data-node-id="15:6353"
              >
                Explore this example
              </p>
              <div
                className="relative shrink-0 size-[18px]"
                data-node-id="15:6676"
                data-name="arrow-up-right"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgArrowUpRight1}
                />
              </div>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[11px] whitespace-nowrap"
              data-node-id="15:6355"
            >
              ILLUSTRATIVE EXAMPLE · NOT A LIVE LISTING
            </p>
          </div>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex flex-[1_0_0] flex-col gap-[22px] items-start min-w-px overflow-clip p-[26px] relative rounded-[20px]"
            data-node-id="15:6356"
            data-name="Illustrative opportunity"
          >
            <div
              className="content-stretch flex items-center justify-between overflow-clip relative shrink-0 w-full"
              data-node-id="15:6357"
              data-name="Category and save"
            >
              <div
                className="bg-[#fff5d9] content-stretch flex items-center justify-center overflow-clip relative rounded-[12px] shrink-0 size-[46px]"
                data-node-id="15:6358"
                data-name="Category icon"
              >
                <div
                  className="relative shrink-0 size-[24px]"
                  data-node-id="15:6679"
                  data-name="book-open"
                >
                  <img
                    alt=""
                    className="absolute block inset-0 max-w-none size-full"
                    src={imgBookOpen1}
                  />
                </div>
              </div>
              <div
                className="relative shrink-0 size-[20px]"
                data-node-id="15:6682"
                data-name="bookmark"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgBookmark}
                />
              </div>
            </div>
            <div
              className="[word-break:break-word] content-stretch flex flex-col gap-[12px] items-start not-italic overflow-clip relative shrink-0 w-full"
              data-node-id="15:6361"
              data-name="Opportunity details"
            >
              <p
                className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[#62625a] text-[12px] whitespace-nowrap"
                data-node-id="15:6362"
              >
                Training program
              </p>
              <div
                className="font-['Inter:Medium'] font-medium leading-[0] min-w-full relative shrink-0 text-[26px] text-black w-[min-content]"
                data-node-id="15:6363"
              >
                <p className="leading-[1.25] mb-0">A new skill.</p>
                <p className="leading-[1.25]">A fresh direction.</p>
              </div>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.6] min-w-full relative shrink-0 text-[#62625a] text-[14px] w-[min-content]"
                data-node-id="15:6364"
              >
                An example beginner-friendly program in digital skills, built
                around a practical project.
              </p>
            </div>
            <div
              className="content-stretch flex gap-[8px] items-start overflow-clip relative shrink-0"
              data-node-id="15:6365"
              data-name="Metadata"
            >
              <div
                className="bg-[#f7f6f1] content-stretch flex items-start overflow-clip px-[11px] py-[6px] relative rounded-[100px] shrink-0"
                data-node-id="15:6366"
                data-name="Tag"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink-0 text-[#292925] text-[12px] whitespace-nowrap"
                  data-node-id="15:6367"
                >
                  Online learning
                </p>
              </div>
              <div
                className="bg-[#f7f6f1] content-stretch flex items-start overflow-clip px-[11px] py-[6px] relative rounded-[100px] shrink-0"
                data-node-id="15:6368"
                data-name="Tag"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink-0 text-[#292925] text-[12px] whitespace-nowrap"
                  data-node-id="15:6369"
                >
                  6 weeks
                </p>
              </div>
            </div>
            <div
              className="content-stretch flex gap-[8px] items-center overflow-clip relative shrink-0"
              data-node-id="15:6370"
              data-name="Audience"
            >
              <div
                className="relative shrink-0 size-[16px]"
                data-node-id="15:6685"
                data-name="users"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgUsers}
                />
              </div>
              <p
                className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[12px] whitespace-nowrap"
                data-node-id="15:6372"
              >
                Open to beginners
              </p>
            </div>
            <div
              className="bg-[#e4e3dc] h-px relative shrink-0 w-full"
              data-node-id="15:6373"
              data-name="Divider"
            />
            <div
              className="content-stretch flex items-start justify-between overflow-clip relative shrink-0 w-full"
              data-node-id="15:6374"
              data-name="Example detail link"
            >
              <p
                className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[14px] text-black whitespace-nowrap"
                data-node-id="15:6375"
              >
                Explore this example
              </p>
              <div
                className="relative shrink-0 size-[18px]"
                data-node-id="15:6688"
                data-name="arrow-up-right"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgArrowUpRight1}
                />
              </div>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[11px] whitespace-nowrap"
              data-node-id="15:6377"
            >
              ILLUSTRATIVE EXAMPLE · NOT A LIVE LISTING
            </p>
          </div>
        </div>
        <div
          className="content-stretch flex items-center justify-between overflow-clip relative shrink-0 w-full"
          data-node-id="15:6378"
          data-name="Browse invitation"
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.6] not-italic relative shrink-0 text-[#62625a] text-[12px] w-[690px]"
            data-node-id="15:6379"
          >
            These examples show the kinds of paths Beyond helps you explore.
            They are not verified opportunities or open applications.
          </p>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[14px] h-[52px] items-center overflow-clip px-[24px] relative rounded-[100px] shrink-0"
            data-node-id="15:6380"
            data-name="Call to action"
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[15px] text-black whitespace-nowrap"
              data-node-id="15:6381"
            >
              Explore all opportunities
            </p>
            <div
              className="relative shrink-0 size-[20px]"
              data-node-id="15:6691"
              data-name="arrow-up-right"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgArrowUpRight}
              />
            </div>
          </div>
        </div>
      </div>
      <div
        className="content-stretch flex gap-[100px] items-center overflow-clip px-[80px] py-[96px] relative shrink-0 w-full"
        data-node-id="15:6383"
        data-name="Understand your fit"
      >
        <div
          className="bg-[#fff5d9] content-stretch flex flex-col gap-[24px] items-start p-[32px] relative rounded-[28px] shrink-0 w-[544px]"
          data-node-id="15:6384"
          data-name="Eligibility preview"
        >
          <div
            className="content-stretch flex items-center justify-between overflow-clip relative shrink-0 w-full"
            data-node-id="15:6385"
            data-name="Preview label"
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[12px] text-black whitespace-nowrap"
              data-node-id="15:6386"
            >
              A CLOSER LOOK
            </p>
            <div
              className="relative shrink-0 size-[22px]"
              data-node-id="15:6694"
              data-name="scan-search"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgScanSearch}
              />
            </div>
          </div>
          <div
            className="bg-white content-stretch flex flex-col gap-[24px] items-start overflow-clip p-[28px] relative rounded-[20px] shadow-[0px_12px_32px_0px_rgba(34,34,15,0.08)] shrink-0 w-full"
            data-node-id="15:6388"
            data-name="Eligibility card"
          >
            <div
              className="content-stretch flex flex-col gap-[10px] items-start overflow-clip relative shrink-0 w-full"
              data-node-id="15:6389"
              data-name="Title"
            >
              <div
                className="bg-[#fff5d9] content-stretch flex items-start overflow-clip px-[11px] py-[6px] relative rounded-[100px] shrink-0"
                data-node-id="15:6390"
                data-name="Tag"
              >
                <p
                  className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink-0 text-[#292925] text-[12px] whitespace-nowrap"
                  data-node-id="15:6391"
                >
                  Illustrative eligibility guide
                </p>
              </div>
              <p
                className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] min-w-full not-italic relative shrink-0 text-[26px] text-black w-[min-content]"
                data-node-id="15:6392"
              >
                Could this be a fit for me?
              </p>
              <p
                className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-full not-italic relative shrink-0 text-[#62625a] text-[14px] w-[min-content]"
                data-node-id="15:6393"
              >
                A few things to look for before you apply.
              </p>
            </div>
            <div
              className="content-stretch flex gap-[14px] items-start overflow-clip relative shrink-0 w-full"
              data-node-id="15:6394"
              data-name="Eligibility question"
            >
              <div
                className="bg-[#e9eddf] content-stretch flex items-center justify-center overflow-clip relative rounded-[100px] shrink-0 size-[24px]"
                data-node-id="15:6395"
                data-name="Check marker"
              >
                <div
                  className="relative shrink-0 size-[14px]"
                  data-node-id="15:6697"
                  data-name="check"
                >
                  <img
                    alt=""
                    className="absolute block inset-0 max-w-none size-full"
                    src={imgCheck}
                  />
                </div>
              </div>
              <div
                className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[5px] items-start min-w-px not-italic overflow-clip relative"
                data-node-id="15:6397"
                data-name="Requirement"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[14px] text-black whitespace-nowrap"
                  data-node-id="15:6398"
                >
                  Who can apply?
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.5] min-w-full relative shrink-0 text-[#62625a] text-[13px] w-[min-content]"
                  data-node-id="15:6399"
                >
                  Study level, field and experience
                </p>
              </div>
            </div>
            <div
              className="content-stretch flex gap-[14px] items-start overflow-clip relative shrink-0 w-full"
              data-node-id="15:6400"
              data-name="Eligibility question"
            >
              <div
                className="bg-[#e9eddf] content-stretch flex items-center justify-center overflow-clip relative rounded-[100px] shrink-0 size-[24px]"
                data-node-id="15:6401"
                data-name="Check marker"
              >
                <div
                  className="relative shrink-0 size-[14px]"
                  data-node-id="15:6700"
                  data-name="check"
                >
                  <img
                    alt=""
                    className="absolute block inset-0 max-w-none size-full"
                    src={imgCheck}
                  />
                </div>
              </div>
              <div
                className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[5px] items-start min-w-px not-italic overflow-clip relative"
                data-node-id="15:6403"
                data-name="Requirement"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[14px] text-black whitespace-nowrap"
                  data-node-id="15:6404"
                >
                  Where is it available?
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.5] min-w-full relative shrink-0 text-[#62625a] text-[13px] w-[min-content]"
                  data-node-id="15:6405"
                >
                  Location, nationality or residency rules
                </p>
              </div>
            </div>
            <div
              className="content-stretch flex gap-[14px] items-start overflow-clip relative shrink-0 w-full"
              data-node-id="15:6406"
              data-name="Eligibility question"
            >
              <div
                className="bg-[#e9eddf] content-stretch flex items-center justify-center overflow-clip relative rounded-[100px] shrink-0 size-[24px]"
                data-node-id="15:6407"
                data-name="Check marker"
              >
                <div
                  className="relative shrink-0 size-[14px]"
                  data-node-id="15:6703"
                  data-name="check"
                >
                  <img
                    alt=""
                    className="absolute block inset-0 max-w-none size-full"
                    src={imgCheck}
                  />
                </div>
              </div>
              <div
                className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[5px] items-start min-w-px not-italic overflow-clip relative"
                data-node-id="15:6409"
                data-name="Requirement"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[14px] text-black whitespace-nowrap"
                  data-node-id="15:6410"
                >
                  What will I need?
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.5] min-w-full relative shrink-0 text-[#62625a] text-[13px] w-[min-content]"
                  data-node-id="15:6411"
                >
                  Documents, time commitment and deadlines
                </p>
              </div>
            </div>
            <div
              className="bg-[#e4e3dc] h-px relative shrink-0 w-full"
              data-node-id="15:6412"
              data-name="Divider"
            />
            <div
              className="content-stretch flex gap-[10px] items-start overflow-clip relative shrink-0 w-full"
              data-node-id="15:6413"
              data-name="Provider reminder"
            >
              <div
                className="relative shrink-0 size-[18px]"
                data-node-id="15:6706"
                data-name="info"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgInfo}
                />
              </div>
              <p
                className="[word-break:break-word] flex-[1_0_0] font-['Inter:Regular'] font-normal leading-[1.5] min-w-px not-italic relative text-[#62625a] text-[12px]"
                data-node-id="15:6415"
              >
                Not an eligibility decision. The provider’s criteria are the
                source of truth.
              </p>
            </div>
          </div>
        </div>
        <div
          className="content-stretch flex flex-[1_0_0] flex-col gap-[24px] items-start min-w-px overflow-clip relative"
          data-node-id="15:6416"
          data-name="Clarity message"
        >
          <div
            className="content-stretch flex gap-[10px] items-center overflow-clip relative shrink-0"
            data-node-id="15:6417"
            data-name="Section label"
          >
            <div
              className="relative shrink-0 size-[16px]"
              data-node-id="15:6709"
              data-name="asterisk"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgAsterisk}
              />
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[12px] uppercase whitespace-nowrap"
              data-node-id="15:6419"
            >
              Less guesswork. More clarity.
            </p>
          </div>
          <div
            className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[0] min-w-full not-italic relative shrink-0 text-[48px] text-black w-[min-content]"
            data-node-id="15:6420"
          >
            <p className="leading-[1.13] mb-0">“Is this for me?”</p>
            <p className="leading-[1.13]">Let’s make it clearer.</p>
          </div>
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-full not-italic relative shrink-0 text-[#62625a] text-[17px] w-[min-content]"
            data-node-id="15:6421"
          >
            You shouldn’t have to decode an opportunity to know whether it’s
            worth a closer look.
          </p>
          <div
            className="content-stretch flex flex-col gap-[26px] items-start overflow-clip relative shrink-0 w-full"
            data-node-id="15:6422"
            data-name="Ways to check fit"
          >
            <div
              className="content-stretch flex gap-[16px] items-start overflow-clip relative shrink-0 w-full"
              data-node-id="15:6423"
              data-name="Fit principle"
            >
              <div
                className="relative shrink-0 size-[20px]"
                data-node-id="15:6712"
                data-name="arrow-up-right"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgArrowUpRight}
                />
              </div>
              <div
                className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[7px] items-start min-w-px not-italic overflow-clip relative"
                data-node-id="15:6425"
                data-name="Explanation"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[17px] text-black w-full"
                  data-node-id="15:6426"
                >
                  Start with what matters to you
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink-0 text-[#62625a] text-[14px] w-full"
                  data-node-id="15:6427"
                >
                  Explore by interest, study stage and where you want to go —
                  not just what you already know.
                </p>
              </div>
            </div>
            <div
              className="content-stretch flex gap-[16px] items-start overflow-clip relative shrink-0 w-full"
              data-node-id="15:6428"
              data-name="Fit principle"
            >
              <div
                className="relative shrink-0 size-[20px]"
                data-node-id="15:6715"
                data-name="arrow-up-right"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgArrowUpRight}
                />
              </div>
              <div
                className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[7px] items-start min-w-px not-italic overflow-clip relative"
                data-node-id="15:6430"
                data-name="Explanation"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[17px] text-black w-full"
                  data-node-id="15:6431"
                >
                  Make the requirements make sense
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink-0 text-[#62625a] text-[14px] w-full"
                  data-node-id="15:6432"
                >
                  Look at study level, location, experience and required
                  documents before investing your time.
                </p>
              </div>
            </div>
            <div
              className="content-stretch flex gap-[16px] items-start overflow-clip relative shrink-0 w-full"
              data-node-id="15:6433"
              data-name="Fit principle"
            >
              <div
                className="relative shrink-0 size-[20px]"
                data-node-id="15:6718"
                data-name="arrow-up-right"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgArrowUpRight}
                />
              </div>
              <div
                className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[7px] items-start min-w-px not-italic overflow-clip relative"
                data-node-id="15:6435"
                data-name="Explanation"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[17px] text-black w-full"
                  data-node-id="15:6436"
                >
                  Keep the final check in your hands
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink-0 text-[#62625a] text-[14px] w-full"
                  data-node-id="15:6437"
                >
                  Always confirm eligibility, dates and details with the
                  opportunity provider before applying.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
      <div
        className="bg-[#171914] content-stretch flex flex-col gap-[48px] items-start overflow-clip px-[80px] py-[88px] relative shrink-0 w-full"
        id="guidance"
        data-node-id="15:6438"
        data-name="Practical next steps"
      >
        <div
          className="content-stretch flex items-end justify-between overflow-clip relative shrink-0 w-full"
          data-node-id="15:6439"
          data-name="Guidance introduction"
        >
          <div
            className="content-stretch flex flex-col gap-[20px] items-start overflow-clip relative shrink-0 w-[760px]"
            data-node-id="15:6440"
            data-name="Heading"
          >
            <div
              className="content-stretch flex gap-[10px] items-center overflow-clip relative shrink-0"
              data-node-id="15:6441"
              data-name="Section label"
            >
              <div
                className="relative shrink-0 size-[16px]"
                data-node-id="15:6721"
                data-name="asterisk"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgAsterisk}
                />
              </div>
              <p
                className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[#bcbeb4] text-[12px] uppercase whitespace-nowrap"
                data-node-id="15:6443"
              >
                From possibility to a plan
              </p>
            </div>
            <div
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[0] min-w-full not-italic relative shrink-0 text-[48px] text-white w-[min-content]"
              data-node-id="15:6444"
            >
              <p className="leading-[1.13] mb-0">Big possibilities.</p>
              <p className="leading-[1.13]">Small, doable steps.</p>
            </div>
          </div>
          <div
            className="content-stretch flex flex-col items-start overflow-clip relative shrink-0 w-[360px]"
            data-node-id="15:6445"
            data-name="Supporting message"
          >
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink-0 text-[#bcbeb4] text-[16px] w-full"
              data-node-id="15:6446"
            >
              You don’t have to figure everything out at once. Beyond helps you
              turn “maybe” into a clear place to start.
            </p>
          </div>
        </div>
        <div
          className="content-stretch flex gap-[32px] items-start overflow-clip relative shrink-0 w-full"
          data-node-id="15:6447"
          data-name="Journey"
        >
          <div
            className="border-[#62625a] border-solid border-t content-stretch flex flex-[1_0_0] flex-col gap-[24px] items-start min-w-px overflow-clip pt-[24px] relative"
            data-node-id="15:6448"
            data-name="Guidance step"
          >
            <div
              className="content-stretch flex items-center justify-between overflow-clip relative shrink-0 w-full"
              data-node-id="15:6449"
              data-name="Step marker"
            >
              <p
                className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#fdbf2d] text-[14px] whitespace-nowrap"
                data-node-id="15:6450"
              >
                01
              </p>
              <div
                className="relative shrink-0 size-[26px]"
                data-node-id="15:6724"
                data-name="compass"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgCompass2}
                />
              </div>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink-0 text-[25px] text-white w-full"
              data-node-id="15:6452"
            >
              Find a starting point
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink-0 text-[#bcbeb4] text-[15px] w-full"
              data-node-id="15:6453"
            >
              Tell us what you’re curious about. Explore paths that connect with
              your interests and goals.
            </p>
            <p
              className="[word-break:break-word] font-['Lora:Italic'] font-normal italic leading-[normal] relative shrink-0 text-[#fdbf2d] text-[15px] w-full"
              data-node-id="15:6454"
            >
              Start broad. Curiosity counts.
            </p>
          </div>
          <div
            className="border-[#62625a] border-solid border-t content-stretch flex flex-[1_0_0] flex-col gap-[24px] items-start min-w-px overflow-clip pt-[24px] relative"
            data-node-id="15:6455"
            data-name="Guidance step"
          >
            <div
              className="content-stretch flex items-center justify-between overflow-clip relative shrink-0 w-full"
              data-node-id="15:6456"
              data-name="Step marker"
            >
              <p
                className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#fdbf2d] text-[14px] whitespace-nowrap"
                data-node-id="15:6457"
              >
                02
              </p>
              <div
                className="relative shrink-0 size-[26px]"
                data-node-id="15:6727"
                data-name="bookmark-check"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgBookmarkCheck}
                />
              </div>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink-0 text-[25px] text-white w-full"
              data-node-id="15:6459"
            >
              Make your shortlist
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink-0 text-[#bcbeb4] text-[15px] w-full"
              data-node-id="15:6460"
            >
              Save what catches your eye. Compare requirements, commitments and
              application dates.
            </p>
            <p
              className="[word-break:break-word] font-['Lora:Italic'] font-normal italic leading-[normal] relative shrink-0 text-[#fdbf2d] text-[15px] w-full"
              data-node-id="15:6461"
            >
              A few good possibilities are enough.
            </p>
          </div>
          <div
            className="border-[#62625a] border-solid border-t content-stretch flex flex-[1_0_0] flex-col gap-[24px] items-start min-w-px overflow-clip pt-[24px] relative"
            data-node-id="15:6462"
            data-name="Guidance step"
          >
            <div
              className="content-stretch flex items-center justify-between overflow-clip relative shrink-0 w-full"
              data-node-id="15:6463"
              data-name="Step marker"
            >
              <p
                className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#fdbf2d] text-[14px] whitespace-nowrap"
                data-node-id="15:6464"
              >
                03
              </p>
              <div
                className="relative shrink-0 size-[26px]"
                data-node-id="15:6730"
                data-name="footprints"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgFootprints}
                />
              </div>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink-0 text-[25px] text-white w-full"
              data-node-id="15:6466"
            >
              Take the next step
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink-0 text-[#bcbeb4] text-[15px] w-full"
              data-node-id="15:6467"
            >
              Break the application into smaller tasks. Gather your documents,
              prepare and apply with the provider.
            </p>
            <p
              className="[word-break:break-word] font-['Lora:Italic'] font-normal italic leading-[normal] relative shrink-0 text-[#fdbf2d] text-[15px] w-full"
              data-node-id="15:6468"
            >
              One step at a time is still forward.
            </p>
          </div>
        </div>
        <div
          className="content-stretch flex gap-[24px] items-center overflow-clip relative shrink-0 w-full"
          data-node-id="15:6469"
          data-name="Guidance action"
        >
          <div
            className="bg-[#fdbf2d] border border-[rgba(0,0,0,0)] border-solid content-stretch flex gap-[14px] h-[52px] items-center overflow-clip px-[24px] relative rounded-[100px] shrink-0"
            data-node-id="15:6470"
            data-name="Call to action"
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[15px] text-black whitespace-nowrap"
              data-node-id="15:6471"
            >
              Find your next step
            </p>
            <div
              className="relative shrink-0 size-[20px]"
              data-node-id="15:6733"
              data-name="arrow-up-right"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgArrowUpRight}
              />
            </div>
          </div>
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#bcbeb4] text-[13px] whitespace-nowrap"
            data-node-id="15:6473"
          >
            No perfect plan required.
          </p>
        </div>
      </div>
      <div
        className="content-stretch flex flex-col gap-[48px] items-start overflow-clip px-[80px] py-[88px] relative shrink-0 w-full"
        data-node-id="15:6474"
        data-name="A more human way forward"
      >
        <div
          className="content-stretch flex gap-[60px] items-center overflow-clip relative shrink-0 w-full"
          data-node-id="15:6475"
          data-name="Introduction"
        >
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-[18px] items-start min-w-px overflow-clip relative"
            data-node-id="15:6476"
            data-name="Heading"
          >
            <div
              className="content-stretch flex gap-[10px] items-center overflow-clip relative shrink-0"
              data-node-id="15:6477"
              data-name="Section label"
            >
              <div
                className="relative shrink-0 size-[16px]"
                data-node-id="15:6736"
                data-name="asterisk"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgAsterisk}
                />
              </div>
              <p
                className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[12px] uppercase whitespace-nowrap"
                data-node-id="15:6479"
              >
                Built around real questions
              </p>
            </div>
            <div
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[0] min-w-full not-italic relative shrink-0 text-[44px] text-black w-[min-content]"
              data-node-id="15:6480"
            >
              <p className="leading-[1.13] mb-0">A little less overwhelming.</p>
              <p className="leading-[1.13]">A lot more possible.</p>
            </div>
          </div>
          <div
            className="[word-break:break-word] font-['Lora:Italic'] font-normal italic leading-[0] relative shrink-0 text-[#62625a] text-[24px] w-[310px]"
            data-node-id="15:6481"
          >
            <p className="leading-[1.45] mb-0">Not a race to do more.</p>
            <p className="leading-[1.45]">A way to see more clearly.</p>
          </div>
        </div>
        <div
          className="content-stretch flex gap-[40px] items-start overflow-clip relative shrink-0 w-full"
          data-node-id="15:6482"
          data-name="Reassurance principles"
        >
          <div
            className="border-[#e4e3dc] border-solid border-t content-stretch flex flex-[1_0_0] flex-col gap-[18px] items-start min-w-px overflow-clip pt-[24px] relative"
            data-node-id="15:6483"
            data-name="Reassurance"
          >
            <div
              className="relative shrink-0 size-[30px]"
              data-node-id="15:6739"
              data-name="lightbulb"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgLightbulb}
              />
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] min-w-full not-italic relative shrink-0 text-[#62625a] text-[13px] w-[min-content]"
              data-node-id="15:6485"
            >
              “I don’t know where to start.”
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] min-w-full not-italic relative shrink-0 text-[22px] text-black w-[min-content]"
              data-node-id="15:6486"
            >
              Begin with a little curiosity.
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-full not-italic relative shrink-0 text-[#62625a] text-[15px] w-[min-content]"
              data-node-id="15:6487"
            >
              You don’t need a fixed career goal. A subject you enjoy or a skill
              you want to try is a good starting point.
            </p>
          </div>
          <div
            className="border-[#e4e3dc] border-solid border-t content-stretch flex flex-[1_0_0] flex-col gap-[18px] items-start min-w-px overflow-clip pt-[24px] relative"
            data-node-id="15:6488"
            data-name="Reassurance"
          >
            <div
              className="relative shrink-0 size-[30px]"
              data-node-id="15:6742"
              data-name="list-filter"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgListFilter}
              />
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] min-w-full not-italic relative shrink-0 text-[#62625a] text-[13px] w-[min-content]"
              data-node-id="15:6490"
            >
              “There’s just so much out there.”
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] min-w-full not-italic relative shrink-0 text-[22px] text-black w-[min-content]"
              data-node-id="15:6491"
            >
              Less noise. More relevance.
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-full not-italic relative shrink-0 text-[#62625a] text-[15px] w-[min-content]"
              data-node-id="15:6492"
            >
              Bring the details that matter into focus, so exploring feels more
              manageable and less like an endless search.
            </p>
          </div>
          <div
            className="border-[#e4e3dc] border-solid border-t content-stretch flex flex-[1_0_0] flex-col gap-[18px] items-start min-w-px overflow-clip pt-[24px] relative"
            data-node-id="15:6493"
            data-name="Reassurance"
          >
            <div
              className="relative shrink-0 size-[30px]"
              data-node-id="15:6745"
              data-name="heart-handshake"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgHeartHandshake}
              />
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] min-w-full not-italic relative shrink-0 text-[#62625a] text-[13px] w-[min-content]"
              data-node-id="15:6495"
            >
              “I’m not sure I’m ready.”
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] min-w-full not-italic relative shrink-0 text-[22px] text-black w-[min-content]"
              data-node-id="15:6496"
            >
              You can grow into what’s next.
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-full not-italic relative shrink-0 text-[#62625a] text-[15px] w-[min-content]"
              data-node-id="15:6497"
            >
              Look for beginner-friendly paths and understand what’s needed. You
              don’t have to have it all figured out.
            </p>
          </div>
        </div>
      </div>
      <div
        className="content-stretch flex gap-[72px] items-center overflow-clip pb-[96px] pt-[24px] px-[80px] relative shrink-0 w-full"
        id="story"
        data-node-id="15:6498"
        data-name="Why Beyond exists"
      >
        <div
          className="content-stretch flex flex-col h-[556px] items-start overflow-clip relative rounded-[28px] shrink-0 w-[588px]"
          data-node-id="15:6499"
          data-name="Student story image"
        >
          <div
            className="absolute h-[556px] left-0 top-0 w-[588px]"
            data-node-id="15:6500"
            data-name="Learning together"
          >
            <img
              alt=""
              className="absolute inset-0 max-w-none object-cover pointer-events-none size-full"
              src={imgLearningTogether}
            />
          </div>
          <div
            className="absolute bg-white content-stretch flex gap-[10px] items-center left-[24px] overflow-clip px-[18px] py-[14px] rounded-[12px] top-[466px]"
            data-node-id="15:6501"
            data-name="Photo note"
          >
            <div
              className="relative shrink-0 size-[18px]"
              data-node-id="15:6748"
              data-name="sparkles"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgSparkles}
              />
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[13px] text-black whitespace-nowrap"
              data-node-id="15:6503"
            >
              There’s no single way to find your way.
            </p>
          </div>
        </div>
        <div
          className="content-stretch flex flex-[1_0_0] flex-col gap-[26px] items-start min-w-px overflow-clip relative"
          data-node-id="15:6504"
          data-name="Our belief"
        >
          <div
            className="content-stretch flex gap-[10px] items-center overflow-clip relative shrink-0"
            data-node-id="15:6505"
            data-name="Section label"
          >
            <div
              className="relative shrink-0 size-[16px]"
              data-node-id="15:6751"
              data-name="asterisk"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgAsterisk}
              />
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[12px] uppercase whitespace-nowrap"
              data-node-id="15:6507"
            >
              The belief behind Beyond
            </p>
          </div>
          <div
            className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[0] min-w-full not-italic relative shrink-0 text-[48px] text-black w-[min-content]"
            data-node-id="15:6508"
          >
            <p className="leading-[1.13] mb-0">Potential is everywhere.</p>
            <p className="leading-[1.13] mb-0">Possibility should</p>
            <p className="leading-[1.13]">be easier to find.</p>
          </div>
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-full not-italic relative shrink-0 text-[#62625a] text-[17px] w-[min-content]"
            data-node-id="15:6509"
          >
            Sometimes what stands between you and a next step isn’t motivation.
            It’s knowing what’s out there, what’s needed, or who to ask.
          </p>
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-full not-italic relative shrink-0 text-[#62625a] text-[17px] w-[min-content]"
            data-node-id="15:6510"
          >
            Beyond exists to make that space a little smaller. Not to tell you
            who to become, but to help you see more of what’s possible — and
            choose what feels right for you.
          </p>
          <div
            className="content-stretch flex gap-[18px] items-center overflow-clip pt-[10px] relative shrink-0 w-full"
            data-node-id="15:6511"
            data-name="Brand promise"
          >
            <div
              className="h-[28.45px] relative shrink-0 w-[64.5px]"
              data-node-id="15:6512"
              data-name="Beyond flourish"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgBeyondFlourish}
              />
            </div>
            <p
              className="[word-break:break-word] flex-[1_0_0] font-['Lora:Italic'] font-normal italic leading-[1.4] min-w-px relative text-[20px] text-black"
              data-node-id="15:6513"
            >
              You deserve the chance to discover it.
            </p>
          </div>
        </div>
      </div>
      <div
        className="bg-[#f7f6f1] content-stretch flex gap-[100px] items-start overflow-clip px-[80px] py-[88px] relative shrink-0 w-full"
        id="faq"
        data-node-id="15:6514"
        data-name="Frequently asked questions"
      >
        <div
          className="content-stretch flex flex-col gap-[24px] items-start overflow-clip relative shrink-0 w-[360px]"
          data-node-id="15:6515"
          data-name="FAQ introduction"
        >
          <div
            className="content-stretch flex gap-[10px] items-center overflow-clip relative shrink-0"
            data-node-id="15:6516"
            data-name="Section label"
          >
            <div
              className="relative shrink-0 size-[16px]"
              data-node-id="15:6754"
              data-name="asterisk"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgAsterisk}
              />
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[12px] uppercase whitespace-nowrap"
              data-node-id="15:6518"
            >
              A little more clarity
            </p>
          </div>
          <div
            className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[0] min-w-full not-italic relative shrink-0 text-[42px] text-black w-[min-content]"
            data-node-id="15:6519"
          >
            <p className="leading-[1.13] mb-0">Good questions.</p>
            <p className="leading-[1.13]">Honest answers.</p>
          </div>
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-full not-italic relative shrink-0 text-[#62625a] text-[16px] w-[min-content]"
            data-node-id="15:6520"
          >
            Starting something new comes with questions. Here are a few things
            worth knowing.
          </p>
          <div
            className="content-stretch flex gap-[12px] items-center overflow-clip pt-[8px] relative shrink-0"
            data-node-id="15:6521"
            data-name="Contact invitation"
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[14px] text-black whitespace-nowrap"
              data-node-id="15:6522"
            >
              Still curious? Get in touch
            </p>
            <div
              className="relative shrink-0 size-[18px]"
              data-node-id="15:6757"
              data-name="arrow-up-right"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgArrowUpRight1}
              />
            </div>
          </div>
        </div>
        <div
          className="content-stretch flex flex-[1_0_0] flex-col items-start min-w-px overflow-clip relative"
          data-node-id="15:6524"
          data-name="Questions and answers"
        >
          <div
            className="border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[12px] items-start overflow-clip py-[24px] relative shrink-0 w-full"
            data-node-id="15:6525"
            data-name="FAQ item"
          >
            <div
              className="content-stretch flex gap-[20px] items-center overflow-clip relative shrink-0 w-full"
              data-node-id="15:6526"
              data-name="Question"
            >
              <p
                className="[word-break:break-word] flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.4] min-w-px not-italic relative text-[18px] text-black"
                data-node-id="15:6527"
              >
                Who is Beyond for?
              </p>
              <div
                className="relative shrink-0 size-[18px]"
                data-node-id="15:6760"
                data-name="minus"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgMinus}
                />
              </div>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink-0 text-[#62625a] text-[14px] w-full"
              data-node-id="15:6529"
            >
              Students exploring what could come next — whether that means
              support for your studies, a first work experience, a new skill or
              a different direction. You don’t need a clear career plan to
              begin.
            </p>
          </div>
          <div
            className="border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[12px] items-start overflow-clip py-[24px] relative shrink-0 w-full"
            data-node-id="15:6530"
            data-name="FAQ item"
          >
            <div
              className="content-stretch flex gap-[20px] items-center overflow-clip relative shrink-0 w-full"
              data-node-id="15:6531"
              data-name="Question"
            >
              <p
                className="[word-break:break-word] flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.4] min-w-px not-italic relative text-[18px] text-black"
                data-node-id="15:6532"
              >
                What if I don’t know what I’m looking for?
              </p>
              <div
                className="relative shrink-0 size-[18px]"
                data-node-id="15:6763"
                data-name="minus"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgMinus}
                />
              </div>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink-0 text-[#62625a] text-[14px] w-full"
              data-node-id="15:6534"
            >
              Start with a subject you enjoy, a skill you’re curious about or a
              category that catches your eye. Exploring is a way to learn what
              interests you, not a commitment to one path.
            </p>
          </div>
          <div
            className="border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[12px] items-start overflow-clip py-[24px] relative shrink-0 w-full"
            data-node-id="15:6535"
            data-name="FAQ item"
          >
            <div
              className="content-stretch flex gap-[20px] items-center overflow-clip relative shrink-0 w-full"
              data-node-id="15:6536"
              data-name="Question"
            >
              <p
                className="[word-break:break-word] flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.4] min-w-px not-italic relative text-[18px] text-black"
                data-node-id="15:6537"
              >
                How do I know if I’m eligible?
              </p>
              <div
                className="relative shrink-0 size-[18px]"
                data-node-id="15:6766"
                data-name="minus"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgMinus}
                />
              </div>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink-0 text-[#62625a] text-[14px] w-full"
              data-node-id="15:6539"
            >
              Read the provider’s requirements for study level, location,
              experience and any other criteria. Beyond helps you know what to
              look for; the provider makes the final eligibility decision.
            </p>
          </div>
          <div
            className="border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[12px] items-start overflow-clip py-[24px] relative shrink-0 w-full"
            data-node-id="15:6540"
            data-name="FAQ item"
          >
            <div
              className="content-stretch flex gap-[20px] items-center overflow-clip relative shrink-0 w-full"
              data-node-id="15:6541"
              data-name="Question"
            >
              <p
                className="[word-break:break-word] flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.4] min-w-px not-italic relative text-[18px] text-black"
                data-node-id="15:6542"
              >
                Does Beyond award funding or select applicants?
              </p>
              <div
                className="relative shrink-0 size-[18px]"
                data-node-id="15:6769"
                data-name="minus"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgMinus}
                />
              </div>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink-0 text-[#62625a] text-[14px] w-full"
              data-node-id="15:6544"
            >
              No. Beyond is a discovery and guidance platform, not an
              opportunity provider. Scholarships, placements and other outcomes
              depend on each provider’s application and selection process.
            </p>
          </div>
          <div
            className="border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[12px] items-start overflow-clip py-[24px] relative shrink-0 w-full"
            data-node-id="15:6545"
            data-name="FAQ item"
          >
            <div
              className="content-stretch flex gap-[20px] items-center overflow-clip relative shrink-0 w-full"
              data-node-id="15:6546"
              data-name="Question"
            >
              <p
                className="[word-break:break-word] flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.4] min-w-px not-italic relative text-[18px] text-black"
                data-node-id="15:6547"
              >
                How do I apply to an opportunity?
              </p>
              <div
                className="relative shrink-0 size-[18px]"
                data-node-id="15:6772"
                data-name="minus"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgMinus}
                />
              </div>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink-0 text-[#62625a] text-[14px] w-full"
              data-node-id="15:6549"
            >
              Review the details, confirm the current deadline and requirements
              on the provider’s official site, and apply through their stated
              process. Keep a copy of your application and important dates.
            </p>
          </div>
        </div>
      </div>
      <div
        className="bg-[#fdbf2d] content-stretch flex gap-[80px] items-center overflow-clip p-[80px] relative shrink-0 w-full"
        data-node-id="15:6550"
        data-name="An invitation to begin"
      >
        <div
          className="content-stretch flex flex-col gap-[24px] items-start overflow-clip relative shrink-0 w-[810px]"
          data-node-id="15:6551"
          data-name="Final invitation"
        >
          <p
            className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[12px] text-black whitespace-nowrap"
            data-node-id="15:6552"
          >
            YOUR NEXT CHAPTER IS STILL OPEN
          </p>
          <div
            className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[0] min-w-full not-italic relative shrink-0 text-[60px] text-black w-[min-content]"
            data-node-id="15:6553"
          >
            <p className="leading-[1.1] mb-0">You don’t have to see the</p>
            <p className="leading-[1.1]">whole path. Just begin.</p>
          </div>
          <div
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[0] not-italic relative shrink-0 text-[17px] text-black w-[700px]"
            data-node-id="15:6554"
          >
            <p className="leading-[1.6] mb-0">
              There may be more possibilities for you than you see right now.
            </p>
            <p className="leading-[1.6]">Let’s find a place to start.</p>
          </div>
          <div
            className="content-stretch flex gap-[22px] items-center overflow-clip relative shrink-0"
            data-node-id="15:6555"
            data-name="Actions"
          >
            <div
              className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[14px] h-[52px] items-center overflow-clip px-[24px] relative rounded-[100px] shrink-0"
              data-node-id="15:6556"
              data-name="Call to action"
            >
              <p
                className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[15px] text-black whitespace-nowrap"
                data-node-id="15:6557"
              >
                Get started
              </p>
              <div
                className="relative shrink-0 size-[18px]"
                data-node-id="15:6558"
                data-name="Rocket"
              >
                <img
                  alt=""
                  className="absolute block inset-0 max-w-none size-full"
                  src={imgRocket}
                />
              </div>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[13px] text-black whitespace-nowrap"
              data-node-id="15:6559"
            >
              Explore at your own pace.
            </p>
          </div>
        </div>
        <div
          className="h-[300px] relative shrink-0 w-[360px]"
          data-node-id="15:6560"
          data-name="Open horizon motif"
        >
          <img
            alt=""
            className="absolute block inset-0 max-w-none size-full"
            src={imgOpenHorizonMotif}
          />
        </div>
      </div>
      <div
        className="bg-white content-stretch flex flex-col gap-[54px] items-start overflow-clip pb-[32px] pt-[64px] px-[80px] relative shrink-0 w-full"
        data-node-id="15:6565"
        data-name="Footer"
      >
        <div
          className="content-stretch flex gap-[80px] items-start overflow-clip relative shrink-0 w-full"
          data-node-id="15:6566"
          data-name="Footer content"
        >
          <div
            className="content-stretch flex flex-col gap-[18px] items-start overflow-clip relative shrink-0 w-[360px]"
            data-node-id="15:6567"
            data-name="Brand"
          >
            <div
              className="h-[61.982px] relative shrink-0 w-[160px]"
              data-node-id="15:6568"
              data-name="Beyond wordmark"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgBeyondWordmark1}
              />
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink-0 text-[18px] text-black whitespace-nowrap"
              data-node-id="15:6569"
            >
              See further. Go further.
            </p>
            <div
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[0] not-italic relative shrink-0 text-[#62625a] text-[14px] w-[290px]"
              data-node-id="15:6570"
            >
              <p className="leading-[1.6] mb-0">
                A little clarity. A new possibility.
              </p>
              <p className="leading-[1.6]">
                A next step that feels like yours.
              </p>
            </div>
          </div>
          <div
            className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[16px] items-start leading-[normal] min-w-px not-italic overflow-clip relative text-[14px] whitespace-nowrap"
            data-node-id="15:6571"
            data-name="Link group"
          >
            <p
              className="font-['Inter:Semi_Bold'] font-semibold relative shrink-0 text-black"
              data-node-id="15:6572"
            >
              Discover
            </p>
            <p
              className="font-['Inter:Regular'] font-normal relative shrink-0 text-[#62625a]"
              data-node-id="15:6573"
            >
              Scholarships
            </p>
            <p
              className="font-['Inter:Regular'] font-normal relative shrink-0 text-[#62625a]"
              data-node-id="15:6574"
            >
              Internships
            </p>
            <p
              className="font-['Inter:Regular'] font-normal relative shrink-0 text-[#62625a]"
              data-node-id="15:6575"
            >
              Training programs
            </p>
            <p
              className="font-['Inter:Regular'] font-normal relative shrink-0 text-[#62625a]"
              data-node-id="15:6576"
            >
              Competitions
            </p>
            <p
              className="font-['Inter:Regular'] font-normal relative shrink-0 text-[#62625a]"
              data-node-id="15:6577"
            >
              Fellowships
            </p>
          </div>
          <div
            className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[16px] items-start leading-[normal] min-w-px not-italic overflow-clip relative text-[14px] whitespace-nowrap"
            data-node-id="15:6578"
            data-name="Link group"
          >
            <p
              className="font-['Inter:Semi_Bold'] font-semibold relative shrink-0 text-black"
              data-node-id="15:6579"
            >
              Find your way
            </p>
            <p
              className="font-['Inter:Regular'] font-normal relative shrink-0 text-[#62625a]"
              data-node-id="15:6580"
            >
              How Beyond works
            </p>
            <p
              className="font-['Inter:Regular'] font-normal relative shrink-0 text-[#62625a]"
              data-node-id="15:6581"
            >
              Application guidance
            </p>
            <p
              className="font-['Inter:Regular'] font-normal relative shrink-0 text-[#62625a]"
              data-node-id="15:6582"
            >
              Eligibility explained
            </p>
            <p
              className="font-['Inter:Regular'] font-normal relative shrink-0 text-[#62625a]"
              data-node-id="15:6583"
            >
              Frequently asked questions
            </p>
          </div>
          <div
            className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[16px] items-start leading-[normal] min-w-px not-italic overflow-clip relative text-[14px] whitespace-nowrap"
            data-node-id="15:6584"
            data-name="Link group"
          >
            <p
              className="font-['Inter:Semi_Bold'] font-semibold relative shrink-0 text-black"
              data-node-id="15:6585"
            >
              Beyond
            </p>
            <p
              className="font-['Inter:Regular'] font-normal relative shrink-0 text-[#62625a]"
              data-node-id="15:6586"
            >
              Our story
            </p>
            <p
              className="font-['Inter:Regular'] font-normal relative shrink-0 text-[#62625a]"
              data-node-id="15:6587"
            >
              Contact us
            </p>
            <p
              className="font-['Inter:Regular'] font-normal relative shrink-0 text-[#62625a]"
              data-node-id="15:6588"
            >
              Instagram
            </p>
            <p
              className="font-['Inter:Regular'] font-normal relative shrink-0 text-[#62625a]"
              data-node-id="15:6589"
            >
              LinkedIn
            </p>
          </div>
        </div>
        <div
          className="bg-[#e4e3dc] h-px relative shrink-0 w-full"
          data-node-id="15:6590"
          data-name="Divider"
        />
        <div
          className="[word-break:break-word] content-stretch flex font-['Inter:Regular'] font-normal items-start justify-between leading-[normal] not-italic overflow-clip relative shrink-0 text-[#62625a] text-[12px] w-full whitespace-nowrap"
          data-node-id="15:6591"
          data-name="Legal"
        >
          <p className="relative shrink-0" data-node-id="15:6592">
            © 2026 Beyond. Room for what comes next.
          </p>
          <div
            className="content-stretch flex gap-[28px] items-start overflow-clip relative shrink-0"
            data-node-id="15:6593"
            data-name="Legal links"
          >
            <p className="relative shrink-0" data-node-id="15:6594">
              Privacy policy
            </p>
            <p className="relative shrink-0" data-node-id="15:6595">
              Terms of use
            </p>
            <p className="relative shrink-0" data-node-id="15:6596">
              Accessibility
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
