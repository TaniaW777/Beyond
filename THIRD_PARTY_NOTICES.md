# Third-Party Notices and Asset Licensing

## A. License Scope

This repository distributes application source code alongside third-party dependencies, fonts, brand graphics, Figma Make-exported UI icons, and AI-generated raster imagery. Licensing boundaries apply as follows:

1. **Original application source code (`backend/`, `frontend/src/`, excluding third-party packages):** Licensed under the [MIT License](LICENSE) (`Copyright (c) 2026 Wendtoin Filomène Tania ZABRE`).
2. **Beyond brand artwork (`frontend/public/favicon.svg`, `165e1.svg`, `8d2bc.svg`, `968ea.svg`, `ad021.svg`, `bf387.svg`, `c3393.svg`, `d8774.svg`, `e958e.svg`, and the surrounding orbit/horizon framing of `c636d.svg` and `f286d.svg`):** Initially hand-drawn by the project owner and subsequently refined in Figma using her instructions. The owner's initial human-authored design expression is contributed under the [MIT License](LICENSE); purely AI-assisted modifications carry no claim of exclusive copyright ownership.
3. **Embedded icon-like brand sub-elements (`<path id="Rocket">` in `frontend/public/assets/c636d.svg` and `<g id="arrow-up-right">` in `frontend/public/assets/f286d.svg`):** Excluded from Beyond's brand-artwork [MIT License](LICENSE) claim (see Section B).
4. **Figma Make-exported UI SVG icons (`49` files in `frontend/public/assets/`):** Excluded from Beyond's [MIT License](LICENSE) claim (see Section B).
5. **Typography (`frontend/public/fonts/`):** Inter and Lora font files are governed by **SIL Open Font License, Version 1.1** (see Section C), not Beyond's MIT License.
6. **Figma Make-generated raster images (`8f016.png`, `b3005.png`) and visual captures in `docs/screenshots/`:** Excluded from Beyond's [MIT License](LICENSE) claim (see Section D).
7. **Third-party dependencies & external services:** Python and Node packages and external services remain governed by their respective upstream licenses and provider terms (see Section E).

---

## B. UI SVG Icons and Embedded Elements (`51` Vectors Investigated)

Forty-nine (49) UI SVG files under `frontend/public/assets/` and two embedded icon-like elements (`<path id="Rocket">` inside `frontend/public/assets/c636d.svg` and `<g id="arrow-up-right">` inside `frontend/public/assets/f286d.svg`) were exported through **Figma Make** as static SVG files:

