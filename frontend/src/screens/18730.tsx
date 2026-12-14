import { useEffect, useRef, useState } from "react"

const assetPathPrefix = "./assets"
const imgBeyondWordmark = `${assetPathPrefix}/ad021.svg`
const imgLogOut = `${assetPathPrefix}/c723e.svg`
const imgMarker = `${assetPathPrefix}/e958e.svg`
const imgPencil = `${assetPathPrefix}/86a21.svg`
const imgInfo = `${assetPathPrefix}/2e2a7.svg`
const imgDownload = `${assetPathPrefix}/21360.svg`
const imgArrowUpRight = `${assetPathPrefix}/d5a5d.svg`

const GUIDE_SECTIONS = [
  { id: "guide-section-profile", number: "01", title: "Review Strategic Profile Analysis" },
  { id: "guide-section-opportunities", number: "02", title: "Explore up to 5 checked opportunities" },
  { id: "guide-section-action-plan", number: "03", title: "Follow your Action Plan" },
  { id: "guide-section-advisor", number: "04", title: "Ask your Strategic Advisor" },
] as const

export default function Component10YourOpportunityManagementGuide() {
  const [activeSection, setActiveSection] = useState<string>(GUIDE_SECTIONS[0].id)
  const manualLockUntilRef = useRef<number>(0)

  useEffect(() => {
    const targets = GUIDE_SECTIONS
      .map((s) => document.getElementById(s.id))
      .filter((el): el is HTMLElement => el !== null)
    if (targets.length === 0) return

    const syncFromScroll = () => {
      if (Date.now() < manualLockUntilRef.current) return
      const docHeight = document.documentElement.scrollHeight
      if (docHeight > window.innerHeight && window.innerHeight + window.scrollY >= docHeight - 24) {
        setActiveSection(GUIDE_SECTIONS[GUIDE_SECTIONS.length - 1].id)
        return
      }
      if (window.scrollY < 48) {
        setActiveSection(GUIDE_SECTIONS[0].id)
        return
      }
      let current: string = GUIDE_SECTIONS[0].id
      for (const el of targets) {
        if (el.getBoundingClientRect().top <= 160) {
          current = el.id
        }
      }
      setActiveSection(current)
    }

    let observer: IntersectionObserver | null = null
    const visible = new Set<string>()
    if (typeof IntersectionObserver !== "undefined") {
      observer = new IntersectionObserver(
        (entries) => {
          for (const entry of entries) {
            if (entry.isIntersecting) visible.add(entry.target.id)
            else visible.delete(entry.target.id)
          }
          if (Date.now() < manualLockUntilRef.current) return
          const docHeight = document.documentElement.scrollHeight
          if (docHeight > window.innerHeight && window.innerHeight + window.scrollY >= docHeight - 24) {
            setActiveSection(GUIDE_SECTIONS[GUIDE_SECTIONS.length - 1].id)
            return
          }
          const next = GUIDE_SECTIONS.find((s) => visible.has(s.id))
          if (next) setActiveSection(next.id)
        },
        { rootMargin: "-15% 0px -65% 0px", threshold: 0 },
      )
      for (const el of targets) observer.observe(el)
    }

    const onScroll = () => {
      if (!observer) {
        syncFromScroll()
        return
      }
      if (Date.now() < manualLockUntilRef.current) return
      const docHeight = document.documentElement.scrollHeight
      if (docHeight > window.innerHeight && window.innerHeight + window.scrollY >= docHeight - 24) {
        setActiveSection(GUIDE_SECTIONS[GUIDE_SECTIONS.length - 1].id)
      } else if (window.scrollY < 48) {
        setActiveSection(GUIDE_SECTIONS[0].id)
      }
    }

    window.addEventListener("scroll", onScroll, { passive: true })
    return () => {
      observer?.disconnect()
      window.removeEventListener("scroll", onScroll)
    }
  }, [])

  const scrollToSection = (id: string) => {
    setActiveSection(id)
    manualLockUntilRef.current = Date.now() + 600
    document.getElementById(id)?.scrollIntoView?.({ behavior: "smooth", block: "start" })
  }

  return (
    <div
      className="bg-white content-stretch flex flex-col items-start relative size-full"
      data-node-id="27:18730"
      data-name="10 · Your Opportunity Management Guide"
    >
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex min-h-[104px] items-center flex-wrap justify-between gap-y-3 overflow-visible px-4 sm:px-6 md:px-[80px] py-4 lg:py-0 relative shrink w-full"
        data-node-id="27:18731"
        data-name="Beyond navigation"
      >
        <div
          className="h-[50.36px] relative shrink w-[130px]"
          data-node-id="27:18732"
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
          data-node-id="27:18733"
          data-name="Session navigation"
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18734"
           data-nav="/" role="link" tabIndex={0}>
            How it works
          </p>
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18735"
           data-nav="/guide" role="link" tabIndex={0}>
            Guidance
          </p>
          <div
            className="bg-[#e4e3dc] h-[20px] relative shrink w-px"
            data-node-id="27:18736"
            data-name="Divider"
          />
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[13px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18737"
          >
            Current session only
          </p>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-3 sm:px-[22px] relative rounded-[100px] shrink"
            data-node-id="27:18738"
            data-name="Action" data-action="end-session" role="button" tabIndex={0}
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
              data-node-id="27:18739"
            >
              End session
            </p>
            <div
              className="relative shrink size-[18px]"
              data-node-id="27:19405"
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
        data-node-id="27:18741"
        data-name="Session boundary"
      >
        <p
          className="font-['Inter:Regular'] font-normal relative shrink text-[#62625a]"
          data-node-id="27:18742"
        >
          No account needed. Inputs, reports, shortlist and chat are for this
          session only. Leaving or ending clears access.
        </p>
        <p
          className="font-['Inter:Medium'] font-medium relative shrink text-black"
          data-node-id="27:18743"
          hidden
        >
          Illustrative session · Maya Rao, fictional student
        </p>
      </div>
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex gap-x-4 gap-y-0 lg:gap-x-[32px] items-start flex-wrap overflow-visible px-4 sm:px-6 md:px-[80px] relative shrink w-full"
        data-node-id="27:18744"
        data-name="Session report tabs"
      >
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18745"
          data-name="Report tab" data-nav="/profile" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18746"
          >
            Strategic analysis
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18747"
          data-name="Report tab" data-nav="/opportunities" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18748"
          >
            Opportunities
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18749"
          data-name="Report tab" data-nav="/action-plan" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18750"
          >
            Action plan
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18751"
          data-name="Report tab" data-nav="/mission" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18752"
          >
            Weekly mission
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18753"
          data-name="Report tab" data-nav="/advisor" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18754"
          >
            Advisor
          </p>
        </div>
        <div
          className="border-[#fdbf2d] border-b-3 border-solid content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18755"
          data-name="Report tab" data-nav="/guide" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18756"
          >
            Guide
          </p>
        </div>
      </div>
      <div
        className="content-stretch flex flex-col gap-4 sm:gap-[36px] items-start overflow-visible pb-[72px] pt-[48px] px-4 sm:px-6 md:px-[80px] relative shrink w-full"
        data-node-id="27:18757"
        data-name="Page content"
      >
        <div
          className="content-stretch flex items-end overflow-visible relative shrink w-full"
          data-node-id="27:18758"
          data-name="Page introduction"
        >
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-[16px] items-start min-w-0 overflow-visible relative"
            data-node-id="27:18759"
            data-name="Heading and context"
          >
            <div
              className="content-stretch flex gap-[10px] items-center flex-wrap overflow-visible relative shrink"
              data-node-id="27:18760"
              data-name="Journey label"
            >
              <div
                className="relative shrink size-[6px]"
                data-node-id="27:18761"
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
                data-node-id="27:18762"
              >
                10 / A LITTLE MORE CLARITY
              </p>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[1.13] min-w-0 not-italic relative shrink text-[32px] sm:text-[48px] text-black w-full"
              data-node-id="27:18763"
            >
              Your Opportunity Management Guide
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] max-w-[950px] min-w-0 not-italic relative shrink text-[#62625a] text-[17px] w-full"
              data-node-id="27:18764"
            >
              Four steps to read your reports thoughtfully — and keep the final
              decisions in your hands.
            </p>
          </div>
        </div>
        <div
          className="content-stretch flex flex-col lg:flex-row gap-4 sm:gap-[64px] items-start flex-wrap overflow-visible relative shrink w-full"
          data-node-id="27:18765"
          data-name="Report reading layout"
        >
          <div
            className="content-stretch flex flex-col gap-3 sm:gap-[22px] items-start overflow-visible pt-[8px] relative lg:sticky lg:top-[28px] lg:self-start lg:max-h-[calc(100vh-56px)] lg:overflow-y-auto shrink w-full lg:w-[252px]"
            data-node-id="27:18766"
            data-name="Report contents"
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[#62625a] text-[11px] whitespace-normal sm:whitespace-nowrap"
              data-node-id="27:18767"
            >
              IN THIS REPORT
            </p>
            {GUIDE_SECTIONS.slice(0, 3).map((section) => {
              const isActive = activeSection === section.id
              return (
                <button
                  key={section.id}
                  type="button"
                  onClick={() => scrollToSection(section.id)}
                  aria-current={isActive ? "location" : undefined}
                  data-target-id={section.id}
                  className="[word-break:break-word] bg-transparent border-0 p-0 text-left content-stretch flex font-['Inter:Regular'] font-normal gap-[12px] items-start not-italic overflow-visible relative shrink w-full cursor-pointer transition-colors group"
                  data-name="Contents entry"
                >
                  <span
                    className={`leading-[normal] relative shrink text-[12px] w-[22px] ${
                      isActive
                        ? "font-['Inter:Semi_Bold'] font-semibold text-black"
                        : "text-[#62625a] group-hover:text-black"
                    }`}
                  >
                    {section.number}
                  </span>
                  <span
                    className={`flex-[1_0_0] leading-[1.5] min-w-0 relative text-[13px] ${
                      isActive
                        ? "font-['Inter:Semi_Bold'] font-semibold text-black"
                        : "text-[#62625a] group-hover:text-black"
                    }`}
                  >
                    {section.title}
                  </span>
                </button>
              )
            })}
            <div
              className="[word-break:break-word] content-stretch flex font-['Inter:Regular'] font-normal gap-[12px] items-start flex-wrap not-italic overflow-visible relative shrink w-full"
              data-node-id="27:18777"
              data-name="Contents entry"
              hidden
            >
              <p
                className="leading-[normal] relative shrink text-[#62625a] text-[12px] w-[22px]"
                data-node-id="27:18778"
              >
                04
              </p>
              <p
                className="flex-[1_0_0] leading-[1.5] min-w-0 relative text-[13px] text-black"
                data-node-id="27:18779"
              >
                Generate or refresh Weekly Mission on demand
              </p>
            </div>
            {(() => {
              const section = GUIDE_SECTIONS[3]
              const isActive = activeSection === section.id
              return (
                <button
                  key={section.id}
                  type="button"
                  onClick={() => scrollToSection(section.id)}
                  aria-current={isActive ? "location" : undefined}
                  data-target-id={section.id}
                  data-node-id="27:18780"
                  className="[word-break:break-word] bg-transparent border-0 p-0 text-left content-stretch flex font-['Inter:Regular'] font-normal gap-[12px] items-start not-italic overflow-visible relative shrink w-full cursor-pointer transition-colors group"
                  data-name="Contents entry"
                >
                  <span
                    className={`leading-[normal] relative shrink text-[12px] w-[22px] ${
                      isActive
                        ? "font-['Inter:Semi_Bold'] font-semibold text-black"
                        : "text-[#62625a] group-hover:text-black"
                    }`}
                    data-node-id="27:18781"
                  >
                    {section.number}
                  </span>
                  <span
                    className={`flex-[1_0_0] leading-[1.5] min-w-0 relative text-[13px] ${
                      isActive
                        ? "font-['Inter:Semi_Bold'] font-semibold text-black"
                        : "text-[#62625a] group-hover:text-black"
                    }`}
                    data-node-id="27:18782"
                  >
                    {section.title}
                  </span>
                </button>
              )
            })()}
            <div
              className="bg-[#e4e3dc] h-px relative shrink w-full"
              data-node-id="27:18783"
              data-name="Divider"
            />
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#62625a] text-[13px] w-full"
              data-node-id="27:18784"
            >
              Based on your four session inputs. Guidance, not an admissions
              decision.
            </p>
            <div
              className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-3 sm:px-[22px] relative rounded-[100px] shrink"
              data-node-id="27:18785"
              data-name="Action" data-nav="/edit-inputs" role="link" tabIndex={0}
            >
              <p
                className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
                data-node-id="27:18786"
              >
                Edit inputs
              </p>
              <div
                className="relative shrink size-[18px]"
                data-node-id="27:19408"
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
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-[4px] items-start min-w-0 overflow-visible relative"
            data-node-id="27:18788"
            data-name="Report body"
          >
            <div
              className="[word-break:break-word] bg-[#fff5d9] content-stretch flex flex-col gap-[15px] items-start overflow-visible p-4 sm:p-[28px] relative rounded-[16px] shrink w-full"
              data-node-id="27:18789"
              data-name="Guide introduction"
            >
              <p
                className="font-['Inter:Medium'] font-medium leading-[normal] not-italic relative shrink text-[30px] text-black w-full"
                data-node-id="27:18790"
              >
                Not more pressure. A clearer place to begin.
              </p>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink text-[#292925] text-[15px] w-full"
                data-node-id="27:18791"
              >
                Beyond connects your story, primary field, career goals, and
                immediate priority into a clear set of strategy reports. You
                choose what to explore, verify, and act on next.
              </p>
              <p
                className="font-['Lora:Italic'] font-normal italic leading-[normal] relative shrink text-[#62625a] text-[18px] w-full"
                data-node-id="27:18792"
              >
                One step at a time is still forward.
              </p>
            </div>
            <div
              id="guide-section-profile"
              className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[16px] items-start not-italic overflow-visible pb-[30px] pt-[28px] relative scroll-mt-[24px] shrink w-full"
              data-node-id="27:18793"
              data-name="Review Strategic Profile Analysis"
            >
              <div
                className="content-stretch flex gap-[14px] items-baseline overflow-visible relative shrink w-full"
                data-node-id="27:18794"
                data-name="Section heading"
              >
                <p
                  className="font-['Inter:Regular'] font-normal leading-[normal] relative shrink text-[#62625a] text-[13px] w-[30px]"
                  data-node-id="27:18795"
                >
                  01
                </p>
                <p
                  className="flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 relative text-[24px] text-black"
                  data-node-id="27:18796"
                >
                  Review Strategic Profile Analysis
                </p>
              </div>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#292925] text-[15px] w-full"
                data-node-id="27:18797"
              >
                Begin with your strengths, supporting evidence, and open
                questions across the ten profile sections — especially academic
                readiness, global fit, and critical gaps.
              </p>
              <div
                className="content-stretch flex flex-col gap-[7px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:18798"
                data-name="Evidence"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                  data-node-id="27:18799"
                >
                  Read missing evidence as a checklist, not a rejection
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                  data-node-id="27:18800"
                >
                  Unestablished details — such as language scores, transcript
                  alignment, or research depth — show where your inputs need
                  clarification or follow-up. Use those unknowns to plan what to
                  verify next.
                </p>
              </div>
            </div>
            <div
              id="guide-section-opportunities"
              className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[16px] items-start not-italic overflow-visible pb-[30px] pt-[28px] relative scroll-mt-[24px] shrink w-full"
              data-node-id="27:18801"
              data-name="Explore 10–15 recommendations"
            >
              <div
                className="content-stretch flex gap-[14px] items-baseline overflow-visible relative shrink w-full"
                data-node-id="27:18802"
                data-name="Section heading"
              >
                <p
                  className="font-['Inter:Regular'] font-normal leading-[normal] relative shrink text-[#62625a] text-[13px] w-[30px]"
                  data-node-id="27:18803"
                >
                  02
                </p>
                <p
                  className="flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 relative text-[24px] text-black"
                  data-node-id="27:18804"
                >
                  Explore up to 5 checked opportunities
                </p>
              </div>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#292925] text-[15px] w-full"
                data-node-id="27:18805"
              >
                The scout report reviews up to 5 opportunities against source
                pages. Start with two or three strong matches rather than the
                most famous names, and open each detail view for strengths,
                concerns, application tips, funding, deadlines, and the official
                source.
              </p>
              <div
                className="content-stretch flex flex-col gap-[7px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:18806"
                data-name="Evidence"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                  data-node-id="27:18807"
                >
                  Read scores as relevance, not admission odds
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                  data-node-id="27:18808"
                >
                  A high compatibility score estimates alignment with your
                  stated priority, field, and experience. It is not an admission
                  probability or percentile, and it cannot resolve an unknown
                  prerequisite or funding gap.
                </p>
              </div>
              <div
                className="content-stretch flex flex-col gap-[7px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:18809"
                data-name="Evidence"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                  data-node-id="27:18810"
                >
                  Verify before investing time
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                  data-node-id="27:18811"
                >
                  Confirm degree-entry rules, citizenship or residency
                  restrictions, language evidence, costs, funding terms, and
                  deadlines directly on the provider’s official site. Items
                  marked “To verify” have no identified official source and
                  require manual confirmation.
                </p>
              </div>
            </div>
            <div
              id="guide-section-action-plan"
              className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[16px] items-start not-italic overflow-visible pb-[30px] pt-[28px] relative scroll-mt-[24px] shrink w-full"
              data-node-id="27:18812"
              data-name="Follow your 6–12-month Action Plan"
            >
              <div
                className="content-stretch flex gap-[14px] items-baseline overflow-visible relative shrink w-full"
                data-node-id="27:18813"
                data-name="Section heading"
              >
                <p
                  className="font-['Inter:Regular'] font-normal leading-[normal] relative shrink text-[#62625a] text-[13px] w-[30px]"
                  data-node-id="27:18814"
                >
                  03
                </p>
                <p
                  className="flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 relative text-[24px] text-black"
                  data-node-id="27:18815"
                >
                  Follow your Action Plan
                </p>
              </div>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#292925] text-[15px] w-full"
                data-node-id="27:18816"
              >
                Use the 30-day and 3–6-month steps to turn long-term goals into
                realistic preparation. Confirm entry requirements first, then
                strengthen your CV, statements, references, and portfolio around
                verified provider cycles.
              </p>
              <div
                className="content-stretch flex flex-col gap-[7px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:18817"
                data-name="Evidence"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                  data-node-id="27:18818"
                >
                  Focus on relevant proof, not extra volume
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                  data-node-id="27:18819"
                >
                  One well-documented project, research sample, or mentor review
                  tied to your goal carries more weight than unrelated
                  certificates. Keep your individual contributions and current
                  limitations clear.
                </p>
              </div>
            </div>
            <div
              className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[16px] items-start not-italic overflow-visible pb-[30px] pt-[28px] relative shrink w-full"
              data-node-id="27:18820"
              data-name="Generate or refresh Weekly Mission on demand"
              hidden
            >
              <div
                className="content-stretch flex gap-[14px] items-baseline overflow-visible relative shrink w-full"
                data-node-id="27:18821"
                data-name="Section heading"
              >
                <p
                  className="font-['Inter:Regular'] font-normal leading-[normal] relative shrink text-[#62625a] text-[13px] w-[30px]"
                  data-node-id="27:18822"
                >
                  04
                </p>
                <p
                  className="flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 relative text-[24px] text-black"
                  data-node-id="27:18823"
                >
                  Generate or refresh Weekly Mission on demand
                </p>
              </div>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#292925] text-[15px] w-full"
                data-node-id="27:18824"
              >
                Select “Refresh this week’s report” whenever you want a new
                weekly mission in the current session. Nothing runs on a
                schedule: there is no 24/7 scouting, automatic weekly report,
                email alert or delivery after you leave. A refresh uses the
                current inputs and the prior reports; source status and unknowns
                should remain visible.
              </p>
              <div
                className="content-stretch flex flex-col gap-[7px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:18825"
                data-name="Evidence"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                  data-node-id="27:18826"
                >
                  When nothing has changed, say so
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                  data-node-id="27:18827"
                >
                  Maya’s sample records no input changes or fresh source checks.
                  It shows four clearly illustrative candidate leads and no
                  verified deadline alerts. Refresh recommended after about 7
                  days, but always check official pages before applying. Absence
                  of an alert is not proof that no deadline is approaching.
                </p>
              </div>
            </div>
            <div
              id="guide-section-advisor"
              className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[16px] items-start not-italic overflow-visible pb-[30px] pt-[28px] relative scroll-mt-[24px] shrink w-full"
              data-node-id="27:18828"
              data-name="Ask your Strategic Advisor"
            >
              <div
                className="content-stretch flex gap-[14px] items-baseline overflow-visible relative shrink w-full"
                data-node-id="27:18829"
                data-name="Section heading"
              >
                <p
                  className="font-['Inter:Regular'] font-normal leading-[normal] relative shrink text-[#62625a] text-[13px] w-[30px]"
                  data-node-id="27:18830"
                >
                  04
                </p>
                <p
                  className="flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 relative text-[24px] text-black"
                  data-node-id="27:18831"
                >
                  Ask your Strategic Advisor
                </p>
              </div>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#292925] text-[15px] w-full"
                data-node-id="27:18832"
              >
                Ask how to frame your story, which gap to address first, or how
                specific opportunities compare. The advisor uses your inputs,
                analysis, scout report, and action plan from this session — it
                does not run live web searches and cannot confirm new deadlines
                in chat.
              </p>
              <div
                className="content-stretch flex flex-col gap-[7px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:18833"
                data-name="Evidence"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                  data-node-id="27:18834"
                >
                  Keep source checking separate from interpretation
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                  data-node-id="27:18835"
                >
                  Confirm live details on official provider pages, and use the
                  advisor to weigh trade-offs and plan your next move.
                </p>
              </div>
            </div>
            <div
              className="border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[16px] items-start overflow-visible pb-[30px] pt-[28px] relative shrink w-full"
              data-node-id="27:18836"
              data-name="If your direction changes"
            >
              <div
                className="content-stretch flex items-baseline overflow-visible relative shrink w-full"
                data-node-id="27:18837"
                data-name="Section heading"
              >
                <p
                  className="[word-break:break-word] flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 not-italic relative text-[24px] text-black"
                  data-node-id="27:18838"
                >
                  If your direction changes
                </p>
              </div>
              <p
                className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink text-[#292925] text-[15px] w-full"
                data-node-id="27:18839"
              >
                Update your four session inputs whenever your direction shifts.
                Downstream reports remain tied to earlier inputs until
                regenerated in sequence so outdated priorities never steer new
                decisions:
              </p>
              <div
                className="[word-break:break-word] bg-[#f7f6f1] content-stretch flex flex-col gap-[12px] items-start not-italic overflow-visible p-[22px] relative rounded-[16px] shrink w-full"
                data-node-id="27:18840"
                data-name="Regeneration order"
              >
                <p
                  className="font-['Inter:Medium'] font-medium leading-[1.6] relative shrink text-[16px] text-black w-full"
                  data-node-id="27:18841"
                >
                  Strategic Profile Analysis → Opportunity Scout Report →
                  Strategic Action Plan
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[13px] w-full"
                  data-node-id="27:18842"
                >
                  Regenerate in this order, then use the refreshed reports in
                  the advisor and re-check shortlist priorities against your
                  updated goals.
                </p>
              </div>
            </div>
            <div
              className="border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[16px] items-start overflow-visible pb-[30px] pt-[28px] relative shrink w-full"
              data-node-id="27:18843"
              data-name="Before you leave or end the session"
            >
              <div
                className="content-stretch flex items-baseline overflow-visible relative shrink w-full"
                data-node-id="27:18844"
                data-name="Section heading"
              >
                <p
                  className="[word-break:break-word] flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 not-italic relative text-[24px] text-black"
                  data-node-id="27:18845"
                >
                  Before you leave or end the session
                </p>
              </div>
              <div
                className="bg-[#fff5d9] content-stretch flex gap-[14px] items-start flex-wrap overflow-visible p-3 sm:p-[20px] relative rounded-[8px] shrink w-full"
                data-node-id="27:18846"
                data-name="Guidance note"
              >
                <div
                  className="relative shrink size-[20px]"
                  data-node-id="27:19411"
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
                  data-node-id="27:18848"
                  data-name="Message"
                >
                  <p
                    className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink text-[14px] text-black w-full"
                    data-node-id="27:18849"
                  >
                    Your session is not a saved workspace
                  </p>
                  <p
                    className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[13px] w-full"
                    data-node-id="27:18850"
                  >
                    Beyond does not store accounts or export your reports. Copy
                    any findings, links, or chat notes you want to keep before
                    closing or clicking End session — leaving clears access
                    for this visit.
                  </p>
                </div>
              </div>
              <div
                className="content-stretch flex gap-[12px] items-start flex-wrap overflow-visible relative shrink"
                data-node-id="27:18852"
                data-name="Guide actions"
              >
                <div
                  className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-3 sm:px-[22px] relative rounded-[100px] shrink"
                  data-node-id="27:18853"
                  data-name="Action"
                  hidden
                >
                  <p
                    className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
                    data-node-id="27:18854"
                  >
                    Download reports
                  </p>
                  <div
                    className="relative shrink size-[18px]"
                    data-node-id="27:19414"
                    data-name="download"
                  >
                    <img
                      alt=""
                      className="absolute block inset-0 max-w-none size-full"
                      src={imgDownload}
                    />
                  </div>
                </div>
                <div
                  className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-3 sm:px-[22px] relative rounded-[100px] shrink"
                  data-node-id="27:18856"
                  data-name="Action" data-action="end-session" role="button" tabIndex={0}
                >
                  <p
                    className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
                    data-node-id="27:18857"
                  >
                    End session
                  </p>
                  <div
                    className="relative shrink size-[18px]"
                    data-node-id="27:19417"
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
              className="bg-[#f7f6f1] content-stretch flex gap-4 sm:gap-4 sm:p-[28px] items-center flex-wrap overflow-visible p-4 sm:p-[28px] relative rounded-[16px] shrink w-full"
              data-node-id="27:18859"
              data-name="Next step"
            >
              <div
                className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[10px] items-start min-w-[160px] not-italic overflow-visible relative"
                data-node-id="27:18860"
                data-name="Invitation"
              >
                <p
                  className="font-['Inter:Medium'] font-medium leading-[1.3] relative shrink text-[24px] text-black w-full"
                  data-node-id="27:18861"
                >
                  Ready for one practical next step?
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                  data-node-id="27:18862"
                >
                  Ask the advisor to help you choose what matters now.
                </p>
              </div>
              <div
                className="bg-[#fdbf2d] content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-3 sm:px-[22px] relative rounded-[100px] shrink"
                data-node-id="27:18863"
                data-name="Action" data-nav="/advisor" role="link" tabIndex={0}
              >
                <p
                  className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
                  data-node-id="27:18864"
                >
                  Ask the advisor
                </p>
                <div
                  className="relative shrink size-[18px]"
                  data-node-id="27:19420"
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
        </div>
      </div>
      <div
        className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex font-normal items-start flex-wrap justify-between leading-[normal] overflow-visible px-4 sm:px-6 md:px-[80px] py-[28px] relative shrink text-[#62625a] w-full whitespace-normal sm:whitespace-nowrap"
        data-node-id="27:18866"
        data-name="Session footer"
      >
        <p
          className="font-['Lora:Italic'] italic relative shrink text-[15px]"
          data-node-id="27:18867"
        >
          A little clarity. A next step that feels like yours.
        </p>
        <p
          className="font-['Inter:Regular'] not-italic relative shrink text-[12px]"
          data-node-id="27:18868"
        >
          Beyond · No permanent profile or cross-session history
        </p>
      </div>
    </div>
  )
}
