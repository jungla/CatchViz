// CatchViz - Elasmobranchs (Sharks & Rays) Landings A0 Poster Template (English)
#import "master_template.typ": *

#let start_date = "{{START_DATE}}"
#let end_date = "{{END_DATE}}"
#let selected_location = "{{SELECTED_LOCATION}}"
#let num_records = "{{NUM_RECORDS}}"
#let num_species = "{{NUM_SPECIES}}"
#let total_weight = "{{TOTAL_WEIGHT}}"
#let threat_pct = "{{THREAT_PCT}}"
#let threat_count = "{{THREAT_COUNT}}"
#let logo_filename = "{{LOGO_FILENAME}}"

#wcs_poster(
  header: poster_header(
    logo_filename: logo_filename,
    kicker: "WCS TANZANIA MARINE PROGRAM  •  SHARK & RAY MONITORING PROGRAM",
    title: [#selected_location] + " Landing Site",
    meta_items: (
      [#start_date to #end_date],
    ),
  ),

  footer: poster_footer(),

  // ROW 1, COL 1
  card(
    title: "Which sharks and rays are caught most often?",
    takeaway: [
      Each bar shows how many sharks or rays of each species were landed, colored by how threatened the species is worldwide.

      *Keep in mind:*
      - _Protected species_: Several common species (like hammerheads, wedgefish, and guitarfish) are internationally protected, so recording them at the landing site helps BMUs manage catches properly.
    ],
  )[
    #image("figures/fig_species.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 1, COL 2
  card(
    title: "How many landed sharks and rays are from threatened species?",
    takeaway: [
      The bars group all recorded catches from highest risk (CR = Critically Endangered, EN = Endangered, VU = Vulnerable) to lowest risk (NT = Near Threatened, LC = Least Concern).

      *Keep in mind:*
      - _Protecting future stocks_: High numbers in the red, orange, and yellow bars mean local fishing is putting heavy pressure on species that are already declining.
    ],
  )[
    #image("figures/fig_iucn.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 2, COL 1
  card(
    title: "Which fishing gears catch the most sharks and rays?",
    takeaway: [
      The bars compare how many sharks (blue) and rays (green) were caught by each type of fishing gear.

      *Keep in mind:*
      - _Gear choices matter_: Using approved mesh sizes and releasing unwanted sharks and rays alive helps reduce accidental catches.
    ],
  )[
    #image("figures/fig_gear.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 2, COL 2
  card(
    title: "Were sharks and rays targeted or caught by accident?",
    takeaway: [
      This ring chart shows the share of sharks and rays that fishers went out specifically to catch versus those caught accidentally alongside other fish (bycatch).

      *Keep in mind:*
      - _Reducing accidental catch_: Knowing whether sharks and rays are targeted or caught by accident helps fishers and BMUs choose the right gear and fishing areas.
    ],
  )[
    #image("figures/fig_targeted.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 3, COL 1
  card(
    title: "Are fishers catching more females or males?",
    takeaway: [
      Each bar counts how many species have more females than males (right of the dashed line) or more males than females (left of the dashed line).

      *Keep in mind:*
      - _Protecting mother sharks and rays_: Catching mostly females reduces the number of pups born each year and slows down recovery of the fishery.
    ],
  )[
    #image("figures/fig_sex_ratio.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 3, COL 2
  card(
    title: "Are landed sharks and rays old enough to breed?",
    takeaway: [
      Bars compare fish size to breeding size (dashed line at 1.0) for sharks (blue) and rays (green). Fish to the left of the line are still juveniles; fish to the right are breeding adults.

      *Keep in mind:*
      - _Letting young fish grow_: Catching juveniles before they reach breeding size means fewer sharks and rays in the sea in future years.
    ],
  )[
    #image("figures/fig_size_dist.png", width: 100%, height: 1fr, fit: "contain")
  ],
)
