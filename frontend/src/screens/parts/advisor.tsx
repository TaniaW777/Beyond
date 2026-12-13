// Screen 09 Advisor (F11): a working conversation (spec §10 row 09). A
// message is shown as sent only after the backend accepted it.
import type { Dispatch, KeyboardEvent } from "react"

import { go } from "../../navigation"
import type { Pipeline } from "../../session/pipeline"
import type { Action, ChatEntry, ResultsView, SessionState } from "../../session/state"
import { Evidence, Note, PrimaryButton, SecondaryButton } from "../../ui/report"
import { errorText } from "./analysis"

export const MAX_MESSAGE = 2_000
export const SUGGESTED: { label: string; text: string }[] = [
  { label: "Compare two routes", text: "Compare my top two opportunities and tell me which to prioritise and why." },
  { label: "Shape my story", text: "How should I shape my personal story for my top opportunity?" },
  { label: "What first this week?", text: "What should I do first this week?" },
]

export function AdvisorContext({ view }: { view: ResultsView }) {
  const a = view.analysis
  const n = view.report?.entries.length ?? 0
  return (
    <>
      <p className="font-['Inter:Semi_Bold'] font-semibold leading-[normal] text-[#62625a] text-[11px]">IN THIS CONVERSATION</p>
      <Evidence label="Your immediate priority">{a?.immediate_priority || "Not set yet"}</Evidence>
      <Evidence label="Reports in context">
        {a ? `Strategic Profile Analysis · ${n} checked ${n === 1 ? "opportunity" : "opportunities"}${view.plan ? " · action plan" : ""}` : "None yet"}
      </Evidence>
      <Evidence label="Still unknown">
        {a?.profile_uncertainties.length ? a.profile_uncertainties.map((u) => u.point).join(" · ") : "Nothing flagged"}
      </Evidence>
      <div className="bg-[#e4e3dc] h-px w-full" data-name="Divider" />
      <p className="font-['Inter:Regular'] font-normal leading-[1.65] text-[#62625a] text-[13px]">
        No chat history is kept after the session ends. Changing your answers starts a new analysis.
      </p>
      <SecondaryButton icon="pencil" onClick={() => go("/review")}>Review inputs</SecondaryButton>
    </>
  )
}

function Turn({ m }: { m: ChatEntry }) {
  if (m.role === "user") {
    return (
      <div className="flex flex-col gap-[8px] items-end w-full" data-name="Student message">
        <p className="font-['Inter:Semi_Bold'] font-semibold text-[12px] text-black">You</p>
        <p className="bg-[#f7f6f1] font-['Inter:Regular'] font-normal leading-[1.65] max-w-[85%] p-[18px] rounded-[16px] text-[#292925] text-[15px] whitespace-pre-line">{m.content}</p>
      </div>
    )
  }
  return (
    <div className="bg-white border border-[#e4e3dc] border-solid flex flex-col gap-[16px] items-start p-[28px] rounded-[16px] w-full" data-name="Advisor response">
      <div className="flex gap-[10px] items-center" data-name="Speaker">
        <img alt="" className="h-[14px] w-[32px]" src="./assets/bf387.svg" />
        <p className="font-['Inter:Semi_Bold'] font-semibold text-[12px] text-black">Beyond · Strategic Advisor</p>
      </div>
      <p className="font-['Inter:Regular'] font-normal leading-[1.65] text-[#292925] text-[15px] whitespace-pre-line">{m.content}</p>
      {m.details?.key_considerations.length ? <Evidence label="Key considerations">{m.details.key_considerations.join("\n")}</Evidence> : null}
      {m.details?.uncertainties.length ? <Evidence label="Still uncertain">{m.details.uncertainties.join("\n")}</Evidence> : null}
      {m.details?.next_steps.length ? <Evidence label="Next steps">{m.details.next_steps.join("\n")}</Evidence> : null}
      {m.details?.disclaimer && <p className="font-['Inter:Regular'] font-normal leading-[1.6] text-[#62625a] text-[13px]">{m.details.disclaimer}</p>}
    </div>
  )
}

