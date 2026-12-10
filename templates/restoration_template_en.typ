// CatchViz - Coral Reef Restoration A0 Poster Template (English)
#import "master_template.typ": *

#let start_date = "{{START_DATE}}"
#let end_date = "{{END_DATE}}"
#let selected_location = "{{SELECTED_LOCATION}}"
#let total_transplanted = "{{TOTAL_TRANSPLANTED}}"
#let total_reefstars = "{{TOTAL_REEFSTARS}}"
#let total_nursery_tables = "{{TOTAL_NURSERY_TABLES}}"
#let total_area_ha = "{{RESTORED_AREA_HA}}"
#let logo_filename = "{{LOGO_FILENAME}}"
#let site_rows = (
  /*{{SITE_TABLE_ROWS}}*/
)

#wcs_poster(
  rows: (1fr, 1fr, 1fr),
  gutter: 18pt,

  header: poster_header(
    logo_filename: logo_filename,
    title: "Coral Reef Restoration — Outplanting Progress, Nursery Stock & Field Effort",
    meta_items: (
      [#start_date to #end_date],
      [#selected_location],
      [*{{LABEL_TOTAL_TRANSPLANTED}}:* #total_transplanted],
      [*{{LABEL_RESTORED_AREA}}:* #total_area_ha],
      [*{{LABEL_TOTAL_REEFSTARS}}:* #total_reefstars],
      [*{{LABEL_NURSERY_TABLES}}:* #total_nursery_tables],
    ),
  ),

  footer: poster_footer(),

  // ROW 1, COL 1
  card(
    title: "Where are coral nurseries and outplanting reefs located?",
    takeaway: [
      Circle sizes reflect nursery inventory and outplanted coral fragment volumes across monitored restoration zones.

      *Keep in mind:*
      - _Minimizing transport stress_: Pairing mid-water nurseries close to degraded reef sites improves fragment survival during outplanting.
    ],
  )[
    #image("figures/fig_map.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 1, COL 2
  card(
    title: "How do individual nursery and outplanting sites compare?",
    takeaway: [
      The summary table and chart compare fragment counts across outplanting sites and active mid-water nursery tables.

      *Keep in mind:*
      - _Sustaining supply_: Healthy fragment stock across community nursery tables ensures a steady pipeline of acclimatized colonies for reef outplanting.
    ],
  )[
    #grid(
      columns: (1fr,),
      rows: (auto, 1fr),
      row-gutter: 10pt,
      wcs_table(
        columns: (1.5fr, 1.2fr, 1fr),
        align: (left, left, right),
        header: ([*Site Name*], [*Site Type*], [*Fragments*]),
        ..site_rows,
      ),
      image("figures/fig_nursery_stock.png", width: 100%, height: 1fr, fit: "contain"),
    )
  ],

  // ROW 2, COL 1
  card(
    title: "How rapidly is restored reef area expanding over time?",
    takeaway: [
      The curve tracks cumulative coral reef surface area restored (in hectares) across active project zones.

      *Keep in mind:*
      - _Rebuilding reef structure_: Sustained outplanting converts loose coral rubble into complex three-dimensional habitat for reef fish.
    ],
  )[
    #image("figures/fig_area_restored.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 2, COL 2
  card(
    title: "How is field effort distributed across restoration activities?",
    takeaway: [
      Bars show operational field days logged by BMUs and reef teams across fragmentation, transplantation, monitoring, and nursery cleaning.

      *Keep in mind:*
      - _Maintenance drives survival_: Regular nursery cleaning prevents algal overgrowth and keeps coral fragments healthy prior to outplanting.
    ],
  )[
    #image("figures/fig_activities.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 3, COL 1
  card(
    title: "What is the monthly outplanting output per project site?",
    takeaway: [
      Monthly totals track the volume of coral colonies transplanted onto natural and stabilized reef substrates.

      *Keep in mind:*
      - _Timing with ocean conditions_: Outplanting pulses are scheduled during calm sea states and cooler thermal windows to maximize colony attachment.
    ],
  )[
    #image("figures/fig_session_transplanted.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 3, COL 2
  card(
    title: "Which artificial substrate technologies support outplanted corals?",
    takeaway: [
      Cumulative totals compare coral fragments secured using Reef Stars, fence wires, and coral clips.

      *Keep in mind:*
      - _Matching substrate to reef energy_: Reef Stars stabilize loose rubble on high-energy reefs, while clips and wires anchor fragments onto solid reef rock.
    ],
  )[
    #image("figures/fig_substrate.png", width: 100%, height: 1fr, fit: "contain")
  ],
)