- All **51 vectors** were compared against official [Lucide](https://lucide.dev/) (`lucide-icons/lucide`) icon definitions and showed strong structural or geometric matches alongside Figma's static export attributes and Lucide-style `<g id="...">` layer names.
- **Exact upstream package provenance is not established:** no icon dependency (such as `lucide-react` or `feather-icons`) is declared in `frontend/package.json`, and no upstream `.fig` library manifest is present in the repository.
- Beyond **excludes** these 49 UI SVGs and 2 embedded elements from Beyond's [MIT License](LICENSE) claim, **does not** represent them as confirmed installations of official Lucide or Feather packages, and **does not** assert which specific upstream release they originated from.
- Because the geometric and identifier alignment strongly resembles Lucide and Feather-derived definitions, the upstream **Lucide ISC** and **Feather MIT** notices are reproduced below strictly as **precautionary notices** (not as proof of an official package installation). Under Figma's terms (`Figma AI Terms`, `Terms of Service §5.3`), AI-assisted exports carry no warranties of title or non-infringement.

### B.1. UI SVGs Showing Strong Match to Lucide Definitions (`29` Files + `c636d.svg#Rocket`)

- `03565.svg` (`footprints`), `0c0c4.svg` (`bookmark`), `186ed.svg` (`users`), `2cbed.svg` (`bookmark-check`), `445c8.svg` (`briefcase-business`), `48fcd.svg` (`move-up-right`), `4c904.svg` (`list-checks`), `54fe7.svg` (`rocket`), `59a50.svg` (`git-compare-arrows`), `5f1d8.svg` (`scan-search`), `6a757.svg` (`heart-handshake`), `713b5.svg` (`graduation-cap`), `739ca.svg` (`bookmark`), `86a21.svg` (`pencil`), `8f1b7.svg` (`sprout`), `96394.svg` (`asterisk`), `9978e.svg` (`list-filter`), `9e430.svg` (`refresh-cw`), `a37b5.svg` (`trophy`), `aeb31.svg` (`signpost`), `b7b2e.svg` (`briefcase-business`), `c7f01.svg` (`book-open`), `ca835.svg` (`file-text`), `d4dd4.svg` (`lightbulb`), `d6cc1.svg` (`sparkles`), `dfb1b.svg` (`graduation-cap`), `f5187.svg` (`file-warning`), `f5196.svg` (`undo-2`), `f51e6.svg` (`book-open`), and embedded `<path id="Rocket">` inside `c636d.svg`.

### B.2. UI SVGs Showing Strong Match to Lucide's Feather-Derived Subset (`20` Files + `f286d.svg#arrow-up-right`)

- `11d7b.svg` (`arrow-up`), `125ce.svg` (`compass`), `21360.svg` (`download`), `2db75.svg` (`external-link`), `2e2a7.svg` (`info`), `3285c.svg` (`compass`), `369ea.svg` (`compass`), `466a9.svg` (`upload`), `71b27.svg` (`info`), `72598.svg` (`search`), `7af51.svg` (`arrow-up-right`), `a0df2.svg` (`check`), `aedc7.svg` (`minus`), `b0c30.svg` (`chevron-down`), `c158b.svg` (`chevron-down`), `c723e.svg` (`log-out`), `d11dd.svg` (`circle-alert`, resembling Feather `alert-circle`), `d5a5d.svg` (`arrow-up-right`), `f3755.svg` (`arrow-left`), `fbf07.svg` (`compass`), and `<g id="arrow-up-right">` inside `f286d.svg`.

### B.3. Precautionary Upstream Lucide ISC Notice

*(Reproduced purely on a precautionary basis due to strong geometric similarity; does not confirm official package installation. Prior upstream Lucide releases also carried `Copyright (c) for portions of Lucide are held by Cole Bemis 2013-2022 as part of Feather (MIT). All other copyright (c) for Lucide are held by Lucide Contributors 2022.`)*

```text
ISC License

Copyright (c) 2026 Lucide Icons and Contributors

Permission to use, copy, modify, and/or distribute this software for any
purpose with or without fee is hereby granted, provided that the above
copyright notice and this permission notice appear in all copies.

THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES
WITH REGARD TO THIS SOFTWARE INCLUDING ALL IMPLIED WARRANTIES OF
MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR
ANY SPECIAL, DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES
WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS, WHETHER IN AN
ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF
OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THIS SOFTWARE.
```

### B.4. Precautionary Upstream Feather MIT Notice (for Feather-Resembling Icons)

```text
The following Lucide icons are derived from the Feather project:

airplay, alert-circle, alert-octagon, alert-triangle, aperture, arrow-down-circle, arrow-down-left, arrow-down-right, arrow-down, arrow-left-circle, arrow-left, arrow-right-circle, arrow-right, arrow-up-circle, arrow-up-left, arrow-up-right, arrow-up, at-sign, calendar, cast, check, chevron-down, chevron-left, chevron-right, chevron-up, chevrons-down, chevrons-left, chevrons-right, chevrons-up, circle, clipboard, clock, code, columns, command, compass, corner-down-left, corner-down-right, corner-left-down, corner-left-up, corner-right-down, corner-right-up, corner-up-left, corner-up-right, crosshair, database, divide-circle, divide-square, dollar-sign, download, external-link, feather, frown, hash, headphones, help-circle, info, italic, key, layout, life-buoy, link-2, link, loader, lock, log-in, log-out, maximize, meh, minimize, minimize-2, minus-circle, minus-square, minus, monitor, moon, more-horizontal, more-vertical, move, music, navigation-2, navigation, octagon, pause-circle, percent, plus-circle, plus-square, plus, power, radio, rss, search, server, share, shopping-bag, sidebar, smartphone, smile, square, table-2, tablet, target, terminal, trash-2, trash, triangle, tv, type, upload, x-circle, x-octagon, x-square, x, zoom-in, zoom-out

The MIT License (MIT) (for the icons listed above)

Copyright (c) 2013-present Cole Bemis

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS
ACTION, ARISING OUT OF OR IN CONNECTION WITH THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## C. Typography (SIL Open Font License 1.1)

The self-hosted WOFF2 font files under `frontend/public/fonts/` are distributed under the **SIL Open Font License, Version 1.1** (`frontend/public/fonts/Inter-OFL.txt` and `frontend/public/fonts/Lora-OFL.txt` must remain accompanying the font files, and Reserved Font Names such as `"Lora"` must not be reused on modified versions):

- **Inter** (`inter-latin.woff2`, `inter-latin-ext.woff2`) — `Copyright 2020 The Inter Project Authors` — [frontend/public/fonts/Inter-OFL.txt](frontend/public/fonts/Inter-OFL.txt)
- **Lora** (`lora-latin.woff2`, `lora-latin-ext.woff2`) — `Copyright 2011 The Lora Project Authors`, with Reserved Font Name `"Lora"` — [frontend/public/fonts/Lora-OFL.txt](frontend/public/fonts/Lora-OFL.txt)

---

## D. Figma Make-Generated Raster Images and Documentation Screenshots

The following two raster image files (JPEG-encoded images stored with `.png` filenames) were generated directly inside **Figma Make** on October 19, 2026 under the project owner's **personal, free Starter account**, using only the owner's original text descriptions (no third-party reference images were uploaded):

- `frontend/public/assets/8f016.png`
- `frontend/public/assets/b3005.png`

Both files contain embedded provenance-related metadata (`APP1` Adobe XMP/IPTC `trainedAlgorithmicMedia`, `APP11` C2PA/JUMBF signatures referencing `Google LLC`, `APP13` `"Made with Google AI"`, and **SynthID** watermarking metadata).

- **Exclusion from MIT:** These two images are **excluded** from Beyond's [MIT License](LICENSE) grant. Beyond does not claim exclusive copyright ownership over AI-generated raster outputs, nor represent them to be copyright-free, solely human-authored, or guaranteed free of third-party resemblance (`Figma AI Terms §5`, `Terms of Service §5.3`). Embedded provenance metadata identifies origin and does not prove legal ownership or guarantee non-infringement.
- **Provenance & Redistribution Conditions:** Under Figma's applicable terms (`Terms of Service v2025-06-18`, `Figma AI Terms` effective June 24, 2026, `Acceptable Use Policy` updated October 7, 2026) and the incorporated Google Generative AI Prohibited Use Policy and Google Cloud Platform AUP:
  1. **Preserve embedded provenance metadata intact** (do not strip, alter, obscure, or re-encode away C2PA/JUMBF, XMP/IPTC, or SynthID watermarking metadata in the original image files).
  2. **Accurately disclose AI origin** and never misrepresent the images as solely human-created.
  3. **Respect third-party rights and applicable AI acceptable-use policies.**

### Documentation Screenshots Visually Depicting Generated Assets

The following documentation screenshots are browser PNG captures of Beyond's running interface and visually reproduce portions of `8f016.png` and/or `b3005.png` (as well as UI icons and brand graphics):

- `docs/screenshots/landing-page.png` (visually depicts `frontend/public/assets/8f016.png`)
- `docs/screenshots/profile-intake.png` (visually depicts `frontend/public/assets/b3005.png`)
- `docs/screenshots/profile-review.png` (visually depicts `frontend/public/assets/b3005.png`)

Because these files are browser PNG captures of rendered pixels rather than copies of the source JPEGs, they do not contain the original JPEGs' binary C2PA/JUMBF metadata containers; the depicted generated imagery remains subject to the same AI-origin disclosures and [MIT License](LICENSE) exclusions above.

---

## E. Third-Party Dependencies and External Services

Open-source software dependencies in Python (`backend/requirements.txt`, `backend/constraints.txt`, `backend/requirements-dev.txt`) and Node (`frontend/package.json`, `frontend/pnpm-lock.yaml`) remain governed by their respective upstream licenses (`MIT`, `BSD-3-Clause`, `ISC`, and `Apache-2.0`). Runtime and design-time external services — including **Groq** (`api.groq.com` LLM inference and `browser_search`), **Figma** / **Figma Make**, underlying third-party AI model providers, and curated public listings from **Opportunities for Youth** — are governed solely by their respective providers' terms of service and acceptable-use policies and are excluded from Beyond's [MIT License](LICENSE).
