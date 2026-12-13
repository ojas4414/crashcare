# CrashCare: sending seriously injured crash victims to the nearest hospital that can treat them

**Theme:** Theme 03, Emergency Care that Saves Crash Victims (post-crash phase of the Haddon Matrix).

Labels: DERIVED is our arithmetic on cited figures; ASSUMPTION is a value we chose and have not verified; SIMULATED is a simulator output, not an observed outcome. Numbered sources are at the end.

## 1 Theme

Theme 03, post-crash care, on the environment side of the Haddon Matrix: roadside detection, dispatch, hospital choice and the health system's response. We do not work on pre-crash prevention.

## 2 Problem

On non-urban national highways, a person who survives the impact with serious injuries can lose time twice.

- **Late reporting.** On quiet stretches passers-by are few and the victim may be unable to call. A 2013 survey found fear of police hassle stopped most bystanders helping [8]; Good Samaritan protection is in the Motor Vehicles Act, s.134A [11]. How long reporting takes on Indian highways has not been measured, so we treat it as an ASSUMPTION and test it.
- **Nearest hospital, not capable hospital.** A self-reported survey of 225 respondents found hospital choice did not consider trauma facilities, and 22 reported onward referral, with no rate given [2]. At one Mumbai tertiary centre, transferred major-trauma patients arrived a median 5.1 hours after injury and had higher odds of death (OR 1.87; observational); prehospital time alone was not associated with death [3].

Our clinical adviser's view (not a cited statistic): the deaths faster definitive care can most plausibly prevent are from bleeding, a blocked airway or breathing failure, and bleeding inside the skull, which need surgery, blood or airway control. Some injuries are not survivable, and nothing after the crash helps them.

Per reported crash, national highways are the deadliest roads: about 42 deaths per 100 crashes against 36 on all roads (DERIVED from [1]).

## 3 Road users and place affected

**Place.** NH-65 in Telangana: 150 km eastbound from the Hyderabad Outer Ring Road junction at Pedda Amberpet towards Kodad. One news report gives over 160 crashes, about 40 deaths and 17 black spots between Hyderabad and Kodad in 2025 [12] (news report, not verified against an official source). Whether this stretch represents other non-urban highways is an ASSUMPTION.

**Road users.** National-highway deaths in 2023 [1]: two-wheeler riders 42.5% (26,801 of 63,112) and pedestrians 17.7% (11,180), about 60% together (shares DERIVED from published counts). They are the most exposed users.

## 4 Solution

CrashCare is decision support for the existing control room. It does not replace the 108 dispatcher and never dispatches on its own; a human confirms every alert.

```
Alert in --> Human confirms --> Capable-hospital match --> Route + pre-alert --> Shared timeline
```

1. **Alert in:** a 108/112/1033 call entered by the operator, an NHAI ATMS-style alert, or our camera event where no coverage exists. Detection is an offline prototype and is not evaluated; the demo replays its events.
2. **Human confirms** or rejects, and sets a level (P1, P2, P3 or UNKNOWN, handled as P2).
3. **Match:** the nearest emergency department is shown beside the nearest capable hospital, with the extra minutes, the reason and the PM-RAHAT flag. Extra-minute limits (30 or 20 minutes, ASSUMPTION from our clinical adviser) and a 60-minute total-journey cap (ASSUMPTION) limit detours; the crew can override or stabilise first.
4. **Route and pre-alert:** OSRM routes; the hospital gets operational fields only (ETA, level, mechanism flags, possible-transfer flag).
5. **Timeline:** one timestamped record for 108/112, NHAI and the hospital, giving three measures: M1 crash to dispatch, M2 crash to a capable hospital, and M3 crash to the first hospital, shown beside M2 because bypassing costs time. All are proxies for deaths.

**Prior work disclosed.** CrashCare builds on the design ideas of our earlier ClearPath project (baseline tagged `clearpath-baseline`): a WebSocket hub and a small database layer. The code was written again and no ClearPath code or page is copied; the detection approach comes from our video-incident-platform. New work is in a separate `theme3/` service.

