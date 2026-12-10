// CatchViz - Bango la Takwimu za Papa na Taa (Kiswahili)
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
    title: "Mwalo wa " + [#selected_location],
    meta_items: (
      [#start_date hadi #end_date],
    ),
  ),

  footer: poster_footer(),

  // ROW 1, COL 1
  card(
    title: "Ni papa na taa gani wanaovuliwa kwa wingi zaidi?",
    takeaway: [
      Kila mstari unaonyesha idadi ya papa au taa wa kila aina waliovuliwa, wakipakwa rangi kulingana na kiwango chao cha hatari ya kutoweka duniani.

      *Kumbuka:*
      - _Spishi zinazolindwa_: Baadhi ya spishi zinazovuliwa sana (kama papa mbinguni, vovwe, na charawe) zinalindwa kimataifa, hivyo kuzirekodi mwaloni husaidia BMU kusimamia uvuvi ipasavyo.
    ],
  )[
    #image("figures/fig_species.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 1, COL 2
  card(
    title: "Ni papa na taa wangapi waliovuliwa ni wa spishi zilizo hatarini?",
    takeaway: [
      Nguzo zinapanga mavuno yote yaliyorekodiwa kuanzia hatari kubwa zaidi (CR = Hatarini Sana, EN = Hatarini, VU = Katika Hatari) hadi hatari ndogo (NT = Karibu na Hatari, LC = Wasiwasi Mdogo).

      *Kumbuka:*
      - _Kulinda akiba ya baadaye_: Idadi kubwa kwenye nguzo nyekundu, chungwa, na njano inaonyesha uvuvi unaleta shinikizo kubwa kwa spishi ambazo tayari zinapungua.
    ],
  )[
    #image("figures/fig_iucn.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 2, COL 1
  card(
    title: "Ni zana gani za uvuvi zinazovua papa na taa wengi zaidi?",
    takeaway: [
      Nguzo zinalinganisha idadi ya papa (bluu) na taa (kijani) waliovuliwa kwa kila aina ya zana ya uvuvi.

      *Kumbuka:*
      - _Uchaguzi wa zana ni muhimu_: Kutumia nyavu zenye macho yanayokubalika na kuachia hai papa na taa wasiohitajika husaidia kupunguza mavuno ya bahati mbaya.
    ],
  )[
    #image("figures/fig_gear.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 2, COL 2
  card(
    title: "Je, papa na taa walilengwa au walivuliwa kwa bahati mbaya?",
    takeaway: [
      Mchoro huu wa duara unaonyesha sehemu ya papa na taa ambao wavuvi walitoka mahususi kuwavua dhidi ya wale walionaswa kwa bahati mbaya pamoja na samaki wengine.

      *Kumbuka:*
      - _Kupunguza mavuno ya bahati mbaya_: Kujua kama papa na taa wanalengwa au wananaswa kwa bahati mbaya husaidia wavuvi na BMU kuchagua zana na maeneo sahihi ya uvuvi.
    ],
  )[
    #image("figures/fig_targeted.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 3, COL 1
  card(
    title: "Je, wavuvi wanavua majike wengi zaidi au madume?",
    takeaway: [
      Kila nguzo inahesabu idadi ya spishi zenye majike wengi kuliko madume (kulia mwa mstari wa nukta) au madume wengi kuliko majike (kushoto mwa mstari wa nukta).

      *Kumbuka:*
      - _Kulinda mama wa papa na taa_: Kuvua majike wengi zaidi kunapunguza idadi ya watoto wanaozaliwa kila mwaka na kuchelewesha ongezeko la samaki baharini.
    ],
  )[
    #image("figures/fig_sex_ratio.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 3, COL 2
  card(
    title: "Je, papa na taa wanaovuliwa wamefikia umri wa kuzaa?",
    takeaway: [
      Nguzo zinalinganisha ukubwa wa samaki na ukubwa wa kuzaa (mstari wa nukta kwenye 1.0) kwa papa (bluu) na taa (kijani). Kushoto mwa mstari ni wachanga; kulia ni wakubwa wanaoweza kuzaa.

      *Kumbuka:*
      - _Kuacha samaki wachanga wakue_: Kuvua samaki wachanga kabla hawajafikia ukubwa wa kuzaa kunapunguza idadi ya papa na taa baharini miaka ijayo.
    ],
  )[
    #image("figures/fig_size_dist.png", width: 100%, height: 1fr, fit: "contain")
  ],
)
