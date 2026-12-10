// CatchViz - Master A0 Poster Theme & Layout Components (WCS Tanzania Marine Program)
// Shared across Bony Fishes, Elasmobranchs, and Coral Reef Restoration templates (*_en.typ & *_sw.typ).

// =============================================================================
// WCS TANZANIA MARINE PROGRAM PALETTE
// =============================================================================

#let wcs_sky = rgb("#6fb9e7ff")       // Signature WCS banner sky blue
#let wcs_ocean = rgb("#1f72a9ff")     // Deep coastal blue for full-bleed banners
#let wcs_bg = rgb("#f4f7f9")        // Soft cool page background
#let wcs_slate = rgb("#3b5379")     // Primary dark charcoal text
#let wcs_muted = rgb("#1c283a")     // Secondary subtitle text
#let wcs_line = rgb("#cbd5e1")      // Minimalist hairline border
#let wcs_tint = rgb("#eef6fc")      // Soft blue highlight fill

// IMPORT PACKAGES

#import "@preview/lucide:0.1.0": lucide-icon
#import "@preview/sicons:16.0.0": sicon

// =============================================================================
// PAGE & TYPOGRAPHY SETUP FUNCTION
// =============================================================================

#let setup_poster(lang: "{{LANG}}", body) = {
  let active_lang = if lang.starts-with("{{") { "en" } else { lang }

  set page(
    paper: "a1",
    flipped: false,
    margin: 0pt,
    fill: wcs_bg,
  )

  set text(
    font: ("Futura", "DejaVu Sans", "Helvetica", "Arial"),
    size: 20pt,
    fill: wcs_slate,
    lang: active_lang,
  )

  body
}

// =============================================================================
// REUSABLE COMPONENTS
// =============================================================================

#let card(title: none, subtitle: none, takeaway: none, accent: wcs_sky, body) = block(
  width: 100%,
  height: 100%,
  fill: none,
  inset: 22pt,
  radius: 0pt,
  stroke: (
    top: 0pt + wcs_line,
    bottom: 0pt + wcs_line,
    left: 0pt + wcs_line,
    right: 0pt + wcs_line,
  ),
  breakable: false,
  {
    grid(
      columns: (1fr,),
      rows: (auto, 1fr, auto),
      row-gutter: 10pt,
      if title != none [
        #text(weight: "bold", size: 25pt, fill: wcs_slate)[#title]
      ],
      align(center + horizon)[#body],
      if takeaway != none [
        #block(
          width: 100%,
          fill: wcs_bg,
          inset: (x: 0pt, y: 0pt),
          stroke: (left: 0pt + wcs_ocean),
          text(font: "Erato", size: 22pt, fill: wcs_muted)[#takeaway],
        )
      ],
    )
  },
)

#let wcs_table(columns: (), align: auto, inset: (x: 12pt, y: 7pt), accent: wcs_sky, header: (), ..rows) = {
  table(
    columns: columns,
    align: align,
    inset: inset,
    stroke: (x, y) => if y == 0 { (bottom: 1.5pt + accent) } else { (bottom: 0.5pt + rgb("#e2e8f0")) },
    fill: (col, row) => if row == 0 { wcs_tint } else if calc.even(row) { rgb("#f8fafc") } else { white },
    table.header(..header),
    ..rows,
  )
}

// =============================================================================
// FULL-BLEED TOP HEADER BANNER
// =============================================================================
#let poster_header(
  logo_filename: "wcs_logo.png",
  kicker: "{{POSTER_ORG_SUBTITLE}}",
  title: "",
  meta_items: (),
  badge_text: "",
  banner_fill: wcs_tint,
) = {
  let active_kicker = if type(kicker) == str and kicker.starts-with("{{") {
    "WCS TANZANIA MARINE PROGRAM  •  CATCH MONITORING PLATFORM"
  } else {
    kicker
  }

  block(
    fill: banner_fill,
    radius: 0pt,
    width: 100%,
    clip: true,
    {
      place(
        top + left,
        dy: 20pt,
        image("/templates/figures/top_banner.svg", width: 100%, fit: "cover"),
      )

      pad(
        x: 1.8cm,
        top: 1.3cm,
        bottom: 1.2cm,
        grid(
          columns: (1fr, 180pt),
          align: (left + horizon, right + horizon),
          pad(left: 22pt)[
            #text(fill: wcs_ocean, weight: "bold", size: 20pt, tracking: 1pt)[#active_kicker]
            #v(8pt)
            #text(fill: wcs_slate, weight: "bold", size: 39pt)[#title]
            #v(10pt)
            #text(fill: wcs_slate, size: 20.5pt)[
              #meta_items.join([ #h(16pt) | #h(16pt) ])
            ]
          ],
        ),
      )
    },
  )
}

// =============================================================================
// FULL-BLEED BOTTOM FOOTER BANNER
// =============================================================================
#let poster_footer(
  protocol_body: [{{FOOTER_NOTE}} #h(10pt) • #h(10pt) Zenodo: *10.5281/zenodo.15229813*],
  generated_time: "{{GENERATED_TIME}}",
  banner_fill: wcs_ocean,
) = block(
  radius: 0pt,
  width: 100%,
  clip: true,
  {
    place(
      bottom + left,
      image("/templates/figures/background_footer_v2.svg", width: 100%, fit: "stretch"),
    )

    pad(
      x: 1.8cm,
      top: 1.1cm,
      bottom: 1.3cm,
      text(size: 18pt, fill: white)[
        #grid(
          columns: (auto, 1fr, auto),
          gutter: 24pt,
          align: (left + horizon, left + horizon, center + horizon),
          [
            #lucide-icon("globe") www.tanzania.wcs.org \
            #box(sicon(slug: "instagram", size: 15pt, icon-color: "white"), baseline: 15%) \@wcs\_marine\_program\_tanzania \
            #box(sicon(slug: "bluesky", size: 15pt, icon-color: "white"), baseline: 15%) wcstanzaniamarine.bsky.social \
            #box(sicon(slug: "facebook", size: 15pt, icon-color: "white"), baseline: 15%) wcstanzania
          ],
          [
          ],
          [
            #grid(
              columns: (auto, auto, auto),
              gutter: 24pt,
              align: (left + horizon, left + horizon, right + horizon),
              [#image("/templates/figures/wcs_logo.png", height: 80pt)],
              [#image("/templates/figures/Gov_Zbar.png", height: 80pt)],
              [#image("/templates/figures/qrcode_zenodo.png", width: 80pt)],
            )
          ],
        )
      ],
    )
  },
)

// =============================================================================
// MASTER SINGLE-PAGE POSTER SHELL (Strict 1-Page Lock)
// =============================================================================
#let wcs_poster(
  lang: "{{LANG}}",
  header: none,
  footer: none,
  rows: (1fr, 1fr),
  columns: (1fr, 1fr),
  gutter: 18pt,
  ..cards,
) = setup_poster(lang: lang)[
  #grid(
    columns: (1fr,),
    rows: (auto, 1fr, auto),
    row-gutter: 0pt,
    header,
    block(
      width: 100%,
      height: 100%,
      clip: true,
      {
        place(
          top + left,
          image("/templates/figures/top_page_edge.svg", width: 100%, height: 30pt, fit: "stretch"),
        )
        pad(
          x: 1.8cm,
          y: 1.1cm,
          grid(
            columns: columns,
            rows: rows,
            gutter: gutter,
            ..cards,
          ),
        )
      },
    ),
    footer,
  )
]