**Privacy.** No face or number-plate recognition or tracking; not for enforcement; no raw video stored; blurred snapshots only; retention is an ASSUMPTION to be set with the deployer. Compliance with the DPDP Act 2023 has not yet been checked.

## 5 Novelty

NHAI says take victims to the nearest hospital [6]. PM-RAHAT/112 points to the nearest designated hospital [7], and "designated" means AB PM-JAY empanelment or NHA designation, a payment status, not trauma capability. **We define "capable", route seriously injured victims to the nearest capable hospital, and measure it.**

We concede that sending major trauma to a trauma centre is standard practice abroad. Our contribution is making it computable on Indian data and measuring it. NHAI's ATMS cameras already detect incidents [5], so detection is not our novelty. Project Sanjeevani on NH-44 already provides alerts, quick-response teams and hospital pre-alerts [13]; it is our reference model and CrashCare is designed so it could plug into a Sanjeevani-style corridor. We found no published operational definition of a capable hospital for a seriously injured highway victim. We do not know whether NH-65 already has ATMS or Sanjeevani-style alert coverage.

## 6 Expected impact

**Mechanism.** If the nearest emergency department cannot treat the injury, the patient is stabilised and referred on: a delay and a second journey. Going direct removes that leg and costs a longer first drive. Camera detection helps only where nobody calls and no ATMS-style coverage exists.

**Formulas** (all parameter values are ASSUMPTION or SIMULATED; no results yet). Let p be the share of serious casualties whose nearest emergency department N is not capable, and C the nearest capable hospital.
- Matching gain in M2 is about p x (D + T_NC - B), where D is the stabilise-and-refer delay at N, T_NC is re-dispatch plus the N-to-C transfer drive, and B = C - N is the extra drive. The cost in M3 is p x B. Matching helps only when D + T_NC exceeds B; the break-even will be published.
- Detection gain in M1 is about coverage x recall x (R - L - F), where R is the baseline reporting delay, L pipeline latency and F operator confirmation time. It helps only when R > L + F; where alerts already exist, R is already short.

**Results will be SIMULATED:** four arms (baseline, detection only, matching only, full system) under two baseline regimes. There is no single headline gain; the simulation reports the gain as a function of p and of three assumed-tier scenarios, with M3 beside M2.

**Assumed tiers.** The demo uses assumed tiers for 9 hospitals so matching can be shown. A banner on every screen says they are ASSUMED, not verified, not a rating of any hospital and not for real dispatch. They never feed the hospital-gap statement in section 7.

**Not claimed.** No lives-saved figure. Indian evidence on prehospital time alone is mixed [3][4], and a strict "golden hour" is debated [9][10]. The 60 minutes in the Motor Vehicles Act [11] is used only as a reporting threshold, not a clinical cutoff. Elsewhere, studies link faster response [14] and trauma-centre care [15] with lower mortality (Spain; US; not Indian proof).

## 7 Evidence

- Sources in sections 2 to 6 are listed at the end.
- **We could not find published hospital capability for NH-65 (DERIVED from our hospital file).** We listed 497 hospital rows within 20 km of the 150 km segment (OpenStreetMap, plus Nakrekal added from news reports; its opening and capability are not confirmed). None has a confirmed tier, and only 3 have a sourced 24x7 emergency department (two partly from secondary extracts). The Aarogyasri/PM-JAY list could not be downloaded in our time-box, and the Telangana trauma-network list was not checked. How many kilometres have a nearest emergency department that is not capable therefore cannot be measured without a hospital audit, and any figure would mostly reflect how little we could find.

## 8 Feasibility (who deploys it, cost)

**Deployer.** The state health department with the state 108 operator; in Telangana the Aarogyasri Trust holds the hospital network and PM-RAHAT implementation [16]. NHAI and 112 would be data partners. Nothing has been discussed with any agency, and no contact has been made with Project Sanjeevani.