export function AdvisorConversation({ state, view, pipeline, dispatch }: {
  state: SessionState; view: ResultsView; pipeline: Pipeline; dispatch: Dispatch<Action>
}) {
  const chat = state.chat
  const ready = Boolean(state.plan) && !state.previous
  const draft = chat.draft
  const tooLong = draft.length > MAX_MESSAGE
  const canSend = ready && !chat.sending && draft.trim().length > 0 && !tooLong
  const send = (text: string) => {
    if (!ready || chat.sending || !text.trim() || text.length > MAX_MESSAGE) return
    dispatch({ type: "chat/draft", value: text })
    void pipeline.sendChat(text)
  }
  const onKey = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault()
      if (canSend) send(draft)
    }
  }
  const messages = state.previous ? view.messages : chat.messages
  return (
    <div className="flex flex-col gap-[20px] w-full" onClick={(e) => e.stopPropagation()}>
      <Note title="A thinking partner, not a live search tool">
        The advisor uses only your analysis, opportunities and plan from this session. It can’t run a new
        web search or confirm a current deadline. Check official sources before deciding.
      </Note>
      {!ready && (
        <Note title={state.previous ? "The advisor is paused" : "Not available yet"} role="status">
          {state.previous ? "A new analysis is running. The advisor is available again when it finishes."
                          : "The advisor is available once your action plan is ready."}
        </Note>
      )}
      <div className="flex flex-wrap gap-[12px]" data-name="Suggested questions">
        {SUGGESTED.map((q) => (
          <SecondaryButton key={q.label} disabled={!ready || chat.sending} onClick={() => send(q.text)}>{q.label}</SecondaryButton>
        ))}
      </div>
      {messages.length === 0 && ready && (
        <p className="font-['Inter:Regular'] font-normal leading-[1.65] text-[#62625a] text-[15px]">Ask anything about your report and plan.</p>
      )}
      <div className="flex flex-col gap-[20px] w-full" data-name="Transcript" aria-live="polite">
        {messages.map((m, i) => <Turn key={i} m={m} />)}
      </div>
      {chat.sending && <p className="font-['Inter:Regular'] font-normal text-[#62625a] text-[13px]" role="status">Sending your message…</p>}
      {chat.error && !chat.sending && (
        <Note title="Your message wasn’t sent" role="alert">{errorText(chat.error)} Your message is still in the box below.</Note>
      )}
      <div className="border border-[#e4e3dc] border-solid flex flex-col focus-within:border-[#292925] gap-[16px] items-start p-[20px] rounded-[16px] w-full" data-name="Message composer">
        <textarea
          aria-label="Your message to the advisor"
          className="bg-transparent field-sizing-content font-['Inter:Regular'] font-normal leading-[1.65] min-h-[50px] outline-none placeholder:text-[#62625a] resize-none text-[#292925] text-[15px] w-full"
          placeholder="Ask me anything: specific opportunities, application strategies, how to strengthen your profile, what to do next…"
          disabled={!ready}
          value={draft}
          onChange={(e) => dispatch({ type: "chat/draft", value: e.target.value })}
          onKeyDown={onKey}
        />
        <div className="flex flex-wrap gap-[12px] items-center justify-between w-full" data-name="Composer actions">
          <p className={`font-['Inter:Regular'] font-normal text-[12px] ${tooLong ? "text-[#292925]" : "text-[#62625a]"}`} role={tooLong ? "alert" : undefined}>
            {tooLong ? `Please keep your message under ${MAX_MESSAGE} characters.` : "Uses this session’s inputs and reports only"}
          </p>
          <PrimaryButton disabled={!canSend} onClick={() => send(draft)}>Send message</PrimaryButton>
        </div>
      </div>
    </div>
  )
}
