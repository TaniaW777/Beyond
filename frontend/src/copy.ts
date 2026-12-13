// Shared user-facing copy.

/** The AI provider disclosure (decision O1, spec rev 118 §5.7), shown where
 * answers can be sent for analysis. The approved text also mentions CV text;
 * CV upload is deferred (decision D2), so those clauses are left out until it
 * exists, to avoid a statement that isn't true. The Groq sentence is unchanged.
 * Awaiting the user's confirmation (logged as NEEDS_REVIEW). */
export const AI_DISCLOSURE =
  "Your answers will be sent to our AI provider, Groq, to generate your analysis. " +
  "Groq processes submitted data according to its own privacy and data-retention policies."
