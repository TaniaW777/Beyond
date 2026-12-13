import { fireEvent, render, screen, within } from "@testing-library/react"
import userEvent from "@testing-library/user-event"
import { beforeEach, describe, expect, it, vi } from "vitest"

import BeyondPossibilitiesStartHere from "./LandingPage"

function getCardCategories(container: HTMLElement): string[] {
  const results = container.querySelector('[data-name="Example results"]')
  if (!results) return []
  return Array.from(
    results.querySelectorAll('[data-name="Illustrative opportunity"]'),
  ).map(
    (card) =>
      card
        .querySelector('[data-name="Opportunity details"] > p')
        ?.textContent?.trim() ?? "",
  )
}

beforeEach(() => {
  vi.stubGlobal("scrollTo", vi.fn())
})

describe("LandingPage exploration filters", () => {
  it("renders all three controls closed by default with all three illustrative examples visible and non-clipping ancestors", () => {
    const { container } = render(<BeyondPossibilitiesStartHere />)

    for (const label of ["Interest or field", "Study level", "Location"]) {
      const trigger = screen.getByRole("button", { name: label })
      expect(trigger.getAttribute("aria-haspopup")).toBe("listbox")
      expect(trigger.getAttribute("aria-expanded")).toBe("false")
      expect(trigger.textContent?.trim()).toBe(label)
      expect(trigger.className).toContain("cursor-pointer")
    }

    expect(getCardCategories(container)).toEqual([
      "Scholarship",
      "Internship",
      "Training program",
    ])

    const section = container.querySelector('[data-name="Discover opportunities"]')
    const filterRow = container.querySelector('[data-name="Discovery filters"]')
    expect(section?.className).toContain("overflow-visible")
    expect(filterRow?.className).toContain("overflow-visible")
    for (const pill of container.querySelectorAll('[data-name="Filter"]')) {
      expect(pill.className).toContain("overflow-visible")
    }
  })

  it("opens each dropdown when clicking the button or its downward chevron, toggles closed, allows only one open at a time, and closes on outside click/touch", async () => {
    const user = userEvent.setup()
    render(<BeyondPossibilitiesStartHere />)

    const interestBtn = screen.getByRole("button", { name: "Interest or field" })
    const studyBtn = screen.getByRole("button", { name: "Study level" })
    const locationBtn = screen.getByRole("button", { name: "Location" })

    // Clicking the downward chevron opens the dropdown
    const chevron = interestBtn.querySelector('[data-name="chevron-down"]') as HTMLElement
    expect(chevron).not.toBeNull()
    await user.click(chevron)
    expect(interestBtn.getAttribute("aria-expanded")).toBe("true")
    expect(
      screen.getByRole("listbox", { name: "Interest or field" }),
    ).toBeDefined()

    // Clicking again toggles closed
    await user.click(interestBtn)
    expect(interestBtn.getAttribute("aria-expanded")).toBe("false")
    expect(screen.queryByRole("listbox")).toBeNull()

    // Opening Study level closes Interest or field (only one open at a time)
    await user.click(interestBtn)
    expect(interestBtn.getAttribute("aria-expanded")).toBe("true")
    await user.click(studyBtn)
    expect(interestBtn.getAttribute("aria-expanded")).toBe("false")
    expect(studyBtn.getAttribute("aria-expanded")).toBe("true")

    // Opening Location closes Study level
    await user.click(locationBtn)
    expect(studyBtn.getAttribute("aria-expanded")).toBe("false")
    expect(locationBtn.getAttribute("aria-expanded")).toBe("true")

    // Clicking outside closes open dropdown
    fireEvent.mouseDown(document.body)
    expect(locationBtn.getAttribute("aria-expanded")).toBe("false")
    expect(screen.queryByRole("listbox")).toBeNull()

    // Touch outside closes open dropdown as well
    await user.click(studyBtn)
    expect(studyBtn.getAttribute("aria-expanded")).toBe("true")
    fireEvent.touchStart(document.body)
    expect(studyBtn.getAttribute("aria-expanded")).toBe("false")
  })

  it("supports keyboard navigation (ArrowDown, ArrowUp, Home, End, Enter, Escape) and selection", async () => {
    const user = userEvent.setup()
    const { container } = render(<BeyondPossibilitiesStartHere />)

    const interestBtn = screen.getByRole("button", { name: "Interest or field" })
    interestBtn.focus()

    await user.keyboard("{ArrowDown}")
    expect(interestBtn.getAttribute("aria-expanded")).toBe("true")
    const listbox = screen.getByRole("listbox", { name: "Interest or field" })
    const options = within(listbox).getAllByRole("option")
    expect(document.activeElement).toBe(options[0])

    await user.keyboard("{ArrowDown}")
    expect(document.activeElement).toBe(options[1]) // "Study support"

    await user.keyboard("{End}")
    expect(document.activeElement).toBe(options[3]) // "Skills and training"

    await user.keyboard("{Home}")
    expect(document.activeElement).toBe(options[0])

    await user.keyboard("{ArrowDown}{Enter}")
    expect(interestBtn.getAttribute("aria-expanded")).toBe("false")
    expect(interestBtn.textContent?.trim()).toBe("Study support")
    expect(document.activeElement).toBe(interestBtn)
    expect(getCardCategories(container)).toEqual(["Scholarship"])

    // Open with Space/Enter and dismiss with Escape
    await user.keyboard("{Enter}")
    expect(interestBtn.getAttribute("aria-expanded")).toBe("true")
    await user.keyboard("{Escape}")
    expect(interestBtn.getAttribute("aria-expanded")).toBe("false")
    expect(document.activeElement).toBe(interestBtn)
  })

  it("filters illustrative cards independently, in combination, with search text, and allows clearing/resetting", async () => {
    const user = userEvent.setup()
    const { container } = render(<BeyondPossibilitiesStartHere />)

    const selectOption = async (controlLabel: string, optionLabel: string) => {
      await user.click(screen.getByRole("button", { name: controlLabel }))
      const listbox = screen.getByRole("listbox", { name: controlLabel })
      const opt = within(listbox).getByRole("option", { name: optionLabel })
      expect(opt.className).toContain("cursor-pointer")
      await user.click(opt)
      expect(screen.queryByRole("listbox")).toBeNull()
      expect(
        screen.getByRole("button", { name: controlLabel }).textContent?.trim(),
      ).toBe(optionLabel)
    }

    // Interest or field options
    await selectOption("Interest or field", "Work experience")
    expect(getCardCategories(container)).toEqual(["Internship"])

    await selectOption("Interest or field", "Skills and training")
    expect(getCardCategories(container)).toEqual(["Training program"])

    // Combine matching Study level + Location
    await selectOption("Study level", "Open to beginners")
    await selectOption("Location", "Online")
    expect(getCardCategories(container)).toEqual(["Training program"])

    // Incompatible combination shows honest empty-filter state + Clear filters button
    await selectOption("Location", "Hybrid")
    expect(getCardCategories(container)).toEqual([])
    expect(
      screen.getByText("No illustrative examples match your current filters."),
    ).toBeDefined()

    await user.click(screen.getByRole("button", { name: "Clear filters" }))
    expect(getCardCategories(container)).toEqual([
      "Scholarship",
      "Internship",
      "Training program",
    ])
    expect(
      screen.getByRole("button", { name: "Interest or field" }).textContent?.trim(),
    ).toBe("Interest or field")

    // Study level options
    await selectOption("Study level", "Undergraduate")
    expect(getCardCategories(container)).toEqual(["Scholarship"])

    await selectOption("Study level", "Postgraduate")
    expect(getCardCategories(container)).toEqual([])
    await selectOption("Study level", "Study level") // reset option
    expect(getCardCategories(container)).toEqual([
      "Scholarship",
      "Internship",
      "Training program",
    ])

    // Location options + search box combination
    await selectOption("Location", "On site")
    expect(getCardCategories(container)).toEqual([])
    await selectOption("Location", "Location")
    expect(getCardCategories(container)).toEqual([
      "Scholarship",
      "Internship",
      "Training program",
    ])

    const searchInput = screen.getByRole("searchbox", {
      name: "Search opportunities",
    })
    await user.type(searchInput, "research")
    expect(getCardCategories(container)).toEqual(["Internship"])
  })
})
