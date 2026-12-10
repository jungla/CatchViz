// CatchViz - Artisanal Bony Fishes Landings A0 Poster Template (English)
#import "master_template.typ": *

#let start_date = "{{START_DATE}}"
#let end_date = "{{END_DATE}}"
#let selected_location = "{{SELECTED_LOCATION}}"
#let total_catch = "{{TOTAL_CATCH}}"
#let num_records = "{{NUM_RECORDS}}"
#let avg_catch = "{{AVG_CATCH}}"
#let logo_filename = "{{LOGO_FILENAME}}"

#wcs_poster(
  header: poster_header(
    logo_filename: logo_filename,
    kicker: "WCS TANZANIA MARINE PROGRAM  •  CATCH MONITORING PLATFORM",
    title: [#selected_location] + " Landing Site",
    meta_items: (
      [#start_date to #end_date],
    ),
    // badge_text: "A0 FISHERY\nBRIEF",
  ),

  footer: poster_footer(),

  // ROW 1, COL 1
  card(
    title: "What type of vessels are most frequent?",
    takeaway: [Each bar shows how many fishing trips (landings) were recorded for each type of boat. A longer bar means that type of boat made more frequent trips to the landing site.

      *Keep in mind:*

      - _More trips don’t always mean more fish_: High numbers show which boats are most active, not which caught the most weight. Smaller boats often make many short trips, while larger boats make fewer trips with bigger catches.

      - _Your records count_: Every recorded landing helps prove the hard work and presence of our fishing community.
    ],
  )[
    #image("figures/fig_boat.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 1, COL 2
  card(
    title: "Which gears are used at the landing site?",
    takeaway: [
      Each bar shows how many times a specific gear type was used and recorded. A longer bar means that gear type is being used more frequently for trips to this landing site.

      *Keep in mind:*

      - _More records ≠ more fish_: High numbers show which gear is used most often, not which caught the most weight. Gear like hand lines or traps might be used for many small trips, while other gears might go out less often but bring back larger catches.

      - _Recognizing Local Skills_: Tracking gear types highlights the range of traditional and modern techniques our fishers rely on across different seasons and target species.
    ],
  )[
    #image("figures/fig_gear.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 2, COL 1
  card(
    title: "Which species groups dominate at the landing site?",
    takeaway: [
      Each slice shows the share of recorded landings represented by each fish group at the landing site. A larger slice means that fish group appeared more frequently in catches.

      *Keep in mind:*

      - _Frequency vs. total weight_: Larger slices show how often a fish group is caught across trips, not necessarily the heaviest total weight.

      - _Tracking ocean health_: Watching how our catch mix shifts over time helps us spot seasonal changes and protect the fish stocks our community depends on.
    ],
  )[
    #image("figures/fig_species_group.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 2, COL 2
  card(
    title: "Is catch per unit effort (CPUE) declining, stable, or recovering?",
    takeaway: [
      Each dot shows the monthly average catch weight per fisher for every hour spent fishing. The dashed line cuts through the dots to show the overall direction—whether catch rates are rising, falling, or staying steady over time.

      *Keep in mind:*

      - _High and low months are normal_: Dots scattered above or below the dashed line reflect seasonal highs or slow periods—the trend line helps us see the bigger picture beyond short-term ups and downs.

      - _Measuring fishing effort_: Because this tracks catch per hour rather than just total weight, it helps our community see if fishers are having to work longer and harder to bring home the same amount of fish.
    ],
  )[
    #image("figures/fig_cpue.png", width: 100%, height: 1fr, fit: "contain")
  ],
)
