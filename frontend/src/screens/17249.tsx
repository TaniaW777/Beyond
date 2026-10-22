const assetPathPrefix = "./assets"
const imgBeyondWordmark = `${assetPathPrefix}/ad021.svg`
const imgLogOut = `${assetPathPrefix}/c723e.svg`

export default function Component02ReviewYourFiveInputs() {
  return (
    <div
      className="bg-white content-stretch flex flex-col items-start relative size-full"
      data-node-id="27:17249"
      data-name="02 · Review your five inputs"
    >
      <div
        className="border-[#e4e3dc] border-b border-solid content-stretch flex h-[104px] items-center justify-between overflow-clip px-[80px] relative shrink-0 w-full"
        data-node-id="27:17250"
        data-name="Beyond navigation"
      >
        <div
          className="h-[50.36px] relative shrink-0 w-[130px]"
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
          className="content-stretch flex gap-[28px] items-center overflow-clip relative shrink-0"
          data-node-id="27:17252"
          data-name="Session navigation"
        >
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[14px] text-black whitespace-nowrap"
            data-node-id="27:17253"
          >
            How it works
          </p>
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[14px] text-black whitespace-nowrap"
            data-node-id="27:17254"
          >
            Guidance
          </p>
          <div
            className="bg-[#e4e3dc] h-[20px] relative shrink-0 w-px"
            data-node-id="27:17255"
            data-name="Divider"
          />
          <p
            className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[13px] whitespace-nowrap"
            data-node-id="27:17256"
          >
            Current session only
          </p>
          <div
            className="bg-white border border-[#e4e3dc] border-solid content-stretch flex gap-[12px] h-[52px] items-center justify-center overflow-clip px-[22px] relative rounded-[100px] shrink-0"
            data-node-id="27:17257"
            data-name="Action"
          >
            <p
              className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[14px] text-black whitespace-nowrap"
              data-node-id="27:17258"
            >
              End session
            </p>
            <div
              className="relative shrink-0 size-[18px]"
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
        className="[word-break:break-word] bg-[#f7f6f1] content-stretch flex items-center justify-between leading-[normal] not-italic overflow-clip px-[80px] py-[12px] relative shrink-0 text-[12px] w-full whitespace-nowrap"
        data-node-id="27:17260"
        data-name="Session boundary"
      >
        <p
          className="font-['Inter:Regular'] font-normal relative shrink-0 text-[#62625a]"
          data-node-id="27:17261"
        >
          No account needed. Inputs, reports, shortlist and chat are for this
          session only. Leaving or ending clears access.
        </p>
        <p
          className="font-['Inter:Medium'] font-medium relative shrink-0 text-black"
          data-node-id="27:17262"
        >
          Illustrative session · Maya Rao, fictional student
        </p>
      </div>
      <div
        className="content-stretch flex flex-col gap-[36px] items-start overflow-clip pb-[72px] pt-[48px] px-[80px] relative shrink-0 w-full"
        data-node-id="27:17263"
        data-name="Page content"
      />
      <div
        className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex font-normal items-start justify-between leading-[normal] overflow-clip px-[80px] py-[28px] relative shrink-0 text-[#62625a] w-full whitespace-nowrap"
        data-node-id="27:17329"
        data-name="Session footer"
      >
        <p
          className="font-['Lora:Italic'] italic relative shrink-0 text-[15px]"
          data-node-id="27:17330"
        >
          A little clarity. A next step that feels like yours.
        </p>
        <p
          className="font-['Inter:Regular'] not-italic relative shrink-0 text-[12px]"
          data-node-id="27:17331"
        >
          Beyond · No permanent profile or cross-session history
        </p>
      </div>
    </div>
  )
}