**Pilot.** Phase 0, a hospital capability audit (about 4 to 6 weeks, ASSUMPTION). Phase 1, shadow mode on one 100 to 150 km stretch for three months (both ASSUMPTION): the system recommends, people act as today, and each recommendation is logged. Example no-go (ASSUMPTION, to be agreed with the sponsor): matching is dropped for a stretch if too few serious casualties first went to a non-capable hospital while a capable one was in reach. Shadow mode needs 108 records and ethics or data-sharing approval, not yet requested. A pilot like this does not measure mortality.

**Cost drivers (none quoted).** Hosting and 108 integration are to be quoted per state; audit and refresh are staff-days per hospital; software is open source and map data is open; cameras are reused where they exist, and new ones are to be quoted.

**Limits.** Hospital tiers are assumed, travel times are free-flow estimates, there is no real 108/112 integration or user authentication, and an unattended alert only turns an on-screen indicator red. Detection is not evaluated, with no recall or false-alarm claim. Nothing here has been tested on a real highway, with real 108 records or with real hospitals. Every minute figure will be a simulation under our assumptions.

## Sources

1. MoRTH, *Road Accidents in India 2023* (2025). https://morth.gov.in/backend/documents/uploaded/Road-Accident-in-India-2023-Publications.pdf
2. Giribabu D et al., 2024, *J Family Med Prim Care* 13(2). https://pmc.ncbi.nlm.nih.gov/articles/PMC11006034/
3. Dharap SB et al., 2017, *J Postgrad Med* 63(3). https://pmc.ncbi.nlm.nih.gov/articles/PMC5525481
4. Gaikwad SA et al., 2025, *Cureus* 17(2). https://pmc.ncbi.nlm.nih.gov/articles/PMC11896012/
5. NHAI ATMS standards, Outlook Business, 18 Oct 2023 (news report, not verified against an official source). https://www.outlookbusiness.com/news/nhai-upgrades-advanced-traffic-management-system-for-enhanced-road-safety-digital-enforcement
6. Deccan Chronicle, 13 Aug 2026, NHAI ambulance order (news report, not verified against an official source). https://www.deccanchronicle.com/amp/nation/current-affairs/nhai-sets-10-minute-deadline-for-highway-ambulances-rs-10000-penalty-for-delay-1978877
7. PIB (MoRTH), "Government Launches PM RAHAT", 14 Feb 2026. https://pib.gov.in/PressReleasePage.aspx?PRID=2228172
8. GRSP on the SaveLIFE/TNS 2013 survey (secondary report). https://www.grsproadsafety.org/survey-in-india-reveals-that-3-out-of-4-bystanders-would-not-help-an-injured-road-crash-victim/
9. Newgard CD et al., 2010, *Ann Emerg Med* 55(3). https://pmc.ncbi.nlm.nih.gov/articles/PMC3008652/
10. Lerner EB, Moscati RM, 2001, *Acad Emerg Med* 8(7). doi:10.1111/j.1553-2712.2001.tb00201.x
11. Motor Vehicles (Amendment) Act 2019, s.2(12A) and s.134A. https://morth.gov.in/sites/default/files/notifications_document/Motor%20Vehicles%20(Amendment)%20Act%202019.pdf
12. Deccan Chronicle, 25 Aug 2026, NH-65 (news report, not verified against an official source). https://www.deccanchronicle.com/southern-states/telangana/trauma-care-center-stuck-in-tangle-between-nhai-tg-government-1982252
13. Siasat, 16 Apr 2026, Project Sanjeevani (news report, not verified against an official source). https://www.siasat.com/indias-first-integrated-highway-trauma-care-system-launched-in-telangana-3453907/amp/
14. Sánchez-Mangas R et al., 2010, *Accid Anal Prev* 42(4). https://swov.nl/en/publicatie/probability-death-road-traffic-accidents-how-important-quick-medical-response
15. MacKenzie EJ et al., 2006, *NEJM* 354:366. https://pubmed.ncbi.nlm.nih.gov/16436768/
16. ETV Bharat, 27 Jan 2026, Telangana cashless scheme (news report, not verified against an official source). https://www.etvbharat.com/en/state/telangana-to-implement-cashless-treatment-scheme-for-road-accident-victims-enn26012705453
