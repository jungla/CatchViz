// CatchViz - Bango la Takwimu za Uvuvi wa Samaki wa Kawaida (Kiswahili)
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
      [#start_date hadi #end_date],
    ),
  ),

  footer: poster_footer(),

  // ROW 1, COL 1
  card(
    title: "Ni aina gani ya vyombo vya uvuvi vinavyotumika zaidi?",
    takeaway: [Kila mstari unaonyesha idadi ya safari za uvuvi (mizigo iliyoshushwa) zilizorekodiwa kwa kila aina ya chombo. Mstari mrefu unamaanisha chombo hicho kilifanya safari nyingi zaidi mwaloni.

      *Kumbuka:*

      - _Safari nyingi hazimaanishi uzito mkubwa wa samaki_: Idadi kubwa inaonyesha vyombo vinavyofanya kazi mara nyingi zaidi, si vile vilivyovua uzito mkubwa. Vyombo vidogo hufanya safari nyingi fupi, ilhali vyombo vikubwa hufanya safari chache zenye mavuno makubwa.

      - _Rekodi zako zina thamani_: Kila mzigo unaorekodiwa unasaidia kuthibitisha bidii na mchango wa jamii yetu ya wavuvi.
    ],
  )[
    #image("figures/fig_boat.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 1, COL 2
  card(
    title: "Ni zana gani za uvuvi zinazotumika zaidi mwaloni?",
    takeaway: [
      Kila nguzo inaonyesha ni mara ngapi zana fulani ya uvuvi ilitumika na kurekodiwa. Nguzo ndefu inamaanisha zana hiyo inatumika mara nyingi zaidi katika safari za mwalo huu.

      *Kumbuka:*

      - _Rekodi nyingi ≠ samaki wengi_: Idadi kubwa inaonyesha zana inayotumika mara nyingi zaidi, si ile iliyovua samaki wenye uzito mkubwa. Zana kama mshipi au madema zinaweza kutumika kwa safari nyingi ndogo, ilhali zana nyingine huenda baharini mara chache lakini zikaleta mavuno makubwa.

      - _Kuthamini Ujuzi wa Asili_: Kufuatilia aina za zana kunaonyesha mbinu mbalimbali za asili na za kisasa ambazo wavuvi wetu hutegemea katika misimu tofauti.
    ],
  )[
    #image("figures/fig_gear.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 2, COL 1
  card(
    title: "Ni makundi gani ya samaki yanayotawala mwaloni?",
    takeaway: [
      Kila kipande cha duara kinaonyesha sehemu ya mizigo iliyorekodiwa kwa kila kundi la samaki mwaloni. Kipande kikubwa kinamaanisha kundi hilo la samaki lilionekana mara nyingi zaidi katika mavuno.

      *Kumbuka:*

      - _Mara za upatikanaji dhidi ya uzito jumla_: Vipande vikubwa vinaonyesha ni mara ngapi kundi la samaki linavuliwa katika safari, si lazima uzito jumla wa samaki hao.

      - _Kufuatilia afya ya bahari_: Kuangalia mabadiliko ya mchanganyiko wa samaki baada ya muda kunatusaidia kubaini mabadiliko ya misimu na kulinda rasilimali za samaki ambazo jamii yetu inazitegemea.
    ],
  )[
    #image("figures/fig_species_group.png", width: 100%, height: 1fr, fit: "contain")
  ],

  // ROW 2, COL 2
  card(
    title: "Je, kiwango cha mavuno kwa juhudi (CPUE) kinashuka, kimetulia, au kinaongezeka?",
    takeaway: [
      Kila kitone kinaonyesha wastani wa uzito wa samaki kwa mvuvi mmoja kwa kila saa aliyotumia kuvua kwa mwezi. Mstari wenye vitone unapita katikati ili kuonyesha mwelekeo wa jumla—kama viwango vya mavuno vinapanda, vinashuka, au vimetulia.

      *Kumbuka:*

      - _Miezi ya mavuno mengi na machache ni kawaida_: Vitone vilivyo juu au chini ya mstari huonyesha misimu mizuri au migumu—mstari wa mwelekeo unatusaidia kuona picha kubwa zaidi.

      - _Kupima juhudi za uvuvi_: Kwa kuwa kipimo hiki kinafuatilia mavuno kwa saa badala ya uzito jumla pekee, kinasaidia jamii kuona kama wavuvi wanalazimika kufanya kazi kwa muda mrefu zaidi ili kupata kiasi kilekile cha samaki.
    ],
  )[
    #image("figures/fig_cpue.png", width: 100%, height: 1fr, fit: "contain")
  ],
)
