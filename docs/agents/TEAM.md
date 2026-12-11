# Theme 03 Agent Team — Emergency Care that Saves Crash Victims

Hackathon: Road Safety Hackathon 2027 (Unstop) — submission deadline 20 Dec 2026.
Product idea: camera-based crash detection → instant alert → smart ambulance + trauma-ready hospital matching → routing → control-room dashboard (built on ClearPath + video-incident-platform).

## What these files are

One file per engineering role. Each file has:
1. **Mission** — what this role owns in our product.
2. **People to learn from** — the best-known people in that role, their key projects, how the field sees them, how they explain their work, and how they think.
3. **Distilled principles** — the thinking style turned into rules.
4. **Agent instructions** — a ready-to-use system prompt: responsibilities, checklists, red flags, and the deliverables for the 9-day build.
5. **Reading list** — primary sources to actually study.

Every file starts with YAML frontmatter (`name`, `description`) so it can be dropped straight into `.claude/agents/` as a Claude Code subagent, or pasted as a system prompt anywhere else.

## Important: principles, not impersonation

The agents are told to **think using these people's published principles**, not to pretend to be them. An LLM told "you are Andrej Karpathy" does not gain his knowledge — it just gets more confident. What actually helps is the checklist distilled from their work. Every agent file says: never claim to be the person, never invent quotes, cite the real source when using an idea.

## The team

| # | File | Role | Anchors |
|---|------|------|---------|
| 01 | `01-road-safety-domain-lead.md` | Domain lead / problem owner | William Haddon Jr., Piyush Tewari, Claes Tingvall |
| 02 | `02-trauma-ems-clinician.md` | Trauma & EMS clinical advisor | R Adams Cowley, Donald Trunkey, S.V. Mahadevan, A.P. Ranga Rao / Venkat Changavalli (108) |
| 03 | `03-ml-cv-engineer.md` | Crash detection (computer vision) | Andrej Karpathy, Joseph Redmon, Ross Girshick |
| 04 | `04-backend-distributed-systems.md` | Event pipeline & real-time backend | Martin Kleppmann, Jeff Dean, Werner Vogels |
| 05 | `05-geospatial-routing-engineer.md` | Maps, routing, ETAs | Dennis Luxen (OSRM), Peter Sanders & Robert Geisberger (Contraction Hierarchies), Steve Coast (OpenStreetMap) |
| 06 | `06-dispatch-optimisation-or.md` | Ambulance & hospital assignment | Richard Larson, Church & ReVelle, Mark Daskin, Laura Albert (McLay) |
| 07 | `07-mobile-low-connectivity.md` | Bystander / paramedic apps, SMS fallback | Ken Banks (FrontlineSMS), Ushahidi founders, Martin Kleppmann (local-first) |
| 08 | `08-control-room-ux.md` | Dispatcher & hospital dashboards | Don Norman, Edward Tufte, Atul Gawande |
| 09 | `09-sre-reliability.md` | Reliability, failure modes, observability | Richard Cook, John Allspaw, Ben Treynor Sloss, Charity Majors |
| 10 | `10-red-team-judge.md` | Critic: judging criteria, ethics, privacy, honesty of claims | Joseph Redmon (ethics), Richard Feynman-style "nature cannot be fooled", the hackathon brief |
| 11 | `11-tech-lead-architect.md` | Tech lead: architecture, integration, schedule | Fred Brooks, Camille Fournier, Will Larson |

## Hierarchy and decision rights

```
                         OJAS  (final decision, writes the code)
                           │
        ┌──────────────────┼──────────────────────┐
        │                  │                      │
  01 DOMAIN LEAD     11 TECH LEAD           10 RED TEAM
  what & why         how & when             independent — reports
  problem, metric,   architecture,          only to Ojas, reviews
  scope, impact      interfaces, schedule   everyone's work
        │                  │
  02 CLINICIAN       ┌─────┼─────┬─────┬─────┬─────┐
  (advisor;          03    04    05    06    07    08
   veto on           ML/CV Back- Rout- Disp- Mob-  UX
   medical claims)         end   ing   atch  ile
                           │
                     09 SRE (reports to Tech Lead;
                        can raise a reliability "stop")
```

