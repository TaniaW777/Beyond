const assetPathPrefix = "./assets"
const imgBeyondWordmark = `${assetPathPrefix}/ad021.svg`
const imgLogOut = `${assetPathPrefix}/c723e.svg`

export default function Component03AnalysisInProgress() {
  return (
    <div
      className="bg-white content-stretch flex flex-col items-start relative size-full min-h-screen"
      data-node-id="27:17333"
      data-name="03 · Analysis in progress"
    >
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex h-[104px] items-center justify-between overflow-clip px-[80px] relative shrink-0 w-full"
        data-node-id="27:17334"
        data-name="Beyond navigation"
      >
        <div
          className="h-[50.36px] relative shrink-0 w-[130px]"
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
          className="content-stretch flex gap-[28px] items-center overflow-clip relative shrink-0"
          data-node-id="27:17336"
          data-name="Session navigation"
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[14px] text-black whitespace-nowrap"
            data-node-id="27:17337"
          >
            How it works
          </p>
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[14px] text-black whitespace-nowrap"
            data-node-id="27:17338"
          >
            Guidance
          </p>
          <div
            className="bg-[#e4e3dc] h-[20px] relative shrink-0 w-px"
            data-node-id="27:17339"
            data-name="Divider"
          />
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[13px] whitespace-nowrap"
            data-node-id="27:17340"
          >
            Current session only
          </p>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center justify-center overflow-clip px-[22px] relative rounded-[100px] shrink-0"
            data-node-id="27:17341"
            data-name="Action"
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[14px] text-black whitespace-nowrap"
              data-node-id="27:17342"
            >
              End session
            </p>
            <div
              className="relative shrink-0 size-[18px]"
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
        className="[word-break:break-word] bg-[#f7f6f1] content-stretch flex items-center justify-between leading-[normal] not-italic overflow-clip px-[80px] py-[12px] relative shrink-0 text-[12px] w-full whitespace-nowrap"
        data-node-id="27:17344"
        data-name="Session boundary"
      >
        <p
          className="font-['Inter:Regular'] font-normal relative shrink-0 text-[#62625a]"
          data-node-id="27:17345"
        >
          No account needed. Inputs, reports, shortlist and chat are for this
          session only. Leaving or ending clears access.
        </p>
        <p
          className="font-['Inter:Medium'] font-medium relative shrink-0 text-black"
          data-node-id="27:17346"
        >
          Illustrative session · Maya Rao, fictional student
        </p>
      </div>
      <div
        className="content-stretch flex flex-col gap-[36px] items-start overflow-clip pb-[72px] pt-[48px] px-[80px] relative shrink-0 w-full flex-1"
        data-node-id="27:17347"
        data-name="Page content"
      />
      <div
        className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex font-normal items-start justify-between leading-[normal] overflow-clip px-[80px] py-[28px] relative shrink-0 text-[#62625a] w-full whitespace-nowrap"
        data-node-id="27:17403"
        data-name="Session footer"
      >
        <p
          className="font-['Lora:Italic'] italic relative shrink-0 text-[15px]"
          data-node-id="27:17404"
        >
          A little clarity. A next step that feels like yours.
        </p>
        <p
          className="font-['Inter:Regular'] not-italic relative shrink-0 text-[12px]"
          data-node-id="27:17405"
        >
          Beyond · No permanent profile or cross-session history
        </p>
      </div>
    </div>
  )
}
