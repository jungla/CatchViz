// CatchViz - Bango la Takwimu za Urejesho wa Miamba ya Matumbawe (Kiswahili)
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
    title: "Urejesho wa Miamba ya Matumbawe — Maendeleo ya Upandikizaji, Vitalu na Kazi Shambani",
    meta_items: (
      [#start_date hadi #end_date],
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
    title: "Vitalu vya matumbawe na maeneo ya upandikizaji yapo wapi?",
    takeaway: [
      Ukubwa wa maduara unaonyesha wingi wa vipande vya matumbawe vilivyopo vitaluni na vilivyopandikizwa katika maeneo yanayofuatiliwa.

      *Kumbuka:*
      - _Kupunguza msongo wakati wa usafirishaji_: Kuweka vitalu vya matumbawe karibu na miamba iliyoharibika huongeza uwezekano wa vipande kuishi baada ya kupandikizwa.
    ],
  )[
    #image("figures/fig_map.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 1, COL 2
  card(
    title: "Maeneo ya vitalu na upandikizaji yanalinganishwaje?",
    takeaway: [
      Jedwali na chati vinalinganisha idadi ya vipande vya matumbawe katika maeneo ya upandikizaji na meza hai za vitalu baharini.

      *Kumbuka:*
      - _Kuhakikisha upatikanaji endelevu_: Kutunza hifadhi ya vipande vyenye afya katika vitalu vya jamii kunahakikisha upatikanaji wa matumbawe yaliyozoea mazingira kwa ajili ya kupandikiza.
    ],
  )[
    #grid(
      columns: (1fr,),
      rows: (auto, 1fr),
      row-gutter: 10pt,
      wcs_table(
        columns: (1.5fr, 1.2fr, 1fr),
        align: (left, left, right),
        header: ([*Jina la Eneo*], [*Aina ya Eneo*], [*Vipande*]),
        ..site_rows,
      ),
      image("figures/fig_nursery_stock.png", width: 100%, height: 1fr, fit: "contain"),
    )
  ],

  // ROW 2, COL 1
  card(
    title: "Eneo la mwamba lililorejeshwa linapanuka kwa kasi gani?",
    takeaway: [
      Mstari unaonyesha jumla ya eneo la mwamba wa matumbawe lililorejeshwa (kwa hekta) katika maeneo ya mradi yanayofuatiliwa.

      *Kumbuka:*
      - _Kujenga upya makazi ya samaki_: Upandikizaji endelevu hubadilisha kifusi cha matumbawe yaliyovunjika kuwa makazi imara ya samaki wa mwambani.
    ],
  )[
    #image("figures/fig_area_restored.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 2, COL 2
  card(
    title: "Juhudi za kazi shambani zimegawanyikaje katika shughuli za urejesho?",
    takeaway: [
      Nguzo zinaonyesha siku za kazi zilizotekelezwa na BMU na timu za urejesho katika ukataji vipande, upandikizaji, ufuatiliaji, na usafi wa vitalu.

      *Kumbuka:*
      - _Matunzo huongeza uhai_: Usafi wa mara kwa mara wa vitalu huzuia mwani kufunika matumbawe na kuimarisha afya ya vipande kabla ya kupandikizwa.
    ],
  )[
    #image("figures/fig_activities.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 3, COL 1
  card(
    title: "Ni kiasi gani cha matumbawe hupandikizwa kila mwezi kwa kila eneo?",
    takeaway: [
      Jumla ya kila mwezi inaonyesha idadi ya vipande vya matumbawe vilivyopandikizwa kwenye miamba ya asili na viunzi vilivyoimarishwa.

      *Kumbuka:*
      - _Kufuata hali ya bahari_: Vipindi vya upandikizaji hupangwa wakati bahari imetulia na joto la maji ni la wastani ili matumbawe yashike vizuri.
    ],
  )[
    #image("figures/fig_session_transplanted.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 3, COL 2
  card(
    title: "Ni teknolojia gani za viunzi zinazosaidia matumbawe yaliyopandikizwa?",
    takeaway: [
      Jumla ya vipande inalinganisha matumbawe yaliyofungwa kwa kutumia Nyota za Matumbawe (Reef Stars), nyaya za uzio, na vibanio vya matumbawe.

      *Kumbuka:*
      - _Kuchagua kiunzi kulingana na nguvu ya mawimbi_: Nyota za Matumbawe huimarisha kifusi kinachohama kwenye mawimbi makali, ilhali vibanio na nyaya hufunga matumbawe kwenye mwamba mgumu.
    ],
  )[
    #image("figures/fig_substrate.png", width: 100%, height: 1fr, fit: "contain")
  ],
)