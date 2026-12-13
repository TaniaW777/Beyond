const assetPathPrefix = "./assets"
const imgBeyondWordmark = `${assetPathPrefix}/ad021.svg`
const imgLogOut = `${assetPathPrefix}/c723e.svg`
const imgMarker = `${assetPathPrefix}/e958e.svg`
const imgRefreshCw = `${assetPathPrefix}/9e430.svg`
const imgInfo = `${assetPathPrefix}/2e2a7.svg`
const imgPencil = `${assetPathPrefix}/86a21.svg`
const imgArrowUpRight = `${assetPathPrefix}/d5a5d.svg`

export default function Component08WeeklyStrategicMissionReport() {
  return (
    <div
      className="bg-white content-stretch flex flex-col items-start relative size-full"
      data-node-id="27:18376"
      data-name="08 · Weekly Strategic Mission Report"
    >
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex min-h-[104px] items-center flex-wrap justify-between gap-y-3 overflow-visible px-4 sm:px-6 md:px-[80px] py-4 lg:py-0 relative shrink w-full"
        data-node-id="27:18377"
        data-name="Beyond navigation"
      >
        <div
          className="h-[50.36px] relative shrink w-[130px]"
          data-node-id="27:18378"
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
          data-node-id="27:18379"
          data-name="Session navigation"
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18380"
           data-nav="/" role="link" tabIndex={0}>
            How it works
          </p>
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18381"
           data-nav="/guide" role="link" tabIndex={0}>
            Guidance
          </p>
          <div
            className="bg-[#e4e3dc] h-[20px] relative shrink w-px"
            data-node-id="27:18382"
            data-name="Divider"
          />
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[13px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18383"
          >
            Current session only
          </p>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-[22px] relative rounded-[100px] shrink"
            data-node-id="27:18384"
            data-name="Action" data-action="end-session" role="button" tabIndex={0}
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
              data-node-id="27:18385"
            >
              End session
            </p>
            <div
              className="relative shrink size-[18px]"
              data-node-id="27:19366"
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
        data-node-id="27:18387"
        data-name="Session boundary"
      >
        <p
          className="font-['Inter:Regular'] font-normal relative shrink text-[#62625a]"
          data-node-id="27:18388"
        >
          No account needed. Inputs, reports, shortlist and chat are for this
          session only. Leaving or ending clears access.
        </p>
        <p
          className="font-['Inter:Medium'] font-medium relative shrink text-black"
          data-node-id="27:18389"
          hidden
        >
          Illustrative session · Maya Rao, fictional student
        </p>
      </div>
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex gap-x-4 gap-y-0 lg:gap-x-[32px] items-start flex-wrap overflow-visible px-4 sm:px-6 md:px-[80px] relative shrink w-full"
        data-node-id="27:18390"
        data-name="Session report tabs"
      >
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18391"
          data-name="Report tab" data-nav="/profile" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18392"
          >
            Strategic analysis
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18393"
          data-name="Report tab" data-nav="/opportunities" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18394"
          >
            Opportunities
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18395"
          data-name="Report tab" data-nav="/action-plan" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18396"
          >
            Action plan
          </p>
        </div>
        <div
          className="border-[#fdbf2d] border-b-3 border-solid content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18397"
          data-name="Report tab" data-nav="/mission" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18398"
          >
            Weekly mission
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18399"
          data-name="Report tab" data-nav="/advisor" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18400"
          >
            Advisor
          </p>
        </div>
        <div
          className="content-stretch flex items-start flex-wrap overflow-visible py-[20px] relative shrink"
          data-node-id="27:18401"
          data-name="Report tab" data-nav="/guide" role="link" tabIndex={0}
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[14px] whitespace-normal sm:whitespace-nowrap"
            data-node-id="27:18402"
          >
            Guide
          </p>
        </div>
      </div>
      <div
        className="content-stretch flex flex-col gap-[36px] items-start overflow-visible pb-[72px] pt-[48px] px-4 sm:px-6 md:px-[80px] relative shrink w-full"
        data-node-id="27:18403"
        data-name="Page content"
      >
        <div
          className="content-stretch flex gap-[40px] items-end overflow-visible relative shrink w-full"
          data-node-id="27:18404"
          data-name="Page introduction"
        >
          <div
            className="content-stretch flex flex-[1_0_0] flex-col gap-[16px] items-start min-w-0 overflow-visible relative"
            data-node-id="27:18405"
            data-name="Heading and context"
          >
            <div
              className="content-stretch flex gap-[10px] items-center flex-wrap overflow-visible relative shrink"
              data-node-id="27:18406"
              data-name="Journey label"
            >
              <div
                className="relative shrink size-[6px]"
                data-node-id="27:18407"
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
                data-node-id="27:18408"
              >
                08 / ONE WEEK, A CLEARER NEXT STEP
              </p>
            </div>
            <p
              className="[word-break:break-word] font-['Inter:Medium'] font-medium leading-[1.13] min-w-0 not-italic relative shrink text-[32px] sm:text-[48px] text-black w-full"
              data-node-id="27:18409"
            >
              Weekly Strategic Mission Report
            </p>
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] max-w-[950px] min-w-0 not-italic relative shrink text-[#62625a] text-[17px] w-full"
              data-node-id="27:18410"
              hidden
            >
              Based on current session inputs, the Strategic Profile Analysis,
              12 opportunity routes and the action plan. Generated or refreshed
              only when you ask — never on a background schedule.
            </p>
          </div>
          <div
            className="bg-[#fdbf2d] content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-[22px] relative rounded-[100px] shrink"
            data-node-id="27:18411"
            data-name="Action"
            hidden
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
              data-node-id="27:18412"
            >
              Refresh this week’s report
            </p>
            <div
              className="relative shrink size-[18px]"
              data-node-id="27:19369"
              data-name="refresh-cw"
            >
              <img
                alt=""
                className="absolute block inset-0 max-w-none size-full"
                src={imgRefreshCw}
              />
            </div>
          </div>
        </div>
        <div
          className="bg-[#fff5d9] content-stretch flex gap-[14px] items-start flex-wrap overflow-visible p-[20px] relative rounded-[8px] shrink w-full"
          data-node-id="27:18414"
          data-name="Guidance note"
        >
          <div
            className="relative shrink size-[20px]"
            data-node-id="27:19372"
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
            data-node-id="27:18416"
            data-name="Message"
          >
            <p
              className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink text-[14px] text-black w-full"
              data-node-id="27:18417"
            >
              Weekly Mission is planned for a later version.
            </p>
            <p
              className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[13px] w-full"
              data-node-id="27:18418"
            >
              Nothing on this page is generated yet.
            </p>
          </div>
        </div>
        <div
          className="content-stretch flex gap-4 sm:gap-4 sm:gap-[64px] items-start flex-wrap overflow-visible relative shrink w-full"
          data-node-id="27:18419"
          data-name="Report reading layout"
        >
          <div
            className="content-stretch flex flex-col gap-[22px] items-start overflow-visible pt-[8px] relative shrink w-[252px]"
            data-node-id="27:18420"
            data-name="Report contents"
            hidden
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[#62625a] text-[11px] whitespace-normal sm:whitespace-nowrap"
              data-node-id="27:18421"
            >
              IN THIS REPORT
            </p>
            <div
              className="[word-break:break-word] content-stretch flex font-['Inter:Regular'] font-normal gap-[12px] items-start flex-wrap not-italic overflow-visible relative shrink w-full"
              data-node-id="27:18422"
              data-name="Contents entry"
            >
              <p
                className="leading-[normal] relative shrink text-[#62625a] text-[12px] w-[22px]"
                data-node-id="27:18423"
              >
                01
              </p>
              <p
                className="flex-[1_0_0] leading-[1.5] min-w-0 relative text-[13px] text-black"
                data-node-id="27:18424"
              >
                This Week’s Top Priority
              </p>
            </div>
            <div
              className="[word-break:break-word] content-stretch flex font-['Inter:Regular'] font-normal gap-[12px] items-start flex-wrap not-italic overflow-visible relative shrink w-full"
              data-node-id="27:18425"
              data-name="Contents entry"
            >
              <p
                className="leading-[normal] relative shrink text-[#62625a] text-[12px] w-[22px]"
                data-node-id="27:18426"
              >
                02
              </p>
              <p
                className="flex-[1_0_0] leading-[1.5] min-w-0 relative text-[13px] text-black"
                data-node-id="27:18427"
              >
                Newly Discovered Opportunities
              </p>
            </div>
            <div
              className="[word-break:break-word] content-stretch flex font-['Inter:Regular'] font-normal gap-[12px] items-start flex-wrap not-italic overflow-visible relative shrink w-full"
              data-node-id="27:18428"
              data-name="Contents entry"
            >
              <p
                className="leading-[normal] relative shrink text-[#62625a] text-[12px] w-[22px]"
                data-node-id="27:18429"
              >
                03
              </p>
              <p
                className="flex-[1_0_0] leading-[1.5] min-w-0 relative text-[13px] text-black"
                data-node-id="27:18430"
              >
                Immediate Actions This Week
              </p>
            </div>
            <div
              className="[word-break:break-word] content-stretch flex font-['Inter:Regular'] font-normal gap-[12px] items-start flex-wrap not-italic overflow-visible relative shrink w-full"
              data-node-id="27:18431"
              data-name="Contents entry"
            >
              <p
                className="leading-[normal] relative shrink text-[#62625a] text-[12px] w-[22px]"
                data-node-id="27:18432"
              >
                04
              </p>
              <p
                className="flex-[1_0_0] leading-[1.5] min-w-0 relative text-[13px] text-black"
                data-node-id="27:18433"
              >
                Momentum Builders
              </p>
            </div>
            <div
              className="[word-break:break-word] content-stretch flex font-['Inter:Regular'] font-normal gap-[12px] items-start flex-wrap not-italic overflow-visible relative shrink w-full"
              data-node-id="27:18434"
              data-name="Contents entry"
            >
              <p
                className="leading-[normal] relative shrink text-[#62625a] text-[12px] w-[22px]"
                data-node-id="27:18435"
              >
                05
              </p>
              <p
                className="flex-[1_0_0] leading-[1.5] min-w-0 relative text-[13px] text-black"
                data-node-id="27:18436"
              >
                Profile Evolution Check
              </p>
            </div>
            <div
              className="[word-break:break-word] content-stretch flex font-['Inter:Regular'] font-normal gap-[12px] items-start flex-wrap not-italic overflow-visible relative shrink w-full"
              data-node-id="27:18437"
              data-name="Contents entry"
            >
              <p
                className="leading-[normal] relative shrink text-[#62625a] text-[12px] w-[22px]"
                data-node-id="27:18438"
              >
                06
              </p>
              <p
                className="flex-[1_0_0] leading-[1.5] min-w-0 relative text-[13px] text-black"
                data-node-id="27:18439"
              >
                Strategic Positioning Update
              </p>
            </div>
            <div
              className="[word-break:break-word] content-stretch flex font-['Inter:Regular'] font-normal gap-[12px] items-start flex-wrap not-italic overflow-visible relative shrink w-full"
              data-node-id="27:18440"
              data-name="Contents entry"
            >
              <p
                className="leading-[normal] relative shrink text-[#62625a] text-[12px] w-[22px]"
                data-node-id="27:18441"
              >
                07
              </p>
              <p
                className="flex-[1_0_0] leading-[1.5] min-w-0 relative text-[13px] text-black"
                data-node-id="27:18442"
              >
                Deadline Alerts · next 2–4 weeks
              </p>
            </div>
            <div
              className="[word-break:break-word] content-stretch flex font-['Inter:Regular'] font-normal gap-[12px] items-start flex-wrap not-italic overflow-visible relative shrink w-full"
              data-node-id="27:18443"
              data-name="Contents entry"
            >
              <p
                className="leading-[normal] relative shrink text-[#62625a] text-[12px] w-[22px]"
                data-node-id="27:18444"
              >
                08
              </p>
              <p
                className="flex-[1_0_0] leading-[1.5] min-w-0 relative text-[13px] text-black"
                data-node-id="27:18445"
              >
                Opportunity Intelligence
              </p>
            </div>
            <div
              className="bg-[#e4e3dc] h-px relative shrink w-full"
              data-node-id="27:18446"
              data-name="Divider"
            />
            <p
              className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] min-w-0 not-italic relative shrink text-[#62625a] text-[13px] w-full"
              data-node-id="27:18447"
            >
              Based on this session’s five inputs. Guidance, not an admissions
              decision. Edit inputs to change direction.
            </p>
            <div
              className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-[22px] relative rounded-[100px] shrink"
              data-node-id="27:18448"
              data-name="Action"
            >
              <p
                className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
                data-node-id="27:18449"
              >
                Edit inputs
              </p>
              <div
                className="relative shrink size-[18px]"
                data-node-id="27:19375"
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
            data-node-id="27:18451"
            data-name="Report body"
          >
            <div
              className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[16px] items-start not-italic overflow-visible pb-[30px] pt-[28px] relative shrink w-full"
              data-node-id="27:18452"
              data-name="This Week’s Top Priority"
              hidden
            >
              <div
                className="content-stretch flex gap-[14px] items-baseline overflow-visible relative shrink w-full"
                data-node-id="27:18453"
                data-name="Section heading"
              >
                <p
                  className="font-['Inter:Regular'] font-normal leading-[normal] relative shrink text-[#62625a] text-[13px] w-[30px]"
                  data-node-id="27:18454"
                >
                  01
                </p>
                <p
                  className="flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 relative text-[24px] text-black"
                  data-node-id="27:18455"
                >
                  This Week’s Top Priority
                </p>
              </div>
              <div
                className="bg-[#fff5d9] content-stretch flex flex-col gap-[15px] items-start overflow-visible p-[28px] relative rounded-[16px] shrink w-full"
                data-node-id="27:18456"
                data-name="Weekly priority"
              >
                <p
                  className="font-['Inter:Medium'] font-medium leading-[1.3] relative shrink text-[28px] text-black w-full"
                  data-node-id="27:18457"
                >
                  Clarify English-language eligibility before polishing another
                  application.
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#292925] text-[15px] w-full"
                  data-node-id="27:18458"
                >
                  Maya’s language evidence is not established. First learn what
                  three realistic Master’s routes require; then decide whether a
                  test, documentation or waiver enquiry is needed. Keep project
                  documentation moving alongside this check — the two tasks
                  solve different problems.
                </p>
              </div>
            </div>
            <div
              className="border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[16px] items-start overflow-visible pb-[30px] pt-[28px] relative shrink w-full"
              data-node-id="27:18459"
              data-name="Newly Discovered Opportunities"
              hidden
            >
              <div
                className="[word-break:break-word] content-stretch flex gap-[14px] items-baseline not-italic overflow-visible relative shrink w-full"
                data-node-id="27:18460"
                data-name="Section heading"
              >
                <p
                  className="font-['Inter:Regular'] font-normal leading-[normal] relative shrink text-[#62625a] text-[13px] w-[30px]"
                  data-node-id="27:18461"
                >
                  02
                </p>
                <p
                  className="flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 relative text-[24px] text-black"
                  data-node-id="27:18462"
                >
                  Newly Discovered Opportunities
                </p>
              </div>
              <p
                className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink text-[#62625a] text-[15px] w-full"
                data-node-id="27:18463"
              >
                Four illustrative candidate leads for a future on-demand
                refresh. “Newly discovered” does not mean currently open or
                checked: no new verified opportunities can be claimed from this
                design example. Fit estimates below are not acceptance
                probabilities.
              </p>
              <div
                className="content-stretch flex flex-col gap-[16px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:18464"
                data-name="Four candidate leads"
              >
                <div
                  className="border border-[#e4e3dc] border-solid content-stretch flex flex-col gap-[13px] items-start overflow-visible p-[24px] relative rounded-[16px] shrink w-full"
                  data-node-id="27:18465"
                  data-name="Weekly opportunity"
                >
                  <div
                    className="content-stretch flex items-center flex-wrap justify-between overflow-visible relative shrink w-full"
                    data-node-id="27:18466"
                    data-name="Lead heading"
                  >
                    <p
                      className="[word-break:break-word] flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 not-italic relative text-[21px] text-black"
                      data-node-id="27:18467"
                    >
                      Geospatial ML thesis bursary
                    </p>
                    <div
                      className="bg-[#fff5d9] content-stretch flex items-start flex-wrap overflow-visible px-[11px] py-[6px] relative rounded-[100px] shrink"
                      data-node-id="27:18468"
                      data-name="Status"
                    >
                      <p
                        className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#292925] text-[12px] whitespace-normal sm:whitespace-nowrap"
                        data-node-id="27:18469"
                      >
                        86/100 fit
                      </p>
                    </div>
                  </div>
                  <p
                    className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[13px] w-full"
                    data-node-id="27:18470"
                  >
                    Illustrative Dutch university · geoinformation faculty ·
                    Master’s research/funding lead
                  </p>
                  <div
                    className="[word-break:break-word] content-stretch flex flex-col gap-[7px] items-start not-italic overflow-visible relative shrink w-full"
                    data-node-id="27:18471"
                    data-name="Evidence"
                  >
                    <p
                      className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                      data-node-id="27:18472"
                    >
                      Why relevant
                    </p>
                    <p
                      className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                      data-node-id="27:18473"
                    >
                      A geospatial thesis could let Maya deepen the flood-risk
                      project under supervision while pursuing the Master’s
                      priority.
                    </p>
                  </div>
                  <p
                    className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.6] not-italic relative shrink text-[#62625a] text-[13px] w-full"
                    data-node-id="27:18474"
                  >
                    Full living support, degree prerequisites and language
                    evidence remain unknown. Identify a real faculty call before
                    treating this as a funded place.
                  </p>
                  <div
                    className="[word-break:break-word] content-stretch flex gap-[24px] items-start flex-wrap not-italic overflow-visible relative shrink w-full"
                    data-node-id="27:18475"
                    data-name="Verification metadata"
                  >
                    <div
                      className="content-stretch flex flex-[1_0_0] flex-col gap-[7px] items-start min-w-0 overflow-visible relative"
                      data-node-id="27:18476"
                      data-name="Evidence"
                    >
                      <p
                        className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                        data-node-id="27:18477"
                      >
                        Link / official-source status
                      </p>
                      <p
                        className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                        data-node-id="27:18478"
                      >
                        To verify · no official link identified. Illustrative
                        lead, not a live listing.
                      </p>
                    </div>
                    <div
                      className="content-stretch flex flex-[1_0_0] flex-col gap-[7px] items-start min-w-0 overflow-visible relative"
                      data-node-id="27:18479"
                      data-name="Evidence"
                    >
                      <p
                        className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                        data-node-id="27:18480"
                      >
                        Deadline
                      </p>
                      <p
                        className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                        data-node-id="27:18481"
                      >
                        Unknown. Check the official cycle before planning an
                        application.
                      </p>
                    </div>
                  </div>
                </div>
                <div
                  className="border border-[#e4e3dc] border-solid content-stretch flex flex-col gap-[13px] items-start overflow-visible p-[24px] relative rounded-[16px] shrink w-full"
                  data-node-id="27:18482"
                  data-name="Weekly opportunity"
                >
                  <div
                    className="content-stretch flex items-center flex-wrap justify-between overflow-visible relative shrink w-full"
                    data-node-id="27:18483"
                    data-name="Lead heading"
                  >
                    <p
                      className="[word-break:break-word] flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 not-italic relative text-[21px] text-black"
                      data-node-id="27:18484"
                    >
                      Hydrology lab MSc assistantship
                    </p>
                    <div
                      className="bg-[#fff5d9] content-stretch flex items-start flex-wrap overflow-visible px-[11px] py-[6px] relative rounded-[100px] shrink"
                      data-node-id="27:18485"
                      data-name="Status"
                    >
                      <p
                        className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#292925] text-[12px] whitespace-normal sm:whitespace-nowrap"
                        data-node-id="27:18486"
                      >
                        83/100 fit
                      </p>
                    </div>
                  </div>
                  <p
                    className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[13px] w-full"
                    data-node-id="27:18487"
                  >
                    Illustrative Canadian university · water research group ·
                    Department-specific thesis Master’s lead
                  </p>
                  <div
                    className="[word-break:break-word] content-stretch flex flex-col gap-[7px] items-start not-italic overflow-visible relative shrink w-full"
                    data-node-id="27:18488"
                    data-name="Evidence"
                  >
                    <p
                      className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                      data-node-id="27:18489"
                    >
                      Why relevant
                    </p>
                    <p
                      className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                      data-node-id="27:18490"
                    >
                      A narrowly scoped lab could be more relevant than a broad
                      award: the existing flood-risk question offers a concrete
                      introduction.
                    </p>
                  </div>
                  <p
                    className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.6] not-italic relative shrink text-[#62625a] text-[13px] w-full"
                    data-node-id="27:18491"
                  >
                    Supervisor capacity, assistantship duties, tuition
                    deductions and guaranteed duration all need confirmation. No
                    place or funding is established.
                  </p>
                  <div
                    className="[word-break:break-word] content-stretch flex gap-[24px] items-start flex-wrap not-italic overflow-visible relative shrink w-full"
                    data-node-id="27:18492"
                    data-name="Verification metadata"
                  >
                    <div
                      className="content-stretch flex flex-[1_0_0] flex-col gap-[7px] items-start min-w-0 overflow-visible relative"
                      data-node-id="27:18493"
                      data-name="Evidence"
                    >
                      <p
                        className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                        data-node-id="27:18494"
                      >
                        Link / official-source status
                      </p>
                      <p
                        className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                        data-node-id="27:18495"
                      >
                        To verify · no official link identified. Illustrative
                        lead, not a live listing.
                      </p>
                    </div>
                    <div
                      className="content-stretch flex flex-[1_0_0] flex-col gap-[7px] items-start min-w-0 overflow-visible relative"
                      data-node-id="27:18496"
                      data-name="Evidence"
                    >
                      <p
                        className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                        data-node-id="27:18497"
                      >
                        Deadline
                      </p>
                      <p
                        className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                        data-node-id="27:18498"
                      >
                        Unknown. Check the official cycle before planning an
                        application.
                      </p>
                    </div>
                  </div>
                </div>
                <div
                  className="border border-[#e4e3dc] border-solid content-stretch flex flex-col gap-[13px] items-start overflow-visible p-[24px] relative rounded-[16px] shrink w-full"
                  data-node-id="27:18499"
                  data-name="Weekly opportunity"
                >
                  <div
                    className="content-stretch flex items-center flex-wrap justify-between overflow-visible relative shrink w-full"
                    data-node-id="27:18500"
                    data-name="Lead heading"
                  >
                    <p
                      className="[word-break:break-word] flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 not-italic relative text-[21px] text-black"
                      data-node-id="27:18501"
                    >
                      Environmental AI research placement
                    </p>
                    <div
                      className="bg-[#fff5d9] content-stretch flex items-start flex-wrap overflow-visible px-[11px] py-[6px] relative rounded-[100px] shrink"
                      data-node-id="27:18502"
                      data-name="Status"
                    >
                      <p
                        className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#292925] text-[12px] whitespace-normal sm:whitespace-nowrap"
                        data-node-id="27:18503"
                      >
                        73/100 fit
                      </p>
                    </div>
                  </div>
                  <p
                    className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[13px] w-full"
                    data-node-id="27:18504"
                  >
                    Illustrative Asian public research institute · Research
                    internship bridge
                  </p>
                  <div
                    className="[word-break:break-word] content-stretch flex flex-col gap-[7px] items-start not-italic overflow-visible relative shrink w-full"
                    data-node-id="27:18505"
                    data-name="Evidence"
                  >
                    <p
                      className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                      data-node-id="27:18506"
                    >
                      Why relevant
                    </p>
                    <p
                      className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                      data-node-id="27:18507"
                    >
                      Supervised evaluation work could address the
                      research-experience unknown if it fits around degree
                      preparation.
                    </p>
                  </div>
                  <p
                    className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.6] not-italic relative shrink text-[#62625a] text-[13px] w-full"
                    data-node-id="27:18508"
                  >
                    Eligibility for final-year students, stipend, travel and
                    supervision are unconfirmed. A bridge only — it does not
                    replace the Master’s priority.
                  </p>
                  <div
                    className="[word-break:break-word] content-stretch flex gap-[24px] items-start flex-wrap not-italic overflow-visible relative shrink w-full"
                    data-node-id="27:18509"
                    data-name="Verification metadata"
                  >
                    <div
                      className="content-stretch flex flex-[1_0_0] flex-col gap-[7px] items-start min-w-0 overflow-visible relative"
                      data-node-id="27:18510"
                      data-name="Evidence"
                    >
                      <p
                        className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                        data-node-id="27:18511"
                      >
                        Link / official-source status
                      </p>
                      <p
                        className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                        data-node-id="27:18512"
                      >
                        To verify · no official link identified. Illustrative
                        lead, not a live listing.
                      </p>
                    </div>
                    <div
                      className="content-stretch flex flex-[1_0_0] flex-col gap-[7px] items-start min-w-0 overflow-visible relative"
                      data-node-id="27:18513"
                      data-name="Evidence"
                    >
                      <p
                        className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                        data-node-id="27:18514"
                      >
                        Deadline
                      </p>
                      <p
                        className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                        data-node-id="27:18515"
                      >
                        Unknown. Check the official cycle before planning an
                        application.
                      </p>
                    </div>
                  </div>
                </div>
                <div
                  className="border border-[#e4e3dc] border-solid content-stretch flex flex-col gap-[13px] items-start overflow-visible p-[24px] relative rounded-[16px] shrink w-full"
                  data-node-id="27:18516"
                  data-name="Weekly opportunity"
                >
                  <div
                    className="content-stretch flex items-center flex-wrap justify-between overflow-visible relative shrink w-full"
                    data-node-id="27:18517"
                    data-name="Lead heading"
                  >
                    <p
                      className="[word-break:break-word] flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 not-italic relative text-[21px] text-black"
                      data-node-id="27:18518"
                    >
                      Responsible climate-data methods school
                    </p>
                    <div
                      className="bg-[#fff5d9] content-stretch flex items-start flex-wrap overflow-visible px-[11px] py-[6px] relative rounded-[100px] shrink"
                      data-node-id="27:18519"
                      data-name="Status"
                    >
                      <p
                        className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#292925] text-[12px] whitespace-normal sm:whitespace-nowrap"
                        data-node-id="27:18520"
                      >
                        68/100 fit
                      </p>
                    </div>
                  </div>
                  <p
                    className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink text-[#62625a] text-[13px] w-full"
                    data-node-id="27:18521"
                  >
                    Illustrative international research network · Short training
                    / financial-support lead
                  </p>
                  <div
                    className="[word-break:break-word] content-stretch flex flex-col gap-[7px] items-start not-italic overflow-visible relative shrink w-full"
                    data-node-id="27:18522"
                    data-name="Evidence"
                  >
                    <p
                      className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                      data-node-id="27:18523"
                    >
                      Why relevant
                    </p>
                    <p
                      className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                      data-node-id="27:18524"
                    >
                      A focused methods school could support evaluation and
                      uncertainty skills for the portfolio, without requiring a
                      new unrelated project.
                    </p>
                  </div>
                  <p
                    className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.6] not-italic relative shrink text-[#62625a] text-[13px] w-full"
                    data-node-id="27:18525"
                  >
                    Current event, fees, support and entry rules are unknown.
                    Keep optional unless it adds clear value without new
                    financial pressure.
                  </p>
                  <div
                    className="[word-break:break-word] content-stretch flex gap-[24px] items-start flex-wrap not-italic overflow-visible relative shrink w-full"
                    data-node-id="27:18526"
                    data-name="Verification metadata"
                  >
                    <div
                      className="content-stretch flex flex-[1_0_0] flex-col gap-[7px] items-start min-w-0 overflow-visible relative"
                      data-node-id="27:18527"
                      data-name="Evidence"
                    >
                      <p
                        className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                        data-node-id="27:18528"
                      >
                        Link / official-source status
                      </p>
                      <p
                        className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                        data-node-id="27:18529"
                      >
                        To verify · no official link identified. Illustrative
                        lead, not a live listing.
                      </p>
                    </div>
                    <div
                      className="content-stretch flex flex-[1_0_0] flex-col gap-[7px] items-start min-w-0 overflow-visible relative"
                      data-node-id="27:18530"
                      data-name="Evidence"
                    >
                      <p
                        className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                        data-node-id="27:18531"
                      >
                        Deadline
                      </p>
                      <p
                        className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                        data-node-id="27:18532"
                      >
                        Unknown. Check the official cycle before planning an
                        application.
                      </p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
            <div
              className="border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[16px] items-start overflow-visible pb-[30px] pt-[28px] relative shrink w-full"
              data-node-id="27:18533"
              data-name="Immediate Actions This Week"
              hidden
            >
              <div
                className="[word-break:break-word] content-stretch flex gap-[14px] items-baseline not-italic overflow-visible relative shrink w-full"
                data-node-id="27:18534"
                data-name="Section heading"
              >
                <p
                  className="font-['Inter:Regular'] font-normal leading-[normal] relative shrink text-[#62625a] text-[13px] w-[30px]"
                  data-node-id="27:18535"
                >
                  03
                </p>
                <p
                  className="flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 relative text-[24px] text-black"
                  data-node-id="27:18536"
                >
                  Immediate Actions This Week
                </p>
              </div>
              <div
                className="content-stretch flex flex-col gap-[22px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:18537"
                data-name="Four immediate actions"
              >
                <div
                  className="content-stretch flex gap-[16px] items-start flex-wrap overflow-visible relative shrink w-full"
                  data-node-id="27:18538"
                  data-name="Weekly action"
                >
                  <div
                    className="border border-[#e4e3dc] border-solid relative rounded-[4px] shrink size-[20px]"
                    data-node-id="27:18539"
                    data-name="Session checkbox"
                  />
                  <div
                    className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[8px] items-start min-w-0 not-italic overflow-visible relative"
                    data-node-id="27:18540"
                    data-name="Action detail"
                  >
                    <div
                      className="content-stretch flex flex-col gap-[7px] items-start overflow-visible relative shrink w-full"
                      data-node-id="27:18541"
                      data-name="Evidence"
                    >
                      <p
                        className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                        data-node-id="27:18542"
                      >
                        Check language rules for three routes
                      </p>
                      <p
                        className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                        data-node-id="27:18543"
                      >
                        Read the current consortium or centre pages. Record
                        accepted evidence and waiver conditions; send one
                        concise enquiry if needed.
                      </p>
                    </div>
                    <p
                      className="font-['Inter:Regular'] font-normal leading-[1.6] relative shrink text-[#62625a] text-[12px] w-full"
                      data-node-id="27:18544"
                    >
                      Deliverable: a three-route requirements matrix · 60–90 min
                      estimated
                    </p>
                  </div>
                </div>
                <div
                  className="content-stretch flex gap-[16px] items-start flex-wrap overflow-visible relative shrink w-full"
                  data-node-id="27:18545"
                  data-name="Weekly action"
                >
                  <div
                    className="border border-[#e4e3dc] border-solid relative rounded-[4px] shrink size-[20px]"
                    data-node-id="27:18546"
                    data-name="Session checkbox"
                  />
                  <div
                    className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[8px] items-start min-w-0 not-italic overflow-visible relative"
                    data-node-id="27:18547"
                    data-name="Action detail"
                  >
                    <div
                      className="content-stretch flex flex-col gap-[7px] items-start overflow-visible relative shrink w-full"
                      data-node-id="27:18548"
                      data-name="Evidence"
                    >
                      <p
                        className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                        data-node-id="27:18549"
                      >
                        Map the full cost of two routes
                      </p>
                      <p
                        className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                        data-node-id="27:18550"
                      >
                        Compare the Erasmus Mundus scholarship route and the
                        department-funded MSc lead. Separate tuition, living
                        support, travel and upfront costs.
                      </p>
                    </div>
                    <p
                      className="font-['Inter:Regular'] font-normal leading-[1.6] relative shrink text-[#62625a] text-[12px] w-full"
                      data-node-id="27:18551"
                    >
                      Deliverable: funding unknowns and provider questions · 60
                      min estimated
                    </p>
                  </div>
                </div>
                <div
                  className="content-stretch flex gap-[16px] items-start flex-wrap overflow-visible relative shrink w-full"
                  data-node-id="27:18552"
                  data-name="Weekly action"
                >
                  <div
                    className="border border-[#e4e3dc] border-solid relative rounded-[4px] shrink size-[20px]"
                    data-node-id="27:18553"
                    data-name="Session checkbox"
                  />
                  <div
                    className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[8px] items-start min-w-0 not-italic overflow-visible relative"
                    data-node-id="27:18554"
                    data-name="Action detail"
                  >
                    <div
                      className="content-stretch flex flex-col gap-[7px] items-start overflow-visible relative shrink w-full"
                      data-node-id="27:18555"
                      data-name="Evidence"
                    >
                      <p
                        className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                        data-node-id="27:18556"
                      >
                        Audit one flood-risk baseline
                      </p>
                      <p
                        className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                        data-node-id="27:18557"
                      >
                        Re-run the existing experiment. Check dataset
                        provenance, split design and leakage before adding
                        another model. Record missing pieces honestly.
                      </p>
                    </div>
                    <p
                      className="font-['Inter:Regular'] font-normal leading-[1.6] relative shrink text-[#62625a] text-[12px] w-full"
                      data-node-id="27:18558"
                    >
                      Deliverable: README outline and one results table · 2–3
                      hours estimated
                    </p>
                  </div>
                </div>
                <div
                  className="content-stretch flex gap-[16px] items-start flex-wrap overflow-visible relative shrink w-full"
                  data-node-id="27:18559"
                  data-name="Weekly action"
                >
                  <div
                    className="border border-[#e4e3dc] border-solid relative rounded-[4px] shrink size-[20px]"
                    data-node-id="27:18560"
                    data-name="Session checkbox"
                  />
                  <div
                    className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[8px] items-start min-w-0 not-italic overflow-visible relative"
                    data-node-id="27:18561"
                    data-name="Action detail"
                  >
                    <div
                      className="content-stretch flex flex-col gap-[7px] items-start overflow-visible relative shrink w-full"
                      data-node-id="27:18562"
                      data-name="Evidence"
                    >
                      <p
                        className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                        data-node-id="27:18563"
                      >
                        Ask for a bounded mentor review
                      </p>
                      <p
                        className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                        data-node-id="27:18564"
                      >
                        Share a one-page project note with a lecturer and ask
                        about evaluation design. Ask a potential referee whether
                        they would be willing to discuss future applications.
                      </p>
                    </div>
                    <p
                      className="font-['Inter:Regular'] font-normal leading-[1.6] relative shrink text-[#62625a] text-[12px] w-full"
                      data-node-id="27:18565"
                    >
                      Deliverable: two thoughtful messages, not a response quota
                      · 45 min estimated
                    </p>
                  </div>
                </div>
              </div>
              <p
                className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink text-[#62625a] text-[13px] w-full"
                data-node-id="27:18566"
              >
                Checks are for this session only. Effort estimates are planning
                aids, not service timers or official preparation requirements.
              </p>
            </div>
            <div
              className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[16px] items-start not-italic overflow-visible pb-[30px] pt-[28px] relative shrink w-full"
              data-node-id="27:18567"
              data-name="Momentum Builders"
              hidden
            >
              <div
                className="content-stretch flex gap-[14px] items-baseline overflow-visible relative shrink w-full"
                data-node-id="27:18568"
                data-name="Section heading"
              >
                <p
                  className="font-['Inter:Regular'] font-normal leading-[normal] relative shrink text-[#62625a] text-[13px] w-[30px]"
                  data-node-id="27:18569"
                >
                  04
                </p>
                <p
                  className="flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 relative text-[24px] text-black"
                  data-node-id="27:18570"
                >
                  Momentum Builders
                </p>
              </div>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#292925] text-[15px] w-full"
                data-node-id="27:18571"
              >
                Keep momentum small and repeatable: spend one focused hour
                documenting the project before adding tools, and one short block
                reading a target course’s methods modules. Continue peer
                mentoring only at a manageable pace; use it to reflect on
                communication rather than to create artificial leadership
                metrics.
              </p>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                data-node-id="27:18572"
              >
                If the week is busy, completing the requirements matrix is
                enough to make the next decision better.
              </p>
            </div>
            <div
              className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[16px] items-start not-italic overflow-visible pb-[30px] pt-[28px] relative shrink w-full"
              data-node-id="27:18573"
              data-name="Profile Evolution Check"
              hidden
            >
              <div
                className="content-stretch flex gap-[14px] items-baseline overflow-visible relative shrink w-full"
                data-node-id="27:18574"
                data-name="Section heading"
              >
                <p
                  className="font-['Inter:Regular'] font-normal leading-[normal] relative shrink text-[#62625a] text-[13px] w-[30px]"
                  data-node-id="27:18575"
                >
                  05
                </p>
                <p
                  className="flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 relative text-[24px] text-black"
                  data-node-id="27:18576"
                >
                  Profile Evolution Check
                </p>
              </div>
              <div
                className="content-stretch flex flex-col gap-[7px] items-start overflow-visible relative shrink w-full"
                data-node-id="27:18577"
                data-name="Evidence"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                  data-node-id="27:18578"
                >
                  No change recorded in the current session
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                  data-node-id="27:18579"
                >
                  The story still describes Python, scikit-learn, a small
                  flood-risk project and peer mentoring. Language evidence,
                  research experience and academic prerequisites remain
                  unestablished. No improvement, new credential or progress has
                  been inferred from time passing.
                </p>
              </div>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                data-node-id="27:18580"
              >
                If something has changed, edit the five inputs here and
                regenerate analysis → opportunities → action plan → weekly
                mission. This updates session context, not a permanent personal
                profile.
              </p>
            </div>
            <div
              className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[16px] items-start not-italic overflow-visible pb-[30px] pt-[28px] relative shrink w-full"
              data-node-id="27:18581"
              data-name="Strategic Positioning Update"
              hidden
            >
              <div
                className="content-stretch flex gap-[14px] items-baseline overflow-visible relative shrink w-full"
                data-node-id="27:18582"
                data-name="Section heading"
              >
                <p
                  className="font-['Inter:Regular'] font-normal leading-[normal] relative shrink text-[#62625a] text-[13px] w-[30px]"
                  data-node-id="27:18583"
                >
                  06
                </p>
                <p
                  className="flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 relative text-[24px] text-black"
                  data-node-id="27:18584"
                >
                  Strategic Positioning Update
                </p>
              </div>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#292925] text-[15px] w-full"
                data-node-id="27:18585"
              >
                Keep the positioning from the action plan: an emerging
                applied-ML student asking how to make flood-risk modelling more
                reliable. This week adds an emphasis on evidence and realistic
                eligibility, not a stronger claim of competitiveness. No new
                data supports a score increase, percentile or change in
                admissions likelihood.
              </p>
            </div>
            <div
              className="border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[16px] items-start overflow-visible pb-[30px] pt-[28px] relative shrink w-full"
              data-node-id="27:18586"
              data-name="Deadline Alerts · next 2–4 weeks"
              hidden
            >
              <div
                className="[word-break:break-word] content-stretch flex gap-[14px] items-baseline not-italic overflow-visible relative shrink w-full"
                data-node-id="27:18587"
                data-name="Section heading"
              >
                <p
                  className="font-['Inter:Regular'] font-normal leading-[normal] relative shrink text-[#62625a] text-[13px] w-[30px]"
                  data-node-id="27:18588"
                >
                  07
                </p>
                <p
                  className="flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 relative text-[24px] text-black"
                  data-node-id="27:18589"
                >
                  Deadline Alerts · next 2–4 weeks
                </p>
              </div>
              <div
                className="bg-[#fff5d9] content-stretch flex gap-[14px] items-start flex-wrap overflow-visible p-[20px] relative rounded-[8px] shrink w-full"
                data-node-id="27:18590"
                data-name="Guidance note"
              >
                <div
                  className="relative shrink size-[20px]"
                  data-node-id="27:19378"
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
                  data-node-id="27:18592"
                  data-name="Message"
                >
                  <p
                    className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink text-[14px] text-black w-full"
                    data-node-id="27:18593"
                  >
                    No verified deadline alerts for the next 2–4 weeks
                  </p>
                  <p
                    className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[13px] w-full"
                    data-node-id="27:18594"
                  >
                    This example has no checked closing dates. Absence of alerts
                    does not mean there are no upcoming deadlines. Visit
                    official sources before deciding you have time.
                  </p>
                </div>
              </div>
              <div
                className="[word-break:break-word] content-stretch flex flex-col gap-[7px] items-start not-italic overflow-visible relative shrink w-full"
                data-node-id="27:18595"
                data-name="Evidence"
              >
                <p
                  className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink text-[16px] text-black w-full"
                  data-node-id="27:18596"
                >
                  Preparation windows to plan around
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                  data-node-id="27:18597"
                >
                  Erasmus Mundus AI/data routes: 8–12 weeks estimated;
                  department-funded environmental ML MSc: 8–12 weeks; AIMS: 6–10
                  weeks. Language evidence, references or translations may take
                  longer. If an official deadline is close, assess readiness
                  before rushing.
                </p>
              </div>
            </div>
            <div
              className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[16px] items-start not-italic overflow-visible pb-[30px] pt-[28px] relative shrink w-full"
              data-node-id="27:18598"
              data-name="Opportunity Intelligence"
              hidden
            >
              <div
                className="content-stretch flex gap-[14px] items-baseline overflow-visible relative shrink w-full"
                data-node-id="27:18599"
                data-name="Section heading"
              >
                <p
                  className="font-['Inter:Regular'] font-normal leading-[normal] relative shrink text-[#62625a] text-[13px] w-[30px]"
                  data-node-id="27:18600"
                >
                  08
                </p>
                <p
                  className="flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-0 relative text-[24px] text-black"
                  data-node-id="27:18601"
                >
                  Opportunity Intelligence
                </p>
              </div>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#292925] text-[15px] w-full"
                data-node-id="27:18602"
              >
                Look beyond named scholarships to departmental assistantships,
                faculty awards and thesis supervision — but check whether
                support actually covers total costs. Compare scholarship dates
                with admission dates; they may differ. A smaller route is useful
                only when its academic fit and funding are workable.
              </p>
              <p
                className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                data-node-id="27:18603"
              >
                No current trend or fresh market intelligence is asserted here.
                The most useful intelligence for this session remains
                provider-specific: eligibility, real funding coverage,
                supervision and the next official cycle.
              </p>
            </div>
            <div
              className="bg-[#f7f6f1] content-stretch flex gap-[28px] items-center flex-wrap overflow-visible p-[28px] relative rounded-[16px] shrink w-full"
              data-node-id="27:18604"
              data-name="Next step"
            >
              <div
                className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[10px] items-start min-w-[160px] not-italic overflow-visible relative"
                data-node-id="27:18605"
                data-name="Invitation"
              >
                <p
                  className="font-['Inter:Medium'] font-medium leading-[1.3] relative shrink text-[24px] text-black w-full"
                  data-node-id="27:18606"
                >
                  Not sure what to tackle first?
                </p>
                <p
                  className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink text-[#62625a] text-[15px] w-full"
                  data-node-id="27:18607"
                >
                  Your action plan already lists the next 30 days. The advisor
                  can help you choose what to do first.
                </p>
              </div>
              <div
                className="bg-[#fdbf2d] content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-[22px] relative rounded-[100px] shrink"
                data-node-id="27:18608"
                data-name="Action" data-nav="/advisor" role="link" tabIndex={0}
              >
                <p
                  className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap"
                  data-node-id="27:18609"
                >
                  Ask the advisor
                </p>
                <div
                  className="relative shrink size-[18px]"
                  data-node-id="27:19381"
                  data-name="arrow-up-right"
                >
                  <img
                    alt=""
                    className="absolute block inset-0 max-w-none size-full"
                    src={imgArrowUpRight}
                  />
                </div>
              </div>
              <div
                className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center flex-wrap justify-center overflow-visible px-[22px] relative rounded-[100px] shrink"
                data-name="Action" data-nav="/action-plan" role="link" tabIndex={0}
              >
                <p className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink text-[14px] text-black whitespace-normal sm:whitespace-nowrap">
                  Open action plan
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
      <div
        className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex font-normal items-start flex-wrap justify-between leading-[normal] overflow-visible px-4 sm:px-6 md:px-[80px] py-[28px] relative shrink text-[#62625a] w-full whitespace-normal sm:whitespace-nowrap"
        data-node-id="27:18611"
        data-name="Session footer"
      >
        <p
          className="font-['Lora:Italic'] italic relative shrink text-[15px]"
          data-node-id="27:18612"
        >
          A little clarity. A next step that feels like yours.
        </p>
        <p
          className="font-['Inter:Regular'] not-italic relative shrink text-[12px]"
          data-node-id="27:18613"
        >
          Beyond · No permanent profile or cross-session history
        </p>
      </div>
    </div>
  )
}
