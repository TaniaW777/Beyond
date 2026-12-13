// Building blocks for the result screens. Every class string is copied from the
// approved Figma export (screens 04–09), so real data renders in the approved
// visual language. Controls are real <button>s; navigation never depends on
// matching text.

import React from "react"

import { go } from "../navigation"

const imgInfo = "./assets/2e2a7.svg"
const imgArrowUpRight = "./assets/d5a5d.svg"
const imgPencil = "./assets/86a21.svg"

export const two = (n: number) => String(n).padStart(2, "0")

/** Yellow pill button (the Figma primary "Action"). */
export function PrimaryButton({ children, onClick, disabled, icon = "arrow" }: {
  children: React.ReactNode; onClick: () => void; disabled?: boolean; icon?: "arrow" | "none"
}) {
  return (
    <button
      type="button"
      className="bg-[#fdbf2d] content-stretch cursor-pointer disabled:cursor-not-allowed disabled:opacity-50 flex focus-visible:outline-2 focus-visible:outline-[#292925] focus-visible:outline-offset-2 gap-[12px] h-[52px] items-center justify-center overflow-clip px-[22px] relative rounded-[100px] shrink-0"
      data-name="Action"
      disabled={disabled}
      onClick={(e) => { e.stopPropagation(); onClick() }}
    >
      <span className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[14px] text-black whitespace-nowrap">
        {children}
      </span>
      {icon === "arrow" && (
        <span className="relative shrink-0 size-[18px]">
          <img alt="" className="absolute block inset-0 max-w-none size-full" src={imgArrowUpRight} />
        </span>
      )}
    </button>
  )
}

/** White outlined pill button (the Figma secondary "Action"). */
export function SecondaryButton({ children, onClick, disabled, icon }: {
  children: React.ReactNode; onClick: () => void; disabled?: boolean; icon?: "pencil" | "arrow"
}) {
  return (
    <button
      type="button"
      className="bg-white border border-[#e4e3dc] border-solid content-stretch cursor-pointer disabled:cursor-not-allowed disabled:opacity-50 flex focus-visible:outline-2 focus-visible:outline-[#292925] focus-visible:outline-offset-2 gap-[12px] h-[52px] items-center justify-center overflow-clip px-[22px] relative rounded-[100px] shrink-0"
      data-name="Action"
      disabled={disabled}
      onClick={(e) => { e.stopPropagation(); onClick() }}
    >
      <span className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[14px] text-black whitespace-nowrap">
        {children}
      </span>
      {icon && (
        <span className="relative shrink-0 size-[18px]">
          <img alt="" className="absolute block inset-0 max-w-none size-full" src={icon === "pencil" ? imgPencil : imgArrowUpRight} />
        </span>
      )}
    </button>
  )
}

/** The yellow guidance note with the info icon. */
export function Note({ title, children, role }: { title: string; children?: React.ReactNode; role?: string }) {
  return (
    <div
      className="bg-[#fff5d9] content-stretch flex gap-[14px] items-start overflow-clip p-[20px] relative rounded-[8px] shrink-0 w-full"
      data-name="Guidance note"
      role={role}
    >
      <div className="relative shrink-0 size-[20px]">
        <img alt="" className="absolute block inset-0 max-w-none size-full" src={imgInfo} />
      </div>
      <div className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[5px] items-start min-w-px not-italic overflow-clip relative">
        <p className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[14px] text-black w-full">{title}</p>
        {children && (
          <div className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink-0 text-[#62625a] text-[13px] w-full">{children}</div>
        )}
      </div>
    </div>
  )
}

/** The yellow strategic summary card at the top of a report. */
export function Summary({ eyebrow, headline, children }: { eyebrow: string; headline: string; children?: React.ReactNode }) {
  return (
    <div
      className="[word-break:break-word] bg-[#fff5d9] content-stretch flex flex-col gap-[20px] items-start not-italic overflow-clip p-[28px] relative rounded-[16px] shrink-0 w-full"
      data-name="Strategic summary"
    >
      <p className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] relative shrink-0 text-[11px] text-black whitespace-normal">{eyebrow}</p>
      <p className="font-['Inter:Medium'] font-medium leading-[1.3] min-w-full relative shrink-0 text-[28px] text-black w-[min-content]">{headline}</p>
      {children}
    </div>
  )
}

/** A numbered report section with a top border. */
export function Section({ n, title, children, id }: { n: number; title: string; children: React.ReactNode; id?: string }) {
  return (
    <div
      className="[word-break:break-word] border-[#e4e3dc] border-solid border-t content-stretch flex flex-col gap-[16px] items-start not-italic overflow-clip pb-[30px] pt-[28px] relative shrink-0 w-full"
      data-name={title}
      id={id}
    >
      <div className="content-stretch flex gap-[14px] items-baseline overflow-clip relative shrink-0 w-full" data-name="Section heading">
        <p className="font-['Inter:Regular'] font-normal leading-[normal] relative shrink-0 text-[#62625a] text-[13px] w-[30px]">{two(n)}</p>
        <p className="flex-[1_0_0] font-['Inter:Medium'] font-medium leading-[1.3] min-w-px relative text-[24px] text-black">{title}</p>
      </div>
      {children}
    </div>
  )
}

export function Para({ children, muted }: { children: React.ReactNode; muted?: boolean }) {
  return (
    <p className={`font-['Inter:Regular'] font-normal leading-[1.65] relative shrink-0 ${muted ? "text-[#62625a]" : "text-[#292925]"} text-[15px] w-full whitespace-pre-line`}>
      {children}
    </p>
  )
}