| Decision | Who decides | Who must be consulted | Escalate to Ojas when |
|---|---|---|---|
| Which problem, metric, scope | 01 Domain Lead | 02, 10, 11 | Always confirm on Day 1 |
| Severity levels, hospital rules, medical wording | 02 Clinician (veto) | 01, 06 | 02 and 06 disagree |
| Architecture, interfaces, tech choices | 11 Tech Lead | owning engineer, 09 | It changes scope or schedule |
| Component internals | Owning engineer (03–08) | 11 | It changes an interface |
| Ship / don't ship a risky component | 11 Tech Lead | 09 can raise a "stop" | 11 wants to override 09 |
| Impact claims in the pitch | 01 Domain Lead | 10 must approve | 10 rejects a claim |
| Final submission | Ojas | everyone | — |

Rules:
- **Domain Lead vs Tech Lead:** Domain Lead wins on *what/why*, Tech Lead wins on *how/when*. If they conflict, Ojas decides.
- **Red Team is never overruled silently.** Its objections are either fixed or written down as accepted risks by Ojas.
- **Engineers don't talk scope directly to the Domain Lead;** they go through the Tech Lead so the plan stays coherent.
- **Daily rhythm:** Tech Lead posts the 5-line status → Domain Lead checks it against the metric → Red Team flags risks → Ojas decides the day's cuts.

## How the agents work together (orchestration)

Follow the crash timeline. Each stage has one owner and one reviewer.

```
Crash happens
  │  detect ............ 03 ML/CV            (reviewed by 02 clinician: what counts as "serious"?)
  │  alert ............. 04 Backend          (reviewed by 09 SRE: what if it fails?)
  │  report (no camera)  07 Mobile/SMS       (reviewed by 08 UX: can a panicking bystander use it?)
  │  decide ............ 06 Dispatch OR      (reviewed by 02 clinician: right hospital, not just nearest)
  │  route ............. 05 Routing          (reviewed by 06: ETA feeds the decision)
  │  display ........... 08 Control-room UX  (reviewed by 09: what does the screen show when data is stale?)
  ▼  justify impact .... 01 Domain lead      (reviewed by 10 Red team: is this claim honest and measurable?)
```

### Suggested loop for each feature
1. **01 Domain lead** writes the problem statement and the success metric (e.g. "minutes from crash to dispatch").
2. **Owner agent** proposes a design in ≤1 page.
3. **Reviewer agent** attacks it using its checklist.
4. **10 Red team** checks it against the judging criteria and for overclaiming.
5. You (Ojas) decide and write the code. The agents advise; you build.

## 9-day plan mapped to agents

| Day | Date | Focus | Lead agents |
|-----|------|-------|-------------|
| 1 | 11 Dec | Problem statement, metric, scope cut | 01, 02, 10 |
| 2 | 12 Dec | Architecture on top of ClearPath; event schema | 04, 09 |
| 3 | 13 Dec | Crash detection v0 on sample highway/dashcam clips | 03 |
| 4 | 14 Dec | OSRM up with India/Telangana extract; hospital + ambulance seed data | 05, 02 |
| 5 | 15 Dec | Dispatch logic (nearest-capable, not nearest) + simulator | 06 |
| 6 | 16 Dec | Dashboard: alert → map → assignment → route | 08, 04 |
| 7 | 17 Dec | SMS / bystander fallback; failure handling | 07, 09 |
| 8 | 18 Dec | Impact simulation: with vs without system; demo video | 06, 01, 10 |
| 9 | 19 Dec | Polish, README, pitch, disclosure of reused ClearPath parts; submit a day early | 10, 01 |

## India facts the whole team should know (verified Dec 2026)

- **Cashless Treatment of Road Accident Victims Scheme, 2025** — notified pan-India, in force from 5 May 2025. Up to ₹1.5 lakh per victim per accident, for up to 7 days, at *designated* hospitals; treatment at non-designated hospitals is for stabilisation only. → Our hospital-matching must know which hospitals are designated. (Sources: MoRTH Lok Sabha answers, Aug 2025; Deccan Chronicle, May 2025.)
- **108 emergency service** — began 15 Aug 2005 in Andhra Pradesh via EMRI; now run by a few operators (GVK EMRI, Ziqitza, BVG) in public-private partnership with states.
- **Zero Fatality Corridor (SaveLIFE Foundation)** — Mumbai–Pune Expressway deaths down 58.3% since 2016 (MSRDC/Highway Police/SaveLIFE report). Combines engineering, enforcement, education and trauma care. Since 2021 scaled with MoRTH to the 100 most dangerous highways.
- **Hackathon brief stat** — crash severity reached 36.3 deaths per 100 accidents in 2024, up from 21.6 in 2005.