/** A bold label with supporting text (the Figma "Evidence" block). */
export function Evidence({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="content-stretch flex flex-col gap-[7px] items-start overflow-clip relative shrink-0 w-full" data-name="Evidence">
      <p className="font-['Inter:Semi_Bold'] font-semibold leading-[1.4] relative shrink-0 text-[16px] text-black w-full">{label}</p>
      <div className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink-0 text-[#62625a] text-[15px] w-full whitespace-pre-line">{children}</div>
    </div>
  )
}

/** A bulleted list in the body-text style. Shows `empty` when there's nothing. */
export function Items({ items, empty = "Not enough information was provided for this section." }: {
  items: React.ReactNode[]; empty?: string
}) {
  if (items.length === 0) return <Para muted>{empty}</Para>
  return (
    <ul className="flex flex-col gap-[8px] list-disc pl-[20px] w-full">
      {items.map((item, i) => (
        <li key={i} className="font-['Inter:Regular'] font-normal leading-[1.65] text-[#292925] text-[15px]">{item}</li>
      ))}
    </ul>
  )
}

/** A small pill label (the Figma "Status" chip). */
export function Tag({ children }: { children: React.ReactNode }) {
  return (
    <span className="bg-[#f7f6f1] content-stretch inline-flex items-start overflow-clip px-[11px] py-[6px] relative rounded-[100px] shrink-0">
      <span className="font-['Inter:Regular'] font-normal leading-[normal] text-[#292925] text-[12px] whitespace-nowrap">{children}</span>
    </span>
  )
}

/** The grey "Next step" box at the end of a report. */
export function NextStep({ title, text, children }: { title: string; text: string; children: React.ReactNode }) {
  return (
    <div className="bg-[#f7f6f1] content-stretch flex flex-wrap gap-[28px] items-center overflow-clip p-[28px] relative rounded-[16px] shrink-0 w-full" data-name="Next step">
      <div className="[word-break:break-word] content-stretch flex flex-[1_0_0] flex-col gap-[10px] items-start min-w-[240px] not-italic overflow-clip relative" data-name="Invitation">
        <p className="font-['Inter:Medium'] font-medium leading-[1.3] relative shrink-0 text-[24px] text-black w-full">{title}</p>
        <p className="font-['Inter:Regular'] font-normal leading-[1.65] relative shrink-0 text-[#62625a] text-[15px] w-full">{text}</p>
      </div>
      <div className="flex flex-wrap gap-[12px]">{children}</div>
    </div>
  )
}

/** The left "IN THIS REPORT" column, built from the sections actually shown. */
export function Contents({ entries, showEdit = true }: { entries: string[]; showEdit?: boolean }) {
  return (
    <div className="content-stretch flex flex-col gap-[22px] items-start overflow-clip pt-[8px] relative shrink-0 w-[252px]" data-name="Report contents">
      <p className="[word-break:break-word] font-['Inter:Semi_Bold'] font-semibold leading-[normal] not-italic relative shrink-0 text-[#62625a] text-[11px] whitespace-nowrap">IN THIS REPORT</p>
      {entries.map((title, i) => (
        <div key={title} className="[word-break:break-word] content-stretch flex font-['Inter:Regular'] font-normal gap-[12px] items-start not-italic overflow-clip relative shrink-0 w-full" data-name="Contents entry">
          <p className="leading-[normal] relative shrink-0 text-[#62625a] text-[12px] w-[22px]">{two(i + 1)}</p>
          <p className="flex-[1_0_0] leading-[1.5] min-w-px relative text-[13px] text-black">{title}</p>
        </div>
      ))}
      <div className="bg-[#e4e3dc] h-px relative shrink-0 w-full" data-name="Divider" />
      <p className="[word-break:break-word] font-['Inter:Regular'] font-normal leading-[1.65] not-italic relative shrink-0 text-[#62625a] text-[13px] w-full">
        Based on your answers in this session. Guidance, not an admissions decision.
      </p>
      {showEdit && <SecondaryButton icon="pencil" onClick={() => go("/edit-inputs")}>Edit inputs</SecondaryButton>}
    </div>
  )
}

/** The reading layout: contents on the left, report on the right. */
export function ReadingLayout({ contents, children }: { contents: React.ReactNode; children: React.ReactNode }) {
  return (
    <div className="content-stretch flex flex-wrap gap-[64px] items-start overflow-clip relative shrink-0 w-full" data-name="Report reading layout">
      {contents}
      <div className="content-stretch flex flex-[1_0_0] flex-col gap-[4px] items-start min-w-[320px] overflow-clip relative" data-name="Report body">
        {children}
      </div>
    </div>
  )
}

/** "Nothing here yet": an honest empty state with the way forward. */
export function EmptyState({ title, text, action = "Start your analysis", to = "/start" }: {
  title: string; text: string; action?: string; to?: string
}) {
  return (
    <div className="flex flex-col gap-[20px] items-start w-full" data-name="Empty state">
      <Note title={title}>{text}</Note>
      <PrimaryButton onClick={() => go(to)}>{action}</PrimaryButton>
    </div>
  )
}

/** Plain-language wait time from a Retry-After value in seconds. */
export function waitText(seconds: number | null | undefined): string {
  if (!seconds || seconds <= 0) return "in a moment"
  if (seconds < 90) return `in about ${Math.ceil(seconds)} seconds`
  const minutes = Math.ceil(seconds / 60)
  return minutes < 90 ? `in about ${minutes} minutes` : `in about ${Math.ceil(minutes / 60)} hours`
}
